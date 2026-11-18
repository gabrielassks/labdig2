// Pagina do celular: recebe o relatorio por MQTT (WebSocket) e cai para HTTP se o broker falhar.
(function () {
    'use strict';
    const params = new URLSearchParams(location.search);
    const id = params.get('id') || '';
    const portaWs = params.get('ws') || '9001';
    const TOPICO_BASE = 'literalmente/relatorios';
    const $ = (i) => document.getElementById(i);
    let renderizado = false;

    function status(t) { $('status').textContent = t; }

    function nivelConf(peso) { return peso >= 2 ? 'Alta' : peso >= 1.5 ? 'Média' : 'Baixa'; }

    function renderizar(rel, origem) {
        if (renderizado) return;
        renderizado = true;
        const r = rel.resumo || {};
        const rodadas = rel.rodadas || [];
        const acertos = r.acertos != null ? r.acertos : rodadas.filter(x => x.acertou).length;
        const total = r.fases != null ? r.fases : rodadas.length;
        $('r-pontos').textContent = `${r.pontos || 0} / ${r.maximo || 140} XP`;
        $('r-nivel').textContent = r.nivel ? `Nível ${r.nivel} — ${r.titulo || ''}` : '';
        $('r-acertos').textContent = acertos;
        $('r-erros').textContent = total - acertos;
        $('r-dist').textContent = r.distancia_media_cm != null ? `${r.distancia_media_cm} cm` : 'Sem eco';
        $('r-tempo').textContent = r.tempo_medio_ms != null ? `${(r.tempo_medio_ms / 1000).toFixed(1)} s` : 'N/D';
        const lista = $('r-rodadas');
        lista.replaceChildren();
        rodadas.forEach((x, i) => {
            const linha = document.createElement('div');
            linha.className = 'rodada';
            const peso = x.peso != null ? x.peso : 1;
            const dist = x.distancia_cm != null ? `${x.distancia_cm} cm` : 'sem eco';
            const esq = document.createElement('span');
            esq.textContent = `${x.acertou ? '✅' : '❌'} Rodada ${x.fase || i + 1} · ${nivelConf(peso)} (${dist})`;
            const dir = document.createElement('strong');
            dir.textContent = `+${x.pontos || 0} XP`;
            linha.append(esq, dir);
            lista.appendChild(linha);
        });
        $('r-analise').textContent = rel.analise || '';
        $('sub').textContent = `${rel.modo === 'VIDEO' ? 'Detetive Vocal' : 'Decifrador de Indiretas'}${rel.inicio ? ' · ' + new Date(rel.inicio).toLocaleString('pt-BR') : ''}`;
        document.title = `Relatorio-LiteralMente-${id}`;
        $('relatorio').classList.remove('oculto');
        status(`Relatório recebido via ${origem}`);
    }

    function viaHttp() {
        if (renderizado) return;
        status('Buscando via HTTP…');
        fetch(`/api/partidas/${encodeURIComponent(id)}`)
            .then(r => (r.ok ? r.json() : Promise.reject()))
            .then(d => renderizar(d, 'HTTP'))
            .catch(() => status('Não foi possível carregar o relatório.'));
    }

    $('btn-pdf').addEventListener('click', () => window.print());

    if (!id) { status('Link inválido: falta o id da partida.'); return; }
    if (typeof mqtt === 'undefined') { viaHttp(); return; }

    const timer = setTimeout(viaHttp, 4000);
    try {
        const cli = mqtt.connect(`ws://${location.hostname}:${portaWs}`, { reconnectPeriod: 0, connectTimeout: 3000 });
        cli.on('connect', () => { status('Conectado ao MQTT, aguardando relatório…'); cli.subscribe(`${TOPICO_BASE}/${id}`, { qos: 1 }); });
        cli.on('message', (_t, msg) => {
            try { renderizar(JSON.parse(msg.toString()), 'MQTT'); clearTimeout(timer); cli.end(); } catch (_) {}
        });
        cli.on('error', () => { clearTimeout(timer); cli.end(true); viaHttp(); });
    } catch (_) { clearTimeout(timer); viaHttp(); }
})();
