/**
 * gamepad.js - Controle USB (plano B do controle impresso)
 *
 * Lê um joystick USB (ex.: Super N-SNES) pela Gamepad API do navegador e
 * traduz cada botão nos MESMOS botões da placa:
 *   alternativas 1-4  -> botoes[3:0]
 *   sistema           -> botao_sistema (Select)
 *   iniciar           -> botao_iniciar (Start)
 *   reset             -> L + R juntos
 *
 * - FPGA + servidor com --controle usb: envia 'BTN:x' pelo WebSocket; o servidor
 *   repassa o byte para o UART_RX da placa e a FPGA decide tudo, como se o botão
 *   físico tivesse sido apertado.
 * - Simulação (sem placa): vira a tecla equivalente (acaoTecla em script.js).
 * - FPGA com controle impresso: o joystick é ignorado.
 *
 * Tecla G: abre a calibração (mostra o índice de cada botão e permite
 * reconfigurar a ordem; a configuração fica salva neste navegador).
 */
(function () {
    'use strict';

    const CHAVE_STORAGE = 'literalmente.controleUSB.mapa';
    const INTERVALO_MIN_MS = 150; // evita dois apertos seguidos por ruído
    const LIMIAR_EIXO = 0.5;

    // Ordem de calibração (rótulo mostrado na tela -> ação lógica)
    const ACOES = [
        { id: '1', rotulo: 'ALTERNATIVA 1' },
        { id: '2', rotulo: 'ALTERNATIVA 2' },
        { id: '3', rotulo: 'ALTERNATIVA 3' },
        { id: '4', rotulo: 'ALTERNATIVA 4' },
        { id: 'S', rotulo: 'SISTEMA (Select)' },
        { id: 'I', rotulo: 'INICIAR (Start)' },
        { id: 'L', rotulo: 'L (reset = L + R)' },
        { id: 'RR', rotulo: 'R (reset = L + R)' },
    ];

    /**
     * Mapas padrão: índice do botão em gamepad.buttons para cada ação.
     * SNES: Y (esq.) = 1, X (cima) = 2, B (baixo) = 3, A (dir.) = 4.
     */
    const MAPA_PADRAO = {
        // Controles reconhecidos pelo navegador ("standard": 0=baixo 1=dir. 2=esq. 3=cima)
        standard: { '1': 2, '2': 3, '3': 0, '4': 1, S: 8, I: 9, L: 4, RR: 5 },
        // SNES USB genérico (DragonRise e afins): 0=X 1=A 2=B 3=Y
        generico: { '1': 3, '2': 0, '3': 2, '4': 1, S: 8, I: 9, L: 4, RR: 5 },
    };

    let mapaSalvo = null;
    try { mapaSalvo = JSON.parse(localStorage.getItem(CHAVE_STORAGE) || 'null'); } catch (_) { mapaSalvo = null; }

    let indiceGamepad = null;
    let anteriores = [];          // estado anterior dos botões (detecção de borda)
    let eixoAnterior = 0;         // -1, 0, 1 (D-pad esquerda/direita)
    let ultimoDisparo = 0;
    let calibrando = false;
    let passoCalibracao = -1;     // -1 = só mostrando índices; 0..N = aprendendo
    let mapaNovo = {};

    function mapaAtual(gp) {
        if (mapaSalvo) return mapaSalvo;
        return gp && gp.mapping === 'standard' ? MAPA_PADRAO.standard : MAPA_PADRAO.generico;
    }

    // ---------------------------------------------------------------
    // Interface (aviso de conexão + painel de calibração)
    // ---------------------------------------------------------------
    const aviso = document.createElement('div');
    aviso.id = 'controle-usb-aviso';
    aviso.style.cssText = 'position:fixed;left:50%;bottom:12px;transform:translateX(-50%);z-index:9999;' +
        'background:#111c;color:#ffe680;font:14px monospace;padding:6px 12px;border:2px solid #ffe680;' +
        'border-radius:4px;display:none;pointer-events:none;';

    const painel = document.createElement('div');
    painel.id = 'controle-usb-calibracao';
    painel.style.cssText = 'position:fixed;left:12px;top:12px;z-index:9999;background:#000d;color:#fff;' +
        'font:14px/1.5 monospace;padding:12px 16px;border:2px solid #7fd;border-radius:4px;display:none;' +
        'max-width:min(420px,calc(100vw - 32px));';

    document.addEventListener('DOMContentLoaded', () => {
        document.body.appendChild(aviso);
        document.body.appendChild(painel);
    });

    function controleUsbAtivo() {
        // Na FPGA com controle impresso, o joystick não faz nada.
        if (typeof modoHardware === 'undefined') return true;
        return modoHardware !== 'REAL' || tipoControle === 'USB';
    }

    function atualizarAviso() {
        if (!document.body.contains(aviso)) return;
        const precisaAviso = controleUsbAtivo() && indiceGamepad === null &&
            typeof tipoControle !== 'undefined' && tipoControle === 'USB';
        aviso.textContent = '🎮 Aperte qualquer botão do controle USB';
        aviso.style.display = precisaAviso ? '' : 'none';
    }

    function renderizarPainel(gp, apertados) {
        if (!calibrando) { painel.style.display = 'none'; return; }
        painel.style.display = '';
        const nome = gp ? gp.id : '(nenhum controle detectado: aperte um botão)';
        const mapa = mapaAtual(gp);
        let html = `<b>CONTROLE USB · calibração</b><br><small>${escapar(nome)}</small><br>` +
            `mapping: ${gp ? (gp.mapping || 'não padrão') : '-'}<br>` +
            `apertados agora: <b>${apertados.length ? apertados.join(', ') : '-'}</b>` +
            (gp ? ` · eixo0: ${gp.axes[0]?.toFixed(2) ?? '-'}` : '') + '<br><br>';
        if (passoCalibracao >= 0) {
            html += `Aperte o botão para <b style="color:#ffe680">${ACOES[passoCalibracao].rotulo}</b>` +
                ` (${passoCalibracao + 1}/${ACOES.length})<br><small>Esc cancela</small>`;
        } else {
            html += ACOES.map(a => `${a.rotulo}: botão ${mapa[a.id]}`).join('<br>') +
                `<br><br><small>${mapaSalvo ? 'Mapa salvo neste navegador' : 'Mapa padrão'}` +
                ' · C = reconfigurar · X = voltar ao padrão · G = fechar</small>';
        }
        painel.innerHTML = html;
    }

    function escapar(t) {
        return String(t).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
    }

    function alternarCalibracao() {
        calibrando = !calibrando;
        passoCalibracao = -1;
        if (!calibrando) painel.style.display = 'none';
    }

    // Teclas do painel de calibração (só com ele aberto)
    document.addEventListener('keydown', (e) => {
        if (!calibrando || e.repeat) return;
        const k = e.key.toUpperCase();
        if (k === 'C') { passoCalibracao = 0; mapaNovo = {}; e.stopImmediatePropagation(); }
        else if (k === 'X') {
            mapaSalvo = null;
            try { localStorage.removeItem(CHAVE_STORAGE); } catch (_) {}
            e.stopImmediatePropagation();
        } else if (k === 'ESCAPE') { passoCalibracao = -1; e.stopImmediatePropagation(); }
    }, true);

    // ---------------------------------------------------------------
    // Tradução botão -> ação
    // ---------------------------------------------------------------
    function enviarAcao(acao) {
        const agora = performance.now();
        if (agora - ultimoDisparo < INTERVALO_MIN_MS) return;
        ultimoDisparo = agora;

        if (typeof modoHardware !== 'undefined' && modoHardware === 'REAL') {
            if (tipoControle !== 'USB') return;
            // A FPGA decide: só repassamos o "aperto" para o UART_RX da placa.
            const byte = acao === 'DIR' ? 'S' : acao;
            if (ws && ws.readyState === WebSocket.OPEN) ws.send('BTN:' + byte);
            return;
        }

        // Simulação: mesma semântica dos botões da placa, pelas teclas equivalentes.
        const teclas = { '1': '1', '2': '2', '3': '3', '4': '4', S: 'M', I: 'I', R: 'R', DIR: 'ARROWRIGHT' };
        if (typeof acaoTecla === 'function') acaoTecla(teclas[acao]);
    }

    function lerGamepad() {
        const lista = navigator.getGamepads ? navigator.getGamepads() : [];
        let gp = indiceGamepad !== null ? lista[indiceGamepad] : null;
        if (!gp) {
            gp = Array.from(lista).find(Boolean) || null;
            indiceGamepad = gp ? gp.index : null;
            anteriores = [];
        }
        return gp;
    }

    function ciclo() {
        const gp = lerGamepad();
        const apertados = [];
        if (gp) {
            const mapa = mapaAtual(gp);
            const novos = [];
            gp.buttons.forEach((b, i) => {
                const ap = b.pressed || b.value > 0.5;
                if (ap) apertados.push(i);
                if (ap && !anteriores[i]) novos.push(i);
            });
            anteriores = gp.buttons.map(b => b.pressed || b.value > 0.5);

            if (calibrando && passoCalibracao >= 0) {
                if (novos.length) {
                    mapaNovo[ACOES[passoCalibracao].id] = novos[0];
                    passoCalibracao++;
                    if (passoCalibracao >= ACOES.length) {
                        mapaSalvo = mapaNovo;
                        try { localStorage.setItem(CHAVE_STORAGE, JSON.stringify(mapaSalvo)); } catch (_) {}
                        passoCalibracao = -1;
                    }
                }
            } else if (!calibrando && controleUsbAtivo()) {
                const lrApertados = apertados.includes(mapa.L) && apertados.includes(mapa.RR);
                const lrNovo = lrApertados && (novos.includes(mapa.L) || novos.includes(mapa.RR));
                if (lrNovo) {
                    enviarAcao('R');
                } else {
                    for (const acao of ['1', '2', '3', '4', 'S', 'I']) {
                        if (novos.includes(mapa[acao])) { enviarAcao(acao); break; }
                    }
                }
                // D-pad esquerda/direita: troca o modo (cartucho) na tela de seleção
                const eixo = gp.axes.length ? Math.abs(gp.axes[0]) > LIMIAR_EIXO ? Math.sign(gp.axes[0]) : 0 : 0;
                const dpadLR = (gp.buttons[14]?.pressed || gp.buttons[15]?.pressed) && gp.mapping === 'standard';
                const direcao = eixo || (dpadLR ? 1 : 0);
                if (direcao !== 0 && eixoAnterior === 0 && typeof currentScreen !== 'undefined' && currentScreen === 'mode') {
                    enviarAcao('DIR');
                }
                eixoAnterior = direcao;
            }
        }
        renderizarPainel(gp, apertados);
        atualizarAviso();
        requestAnimationFrame(ciclo);
    }

    window.addEventListener('gamepadconnected', (e) => {
        console.log(`🎮 Controle USB conectado: ${e.gamepad.id} (mapping: ${e.gamepad.mapping || 'não padrão'})`);
        indiceGamepad = e.gamepad.index;
        anteriores = [];
    });
    window.addEventListener('gamepaddisconnected', (e) => {
        console.warn(`🎮 Controle USB desconectado: ${e.gamepad.id}`);
        if (indiceGamepad === e.gamepad.index) indiceGamepad = null;
    });

    requestAnimationFrame(ciclo);

    window.ControleUSB = { alternarCalibracao };
})();
