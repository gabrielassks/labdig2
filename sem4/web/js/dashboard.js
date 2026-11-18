/**
 * LiteralMente 2.0 - Dashboard "Diario de Aventura".
 * Le as partidas salvas pelo servidor.py (GET /api/partidas), cruza com os CSVs das
 * perguntas e mostra a partida escolhida e a evolucao ao longo das sessoes.
 * Escuta o WebSocket para atualizar sozinho durante uma partida.
 */
(function () {
    'use strict';

    const { COR } = PixelCharts;
    const NOMES_MODO = { FOTO: 'Decifrador de Indiretas', VIDEO: 'Detetive Vocal' };
    const NOME_CURTO = { FOTO: 'Decifrador', VIDEO: 'Detetive' };
    const MAXIMO = 140;
    const LIMIARES = [35, 70, 105];

    let todas = [];          // partidas vindas da API
    let exemplos = false;
    let selecionadaId = null;
    const paramsUrl = new URLSearchParams(location.search);
    const idUrl = paramsUrl.get('id');
    const modoRelatorio = paramsUrl.get('relatorio') === '1';
    let perguntas = { FOTO: [], VIDEO: [] };
    let abaAtual = 'partida';

    const $ = id => document.getElementById(id);

    // ------------------------------------------------------------------
    // Utilitarios
    // ------------------------------------------------------------------
    function splitCSVLine(line) {
        const out = [];
        let cur = '', q = false;
        for (let i = 0; i < line.length; i++) {
            const c = line[i];
            if (c === '"') {
                if (q && line[i + 1] === '"') { cur += '"'; i++; } else q = !q;
            } else if (c === ',' && !q) { out.push(cur.trim()); cur = ''; } else cur += c;
        }
        out.push(cur.trim());
        return out;
    }
    function parseCSV(txt) {
        const linhas = txt.trim().split(/\r?\n/);
        const cab = splitCSVLine(linhas[0]);
        return linhas.slice(1).map(l => {
            const v = splitCSVLine(l), o = {};
            cab.forEach((h, i) => { o[h] = v[i] ?? ''; });
            o.id_fase = parseInt(o.id_fase, 10);
            o.gabarito = parseInt(o.gabarito, 10);
            return o;
        });
    }
    function el(tag, props = {}, ...filhos) {
        const e = document.createElement(tag);
        Object.entries(props).forEach(([k, v]) => {
            if (k === 'class') e.className = v;
            else if (k === 'dataset') Object.assign(e.dataset, v);
            else e[k] = v;
        });
        filhos.flat().forEach(f => e.append(f instanceof Node ? f : String(f)));
        return e;
    }
    const data = iso => new Date(iso);
    const fmtData = iso => data(iso).toLocaleString('pt-BR', { day: '2-digit', month: '2-digit', hour: '2-digit', minute: '2-digit' });
    const fmtDia = iso => data(iso).toLocaleDateString('pt-BR', { day: '2-digit', month: '2-digit' });
    const fmtSeg = ms => ms === null || ms === undefined ? '--' : `${(ms / 1000).toFixed(1).replace('.', ',')} s`;
    const fmtPeso = p => p === null || p === undefined ? '--' : `×${p.toFixed(1).replace('.', ',')}`;
    const media = arr => arr.length ? arr.reduce((a, b) => a + b, 0) / arr.length : null;

    function nivel(pontos) {
        if (pontos >= 105) return { n: 4, titulo: 'Mestre da Prosódia' };
        if (pontos >= 70) return { n: 3, titulo: 'Comunicador Confiante' };
        if (pontos >= 35) return { n: 2, titulo: 'Observador Atento' };
        return { n: 1, titulo: 'Explorador Iniciante' };
    }
    function corPeso(r) {
        if (!r.acertou) return 'l';
        return r.peso >= 2 ? 'M' : r.peso >= 1.5 ? 'y' : 'r';
    }
    function pergunta(modo, fase) {
        return (perguntas[modo] || []).find(q => q.id_fase === fase) || null;
    }

    function filtradas() {
        const m = $('f-modo').value, o = $('f-origem').value, s = $('f-status').value;
        return todas.filter(p => (!m || p.modo === m) && (!o || p.origem === o) && (!s || p.status === s));
    }

    // ------------------------------------------------------------------
    // Carga
    // ------------------------------------------------------------------
    async function carregarPerguntas() {
        for (const [modo, arq] of [['VIDEO', 'index.csv'], ['FOTO', 'index_fotos.csv']]) {
            try {
                const r = await fetch(`../assets/database/${arq}`);
                if (r.ok) perguntas[modo] = parseCSV(await r.text());
            } catch (e) { /* sem enunciados: a tabela mostra so a fase */ }
        }
    }

    async function carregarPartidas(manterSelecao = true) {
        try {
            const r = await fetch('/api/partidas', { cache: 'no-store' });
            if (!r.ok) throw new Error(r.status);
            const json = await r.json();
            todas = json.partidas || [];
            exemplos = Boolean(json.exemplos);
        } catch (e) {
            todas = [];
            mostrarAviso('Não foi possível ler as partidas. Abra esta página pelo servidor: python servidor.py --mock e acesse http://localhost:8000/web/dashboard.html');
            renderTudo();
            return;
        }
        if (exemplos) {
            mostrarAviso('Ainda não há partidas registradas. Mostrando partidas de EXEMPLO (dados simulados). Jogue uma partida ou rode simular_partidas.py.');
        } else {
            mostrarAviso('');
        }
        if (!manterSelecao || !todas.some(p => p.id === selecionadaId)) selecionadaId = null;
        if (!selecionadaId && idUrl && todas.some(p => p.id === idUrl)) selecionadaId = idUrl;
        renderTudo();
    }

    function mostrarAviso(t) {
        $('aviso').textContent = t;
        $('aviso').hidden = !t;
    }

    // ------------------------------------------------------------------
    // Render
    // ------------------------------------------------------------------
    function renderTudo() {
        const lista = filtradas();
        if (!lista.some(p => p.id === selecionadaId)) selecionadaId = lista[0]?.id || null;
        renderSaves(lista);
        renderPartida(lista.find(p => p.id === selecionadaId) || null, lista);
        renderProgresso(lista);
    }

    function renderSaves(lista) {
        $('saves-qtd').textContent = `(${lista.length})`;
        const ol = $('lista-saves');
        ol.replaceChildren();
        if (!lista.length) {
            ol.append(el('li', { class: 'dica' }, 'Nenhuma partida com esses filtros.'));
            return;
        }
        lista.forEach(p => {
            const selos = [];
            if (p.exemplo) selos.push(el('span', { class: 'selo selo--ex' }, 'EX'));
            selos.push(el('span', { class: `selo ${p.origem === 'fpga' ? 'selo--fpga' : 'selo--sim'}` }, p.origem === 'fpga' ? 'FPGA' : 'SIM'));
            if (p.status !== 'completa') selos.push(el('span', { class: 'selo selo--int' }, 'INT'));
            const btn = el('button', { class: 'save' + (p.id === selecionadaId ? ' ativo' : ''), type: 'button' },
                el('span', { class: 'save__linha1' }, el('span', {}, fmtData(p.inicio)), el('span', {}, ...selos)),
                el('span', { class: 'save__linha2' },
                    el('span', {}, NOME_CURTO[p.modo] || p.modo),
                    el('strong', {}, `${p.resumo?.pontos ?? 0} XP`)),
                p.apelido ? el('span', { class: 'save__apelido' }, p.apelido) : '');
            btn.addEventListener('click', () => {
                selecionadaId = p.id;
                if (abaAtual !== 'partida') trocarAba('partida');
                renderTudo();
            });
            ol.append(el('li', {}, btn));
        });
    }

    function tile(rot, val, det = '') {
        return el('div', { class: 'tile' },
            el('p', { class: 'tile__rot' }, rot),
            el('p', { class: 'tile__val' }, val),
            det ? el('p', { class: 'tile__det' }, det) : '');
    }

    function renderPartida(p, lista) {
        const form = $('form-anotacao');
        $('r-estrelas').replaceChildren();
        $('r-tiles').replaceChildren();
        $('tabela-fases').tBodies[0].replaceChildren();
        $('obs').replaceChildren();
        if (!p) {
            $('r-sub').textContent = '--';
            $('r-titulo').textContent = 'Nenhuma partida selecionada';
            ['g-jornada', 'g-dist', 'g-tempo'].forEach(id => PixelCharts.graficoBarras($(id), { valores: [] }));
            form.hidden = true;
            return;
        }
        form.hidden = false;
        const rs = p.rodadas || [];
        const r = p.resumo || {};
        const nv = nivel(r.pontos || 0);
        $('r-sub').textContent = `${NOMES_MODO[p.modo] || p.modo} · ${fmtData(p.inicio)} · ${p.origem === 'fpga' ? 'FPGA' : 'Simulação'} · ${p.status}`;
        $('r-titulo').textContent = `NV. ${nv.n} · ${nv.titulo}`;

        for (let f = 1; f <= 7; f++) {
            const rod = rs.find(x => x.fase === f);
            const img = rod ? Sprites.criarImgSprite('estrela', 3, `y:${corPeso(rod)}`) : Sprites.criarImgSprite('estrela', 3, 'y:P,k:L');
            img.title = rod ? `Fase ${f}: ${rod.acertou ? 'acerto' : 'erro'}` : `Fase ${f}: não jogada`;
            $('r-estrelas').append(img);
        }

        const duracao = (p.inicio && p.fim) ? Math.round((data(p.fim) - data(p.inicio)) / 1000) : null;
        const pesos = rs.filter(x => x.peso !== null && x.peso !== undefined).map(x => x.peso);
        $('r-tiles').append(
            tile('XP', `${r.pontos ?? 0}/${MAXIMO}`),
            tile('Acertos', `${r.acertos ?? 0}/${r.fases ?? rs.length}`),
            tile('Confiança média', pesos.length ? fmtPeso(media(pesos)) : '--'),
            tile('Distância média', r.distancia_media_cm !== null && r.distancia_media_cm !== undefined ? `${Math.round(r.distancia_media_cm)} cm` : '--'),
            tile('Resposta média', fmtSeg(r.tempo_medio_ms)),
            tile('Duração', duracao !== null ? `${Math.floor(duracao / 60)}:${String(duracao % 60).padStart(2, '0')}` : '--'),
        );

        $('in-apelido').value = p.apelido || '';
        $('in-notas').value = p.notas || '';
        $('in-apelido').disabled = $('in-notas').disabled = $('btn-salvar').disabled = Boolean(p.exemplo);
        $('salvo-msg').textContent = p.exemplo ? 'exemplo: só leitura' : '';

        // Graficos
        let acc = 0;
        const acumulado = rs.map(x => (acc += x.pontos || 0));
        PixelCharts.graficoDegraus($('g-jornada'), {
            valores: acumulado, max: MAXIMO, marcasY: LIMIARES, rotulosX: rs.map(x => `F${x.fase}`),
            corPonto: i => rs[i].acertou ? COR.butter : COR.rose,
        });
        const maxDist = Math.max(90, ...rs.map(x => x.distancia_cm || 0));
        PixelCharts.graficoBarras($('g-dist'), {
            valores: rs.map(x => x.distancia_cm ?? null),
            max: Math.ceil(maxDist / 30) * 30,
            rotulosX: rs.map(x => `F${x.fase}`),
            cores: rs.map(x => x.acertou ? COR.mint2 : COR.rose),
            marcadores: rs.map(x => x.acertou ? 'ok' : 'erro'),
            faixas: [
                { de: 0, ate: 30, cor: 'rgba(181,226,196,0.55)', rotulo: '×2,0' },
                { de: 30, ate: 60, cor: 'rgba(255,224,138,0.45)', rotulo: '×1,5' },
                { de: 60, ate: 999, cor: 'rgba(246,181,198,0.35)', rotulo: '×1,0' },
            ],
            sufixo: '',
        });
        const tempos = rs.map(x => x.tempo_resposta_ms === null || x.tempo_resposta_ms === undefined ? null : x.tempo_resposta_ms / 1000);
        PixelCharts.graficoBarras($('g-tempo'), {
            valores: tempos.map(t => t === null ? null : Math.round(t * 10) / 10),
            max: Math.max(6, Math.ceil(Math.max(...tempos.filter(t => t !== null), 0) / 3) * 3),
            rotulosX: rs.map(x => `F${x.fase}`),
            cores: rs.map(x => x.acertou ? COR.mint2 : COR.rose),
            rotulosValor: tempos.map(t => t === null ? '' : t.toFixed(1).replace('.', ',')),
            rotuloNulo: '--',
        });

        // Observacoes
        observacoes(p, lista).forEach(([txt, alerta]) => $('obs').append(el('li', { class: alerta ? 'alerta' : '' }, txt)));

        // Tabela
        const tb = $('tabela-fases').tBodies[0];
        rs.forEach(x => {
            const q = pergunta(p.modo, x.fase);
            const correta = q ? `${q.gabarito}. ${q[`alt_${q.gabarito}`]}` : '--';
            tb.append(el('tr', {},
                el('td', { class: 'num' }, `F${x.fase}`),
                el('td', {}, q ? q.entonacao : '--'),
                el('td', {}, correta),
                el('td', { class: x.acertou ? 'res-ok' : 'res-erro' }, x.acertou ? 'Acerto' : 'Erro'),
                el('td', { class: 'num' }, x.timeout ? 'sem eco' : (x.distancia_cm ?? '--') + (x.distancia_cm !== null ? ' cm' : '')),
                el('td', { class: 'num' }, fmtPeso(x.peso)),
                el('td', { class: 'num' }, `+${x.pontos ?? 0}`),
                el('td', { class: 'num' }, fmtSeg(x.tempo_resposta_ms)),
            ));
        });
    }

    /** Regras deterministicas (sem IA) para destacar padroes da partida. */
    function observacoes(p, lista) {
        const out = [];
        const rs = p.rodadas || [];
        if (!rs.length) return [['Partida sem rodadas registradas.', true]];
        const ok = rs.filter(r => r.acertou);
        const erro = rs.filter(r => !r.acertou);
        const dOk = media(ok.filter(r => r.distancia_cm !== null).map(r => r.distancia_cm));
        const dErro = media(erro.filter(r => r.distancia_cm !== null).map(r => r.distancia_cm));

        if (p.status !== 'completa') out.push([`Partida interrompida na fase ${rs[rs.length - 1].fase} de 7.`, true]);
        if (!erro.length) out.push(['Acertou todas as fases jogadas.', false]);
        if (dOk !== null && dErro !== null) {
            if (dOk + 5 < dErro) out.push([`Acertou mais quando respondeu perto do sensor (${Math.round(dOk)} cm nos acertos contra ${Math.round(dErro)} cm nos erros).`, false]);
            else if (dErro + 5 < dOk) out.push([`Nos erros a resposta foi dada mais perto (${Math.round(dErro)} cm) do que nos acertos (${Math.round(dOk)} cm): vale observar se houve pressa.`, true]);
            else out.push([`A distância foi parecida em acertos e erros (~${Math.round((dOk + dErro) / 2)} cm).`, false]);
        }
        const comTempo = rs.filter(r => r.tempo_resposta_ms !== null && r.tempo_resposta_ms !== undefined);
        if (comTempo.length) {
            const lenta = comTempo.reduce((a, b) => (b.tempo_resposta_ms > a.tempo_resposta_ms ? b : a));
            const q = pergunta(p.modo, lenta.fase);
            out.push([`Fase mais demorada: ${lenta.fase} (${fmtSeg(lenta.tempo_resposta_ms)}, ${lenta.acertou ? 'acerto' : 'erro'})${q ? ` — "${q.entonacao}"` : ''}.`, !lenta.acertou]);
        }
        if (erro.length) out.push([`Fases com erro: ${erro.map(r => r.fase).join(', ')}.`, true]);
        const timeouts = rs.filter(r => r.timeout).length;
        if (timeouts) out.push([`Sensor sem leitura em ${timeouts} fase(s) (D999). Confira a posição e a mira do sensor.`, true]);

        const anteriores = todas.filter(o => o.id !== p.id && o.modo === p.modo && o.status === 'completa' && o.inicio < p.inicio);
        if (anteriores.length) {
            const m = media(anteriores.map(o => o.resumo?.pontos || 0));
            const dif = (p.resumo?.pontos || 0) - m;
            const txt = Math.abs(dif) < 3 ? 'na média' : dif > 0 ? `${Math.round(dif)} XP acima da média` : `${Math.round(-dif)} XP abaixo da média`;
            out.push([`Resultado ${txt} das ${anteriores.length} partida(s) anteriores neste modo (média de ${Math.round(m)} XP).`, dif <= -3]);
        } else {
            out.push(['Primeira partida registrada neste modo: as próximas serão comparadas com ela.', false]);
        }
        return out;
    }

    function renderProgresso(lista) {
        const completas = lista.filter(p => p.status === 'completa').slice().sort((a, b) => (a.inicio < b.inicio ? -1 : 1));
        const rodadas = lista.flatMap(p => (p.rodadas || []).map(r => ({ ...r, modo: p.modo })));
        const acertos = rodadas.filter(r => r.acertou).length;
        const xps = completas.map(p => p.resumo?.pontos || 0);

        $('p-tiles').replaceChildren(
            tile('Partidas', String(lista.length), `${completas.length} completas`),
            tile('Taxa de acerto', rodadas.length ? `${Math.round((acertos / rodadas.length) * 100)}%` : '--', `${acertos}/${rodadas.length} rodadas`),
            tile('XP médio', xps.length ? String(Math.round(media(xps))) : '--', 'partidas completas'),
            tile('Melhor XP', xps.length ? String(Math.max(...xps)) : '--'),
            tile('Tendência', tendencia(xps)),
        );

        PixelCharts.graficoDegraus($('g-sessoes'), {
            valores: xps, max: MAXIMO, marcasY: LIMIARES,
            rotulosX: completas.map(p => fmtDia(p.inicio)),
            corPonto: i => completas[i].modo === 'VIDEO' ? COR.sky : COR.butter,
        });

        const taxa = modo => {
            const rr = rodadas.filter(r => r.modo === modo);
            return rr.length ? Math.round((rr.filter(r => r.acertou).length / rr.length) * 100) : null;
        };
        PixelCharts.graficoBarras($('g-modos'), {
            valores: [taxa('FOTO'), taxa('VIDEO')], max: 100,
            rotulosX: ['Decifrador', 'Detetive'], cores: [COR.butter, COR.sky],
            sufixo: '%', rotuloNulo: 'SEM DADOS', formatoY: v => `${v}%`,
        });

        const faixas = [
            ['Alta', r => r.peso >= 2 && !r.timeout, COR.mint2],
            ['Média', r => r.peso === 1.5, COR.butter],
            ['Baixa', r => r.peso === 1 && !r.timeout, COR.rose],
            ['Sem eco', r => r.timeout, COR.lilac2],
        ];
        PixelCharts.graficoBarras($('g-confianca'), {
            valores: faixas.map(([, f]) => rodadas.filter(f).length),
            rotulosX: faixas.map(([n]) => n), cores: faixas.map(([, , c]) => c),
            rotulosValor: faixas.map(([, f]) => {
                const tot = rodadas.filter(f);
                return tot.length ? `${tot.length} (${Math.round((tot.filter(r => r.acertou).length / tot.length) * 100)}% ok)` : '0';
            }),
        });

        const linhas = [], detalhes = [];
        ['FOTO', 'VIDEO'].forEach(modo => {
            const vals = [], det = [];
            for (let f = 1; f <= 7; f++) {
                const rr = rodadas.filter(r => r.modo === modo && r.fase === f);
                vals.push(rr.length ? rr.filter(r => r.acertou).length / rr.length : null);
                det.push(rr.length ? `${rr.filter(r => r.acertou).length}/${rr.length}` : '');
            }
            linhas.push({ rotulo: NOME_CURTO[modo], valores: vals });
            detalhes.push(det);
        });
        PixelCharts.mapaCalor($('g-calor'), { linhas, detalhes, colunas: [1, 2, 3, 4, 5, 6, 7].map(f => `F${f}`) });
    }

    function tendencia(xps) {
        if (xps.length < 4) return '--';
        const meio = Math.floor(xps.length / 2);
        const d = media(xps.slice(meio)) - media(xps.slice(0, meio));
        if (d > 5) return `Subindo +${Math.round(d)}`;
        if (d < -5) return `Caindo ${Math.round(d)}`;
        return 'Estável';
    }

    // ------------------------------------------------------------------
    // CSV
    // ------------------------------------------------------------------
    function linhasCSV(lista) {
        const cab = ['id', 'apelido', 'origem', 'modo', 'status', 'inicio', 'fase', 'enunciado', 'acertou',
            'distancia_cm', 'timeout', 'peso', 'pontos', 'tempo_resposta_s'];
        const esc = v => {
            const s = v === null || v === undefined ? '' : String(v);
            return /[;"\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
        };
        const num = v => (v === null || v === undefined ? '' : String(v).replace('.', ','));
        const out = [cab.join(';')];
        lista.forEach(p => (p.rodadas || []).forEach(r => {
            const q = pergunta(p.modo, r.fase);
            out.push([p.id, p.apelido || '', p.origem, p.modo, p.status, p.inicio, r.fase, q ? q.entonacao : '',
                r.acertou ? 1 : 0, r.distancia_cm ?? '', r.timeout ? 1 : 0, num(r.peso), r.pontos ?? '',
                r.tempo_resposta_ms === null || r.tempo_resposta_ms === undefined ? '' : num((r.tempo_resposta_ms / 1000).toFixed(2)),
            ].map(esc).join(';'));
        }));
        return out.join('\r\n');
    }
    function baixarCSV(lista, nome) {
        const blob = new Blob(['﻿' + linhasCSV(lista)], { type: 'text/csv;charset=utf-8' });
        const a = el('a', { href: URL.createObjectURL(blob), download: nome });
        document.body.append(a);
        a.click();
        setTimeout(() => { URL.revokeObjectURL(a.href); a.remove(); }, 500);
    }

    // ------------------------------------------------------------------
    // Ao vivo (WebSocket do servidor)
    // ------------------------------------------------------------------
    let wsVivo = null;
    let timerRecarga = null;
    function conectarAoVivo() {
        // Pagina HTTPS nao pode abrir ws:// (conteudo misto); o "ao vivo" so funciona em HTTP.
        if (location.protocol === 'https:') {
            $('ao-vivo').hidden = true;
            return;
        }
        let ws;
        try {
            ws = new WebSocket(`ws://${location.hostname || 'localhost'}:8765`);
        } catch (e) {
            return;
        }
        wsVivo = ws;
        ws.onopen = () => atualizarAoVivo();
        ws.onmessage = ev => {
            const c = String(ev.data).trim();
            if (c.startsWith('MODE:')) return;
            atualizarAoVivo();
            if (['F', 'R', 'M', 'V', 'S'].includes(c)) {
                clearTimeout(timerRecarga);
                timerRecarga = setTimeout(() => carregarPartidas(true), 400);
            }
        };
        ws.onclose = () => {
            $('ao-vivo-led').className = 'led';
            $('ao-vivo-texto').textContent = 'Servidor offline';
            $('ao-vivo').classList.remove('jogando');
            setTimeout(conectarAoVivo, 3000);
        };
    }
    async function atualizarAoVivo() {
        try {
            const r = await fetch('/api/estado', { cache: 'no-store' });
            const e = await r.json();
            const box = $('ao-vivo');
            if (e.ativa) {
                box.classList.add('jogando');
                $('ao-vivo-led').className = 'led online';
                $('ao-vivo-texto').textContent = `Partida em andamento · ${NOME_CURTO[e.modo]} · fase ${e.fase}/7 · ${e.pontos} XP`;
            } else {
                box.classList.remove('jogando');
                $('ao-vivo-led').className = 'led sim';
                $('ao-vivo-texto').textContent = 'Ao vivo · aguardando partida';
            }
        } catch (e) { /* servidor indisponivel */ }
    }

    // ------------------------------------------------------------------
    // Abas, filtros e anotacao
    // ------------------------------------------------------------------
    function trocarAba(aba) {
        abaAtual = aba;
        document.querySelectorAll('.aba-btn').forEach(b => {
            const ativo = b.dataset.aba === aba;
            b.classList.toggle('ativa', ativo);
            b.setAttribute('aria-selected', String(ativo));
        });
        $('aba-partida').hidden = aba !== 'partida';
        $('aba-progresso').hidden = aba !== 'progresso';
        renderTudo(); // canvas precisa estar visivel para medir a largura
    }

    async function salvarAnotacao(ev) {
        ev.preventDefault();
        const p = todas.find(x => x.id === selecionadaId);
        if (!p || p.exemplo) return;
        $('salvo-msg').textContent = 'salvando...';
        try {
            const r = await fetch(`/api/partidas/${encodeURIComponent(p.id)}/anotacao`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ apelido: $('in-apelido').value, notas: $('in-notas').value }),
            });
            const j = await r.json();
            if (!r.ok) throw new Error(j.erro || r.status);
            p.apelido = j.apelido;
            p.notas = j.notas;
            $('salvo-msg').textContent = 'salvo!';
            renderSaves(filtradas());
        } catch (e) {
            $('salvo-msg').textContent = `erro ao salvar (${e.message})`;
        }
    }

    // ------------------------------------------------------------------
    // Relatorio em PDF (modo celular): captura #aba-partida e fatia em paginas A4
    // ------------------------------------------------------------------
    const LARGURA_PDF = 760; // px: largura fixa do layout capturado (A4 retrato)
    let pdfPronto = null;    // File gerado (reaproveitado: o share precisa do toque "fresco")

    function nomePdf() { return `Relatorio-LiteralMente-${selecionadaId || 'partida'}.pdf`; }
    const proximoQuadro = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));

    async function gerarPdf() {
        if (!window.html2canvas || !window.jspdf) throw new Error('bibliotecas de PDF não carregaram');
        const alvo = $('aba-partida');
        document.body.classList.add('gerando-pdf');
        alvo.style.width = LARGURA_PDF + 'px';
        try {
            // Redesenha os graficos na largura do PDF: o canvas e capturado do jeito que esta,
            // entao bitmap e caixa precisam ter a mesma proporcao (senao o grafico estica).
            renderTudo();
            await proximoQuadro();
            const canvas = await html2canvas(alvo, { scale: 2, backgroundColor: '#ffffff', useCORS: true });
            const pdf = new window.jspdf.jsPDF({ unit: 'mm', format: 'a4' });
            const larg = pdf.internal.pageSize.getWidth() - 16;
            const altPag = pdf.internal.pageSize.getHeight() - 16;
            const pxPorMm = canvas.width / larg;
            const pxPag = Math.floor(altPag * pxPorMm);
            for (let y = 0, pag = 0; y < canvas.height; y += pxPag, pag++) {
                const fatia = document.createElement('canvas');
                fatia.width = canvas.width;
                fatia.height = Math.min(pxPag, canvas.height - y);
                fatia.getContext('2d').drawImage(canvas, 0, y, canvas.width, fatia.height, 0, 0, canvas.width, fatia.height);
                if (pag) pdf.addPage();
                pdf.addImage(fatia.toDataURL('image/jpeg', 0.92), 'JPEG', 8, 8, larg, fatia.height / pxPorMm);
            }
            return new File([pdf.output('blob')], nomePdf(), { type: 'application/pdf' });
        } finally {
            alvo.style.width = '';
            document.body.classList.remove('gerando-pdf');
            renderTudo();
        }
    }

    function baixarArquivo(arquivo) {
        const a = document.createElement('a');
        a.href = URL.createObjectURL(arquivo);
        a.download = arquivo.name;
        document.body.appendChild(a);
        a.click();
        a.remove();
        setTimeout(() => URL.revokeObjectURL(a.href), 2000);
    }

    function podeCompartilharArquivo() {
        if (!window.isSecureContext || !navigator.canShare) return false;
        try {
            return navigator.canShare({ files: [new File(['x'], 't.pdf', { type: 'application/pdf' })] });
        } catch (e) { return false; }
    }

    async function obterPdf() {
        if (!pdfPronto || pdfPronto.name !== nomePdf()) pdfPronto = await gerarPdf();
        return pdfPronto;
    }

    async function compartilharPdf() {
        const msg = $('pdf-msg');
        if (!podeCompartilharArquivo()) {
            msg.textContent = location.protocol !== 'https:'
                ? 'Para enviar direto, abra pelo QR Code em HTTPS (o servidor precisa do pacote "cryptography"). Use "Baixar PDF" por enquanto.'
                : 'Este navegador não compartilha arquivos. Use o Chrome (Android) ou o Safari (iPhone), ou "Baixar PDF".';
            return;
        }
        try {
            const novo = !pdfPronto || pdfPronto.name !== nomePdf();
            if (novo) msg.textContent = 'gerando PDF...';
            const arquivo = await obterPdf();
            // So o arquivo, sem texto: com texto junto, o WhatsApp as vezes envia apenas o texto.
            await navigator.share({ files: [arquivo], title: arquivo.name });
            msg.textContent = '';
        } catch (e) {
            if (e.name === 'AbortError') { msg.textContent = ''; return; }
            if (e.name === 'NotAllowedError') {
                // Gerar o PDF demorou e o navegador "esqueceu" o toque: o arquivo ja esta pronto agora.
                msg.textContent = 'PDF pronto! Toque em "Enviar PDF" de novo.';
                return;
            }
            msg.textContent = `erro ao compartilhar (${e.message})`;
        }
    }

    async function baixarPdf() {
        const msg = $('pdf-msg');
        msg.textContent = 'gerando PDF...';
        try {
            baixarArquivo(await obterPdf());
            msg.textContent = 'PDF baixado.';
        } catch (e) {
            msg.textContent = `erro ao gerar o PDF (${e.message})`;
        }
    }

    function iniciarModoRelatorio() {
        document.body.classList.add('modo-relatorio');
        $('barra-relatorio').hidden = false;
        $('btn-compartilhar').addEventListener('click', compartilharPdf);
        $('btn-baixar-pdf').addEventListener('click', baixarPdf);
    }

    window.addEventListener('load', async () => {
        if (modoRelatorio) iniciarModoRelatorio();
        PixelUI.aplicarTileFundo();
        Sprites.preencherSprites();
        PixelUI.animarLumi();
        document.querySelectorAll('.aba-btn').forEach(b => b.addEventListener('click', () => trocarAba(b.dataset.aba)));
        ['f-modo', 'f-origem', 'f-status'].forEach(id => $(id).addEventListener('change', renderTudo));
        $('form-anotacao').addEventListener('submit', salvarAnotacao);
        $('btn-csv-partida').addEventListener('click', () => {
            const p = todas.find(x => x.id === selecionadaId);
            if (p) baixarCSV([p], `partida_${p.id}.csv`);
        });
        $('btn-csv-todas').addEventListener('click', () => baixarCSV(filtradas(), 'partidas_literalmente.csv'));
        let timerResize;
        window.addEventListener('resize', () => { clearTimeout(timerResize); timerResize = setTimeout(renderTudo, 150); });

        const aba = new URLSearchParams(location.search).get('aba');
        try { await document.fonts.load('10px Silkscreen'); } catch (e) { /* segue com fonte reserva */ }
        await carregarPerguntas();
        await carregarPartidas(false);
        if (aba === 'progresso') trocarAba('progresso');
        conectarAoVivo();
    });
})();
