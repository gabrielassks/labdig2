/**
 * LiteralMente 2.0 - Graficos pixel em <canvas> (sem bibliotecas externas).
 * Tudo e encaixado numa grade de 3 px: barras em blocos e linhas em degraus.
 *
 *   PixelCharts.graficoDegraus(canvas, { valores, max, rotulosX, marcasY, cores })
 *   PixelCharts.graficoBarras(canvas, { valores, max, rotulosX, cores, faixas, marcadores, sufixo })
 *   PixelCharts.mapaCalor(canvas, { linhas: [{ rotulo, valores }], colunas })
 */
(function () {
    'use strict';

    const G = 3; // grade de pixel
    const COR = {
        ink: '#2B2140', ink2: '#4A3F6B', paper: '#FFF6E5', paper2: '#F3E0C2',
        lilac: '#C9B8E8', lilac2: '#A595D1', mint: '#B5E2C4', mint2: '#6FB98F',
        butter: '#FFE08A', rose: '#F6B5C6', peach: '#FFC9A3', sky: '#A8D8EA',
    };
    const FONTE = 'Silkscreen, monospace';

    const snap = v => Math.round(v / G) * G;

    function preparar(canvas, altura) {
        const largura = Math.max(120, canvas.clientWidth || canvas.parentElement.clientWidth);
        const dpr = window.devicePixelRatio || 1;
        canvas.style.height = altura + 'px';
        canvas.width = Math.round(largura * dpr);
        canvas.height = Math.round(altura * dpr);
        const ctx = canvas.getContext('2d');
        ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
        ctx.imageSmoothingEnabled = false;
        ctx.clearRect(0, 0, largura, altura);
        return { ctx, w: largura, h: altura };
    }

    function bloco(ctx, x, y, w, h, cor) {
        ctx.fillStyle = cor;
        ctx.fillRect(snap(x), snap(y), Math.max(G, snap(w)), Math.max(G, snap(h)));
    }

    function texto(ctx, t, x, y, { cor = COR.ink2, tam = 9, alinhar = 'left', base = 'alphabetic', peso = 400 } = {}) {
        ctx.font = `${peso} ${tam}px ${FONTE}`;
        ctx.fillStyle = cor;
        ctx.textAlign = alinhar;
        ctx.textBaseline = base;
        ctx.fillText(String(t).toUpperCase(), Math.round(x), Math.round(y));
    }

    /** Area de plotagem + eixo Y com marcas. Retorna funcoes de escala. */
    function area(ctx, w, h, { max, passosY = 4, formatoY = v => v, margem = {} }) {
        const m = { esq: 42, dir: 12, topo: 18, base: 27, ...margem };
        const x0 = m.esq, x1 = w - m.dir, y0 = h - m.base, y1 = m.topo;
        const y = v => snap(y0 - (v / max) * (y0 - y1));
        for (let i = 0; i <= passosY; i++) {
            const v = (max / passosY) * i;
            const yy = y(v);
            for (let xx = x0; xx < x1; xx += G * 3) bloco(ctx, xx, yy, G, G, COR.lilac);
            texto(ctx, formatoY(Math.round(v)), x0 - 6, yy + 3, { alinhar: 'right' });
        }
        bloco(ctx, x0 - G, y1, G, y0 - y1 + G, COR.ink);
        bloco(ctx, x0 - G, y0, x1 - x0 + G, G, COR.ink);
        return { x0, x1, y0, y1, y };
    }

    function vazio(ctx, w, h, msg = 'Sem dados') {
        texto(ctx, msg, w / 2, h / 2, { alinhar: 'center', tam: 11 });
    }

    /**
     * Linha em degraus (XP acumulado etc.).
     * opcoes: valores[], max, rotulosX[], marcasY[], corPonto(i) opcional, rotuloValor(v) opcional
     */
    function graficoDegraus(canvas, { valores = [], max = 100, rotulosX = [], marcasY = [], corPonto, altura = 186, formatoY } = {}) {
        const { ctx, w, h } = preparar(canvas, altura);
        if (!valores.length) return vazio(ctx, w, h);
        const a = area(ctx, w, h, { max, formatoY });
        marcasY.forEach(m => {
            const yy = a.y(m);
            for (let xx = a.x0; xx < a.x1; xx += G * 2) bloco(ctx, xx, yy, G, G, COR.butter);
        });
        const n = valores.length;
        const passo = (a.x1 - a.x0) / n;
        const xc = i => snap(a.x0 + passo * (i + 0.5));

        // area preenchida em degraus
        for (let i = 0; i < n; i++) {
            const xi = snap(a.x0 + passo * i);
            const yi = a.y(valores[i]);
            bloco(ctx, xi, yi, snap(passo), a.y0 - yi, 'rgba(111,185,143,0.25)');
        }
        // contorno em degraus
        for (let i = 0; i < n; i++) {
            const xi = snap(a.x0 + passo * i);
            const yi = a.y(valores[i]);
            bloco(ctx, xi, yi - G, snap(passo), G * 2, COR.mint2);
            if (i > 0) {
                const yAnt = a.y(valores[i - 1]);
                bloco(ctx, xi, Math.min(yi, yAnt) - G, G * 2, Math.abs(yi - yAnt) + G * 2, COR.mint2);
            }
        }
        // pontos + rotulos
        for (let i = 0; i < n; i++) {
            const yi = a.y(valores[i]);
            bloco(ctx, xc(i) - G * 2, yi - G * 3, G * 4, G * 4, COR.ink);
            bloco(ctx, xc(i) - G, yi - G * 2, G * 2, G * 2, corPonto ? corPonto(i) : COR.butter);
            texto(ctx, valores[i], xc(i), yi - G * 5, { alinhar: 'center', cor: COR.ink });
            if (rotulosX[i] !== undefined) texto(ctx, rotulosX[i], xc(i), a.y0 + 18, { alinhar: 'center' });
        }
    }

    /**
     * Barras em blocos.
     * opcoes: valores[] (null = sem dado), max, rotulosX[], cores[] ou cor,
     *         faixas [{de, ate, cor}] (fundo), marcadores[] ('ok' | 'erro' | null), sufixo, rotuloNulo
     */
    function graficoBarras(canvas, { valores = [], max, rotulosX = [], cores, cor = COR.lilac2, faixas = [], marcadores = [],
        sufixo = '', rotuloNulo = 'S/ ECO', altura = 186, formatoY, rotulosValor } = {}) {
        const { ctx, w, h } = preparar(canvas, altura);
        if (!valores.length) return vazio(ctx, w, h);
        const maxReal = max || Math.max(1, ...valores.filter(v => v !== null));
        const a = area(ctx, w, h, { max: maxReal, formatoY, margem: { topo: 30 } });
        faixas.forEach(f => {
            const yTopo = a.y(Math.min(f.ate, maxReal));
            const yBase = a.y(f.de);
            bloco(ctx, a.x0, yTopo, a.x1 - a.x0, yBase - yTopo, f.cor);
            if (f.rotulo) texto(ctx, f.rotulo, a.x1 - 3, yTopo + 11, { alinhar: 'right', tam: 8, cor: COR.ink2 });
        });
        const n = valores.length;
        const passo = (a.x1 - a.x0) / n;
        const larg = Math.max(G * 3, Math.min(snap(passo * 0.56), G * 18));
        for (let i = 0; i < n; i++) {
            const xc = a.x0 + passo * (i + 0.5);
            const x = snap(xc - larg / 2);
            const v = valores[i];
            if (rotulosX[i] !== undefined) texto(ctx, rotulosX[i], xc, a.y0 + 18, { alinhar: 'center' });
            if (v === null || v === undefined) {
                // sem leitura: bloco tracejado baixo
                for (let yy = a.y0 - G * 6; yy < a.y0; yy += G * 2) bloco(ctx, x, yy, larg, G, COR.lilac2);
                texto(ctx, rotuloNulo, xc, a.y0 - G * 9, { alinhar: 'center', tam: 8 });
            } else {
                const yv = Math.min(a.y(Math.min(v, maxReal)), a.y0 - G);
                bloco(ctx, x - G, yv - G, larg + G * 2, a.y0 - yv + G, COR.ink);
                bloco(ctx, x, yv, larg, a.y0 - yv, cores ? cores[i] : cor);
                bloco(ctx, x, yv, larg, G, 'rgba(255,246,229,0.55)');
                const rot = rotulosValor ? rotulosValor[i] : `${v}${sufixo}`;
                texto(ctx, rot, xc, yv - G * 2, { alinhar: 'center', cor: COR.ink });
            }
            const mk = marcadores[i];
            if (mk && window.Sprites) {
                const sp = Sprites.getSpriteCanvas(mk === 'ok' ? 'check' : 'xis', 2);
                ctx.drawImage(sp, snap(xc - sp.width / 2), snap(a.y1 - 24));
            }
        }
    }

    const ESCALA_CALOR = [
        [0.0, '#F6B5C6'], [0.35, '#FFC9A3'], [0.6, '#FFE08A'], [0.8, '#B5E2C4'], [1.01, '#6FB98F'],
    ];
    function corCalor(v) {
        for (let i = ESCALA_CALOR.length - 1; i >= 0; i--) if (v >= ESCALA_CALOR[i][0]) return ESCALA_CALOR[i][1];
        return ESCALA_CALOR[0][1];
    }

    /** Mapa de calor: linhas x colunas, valores 0..1 (ou null). */
    function mapaCalor(canvas, { linhas = [], colunas = [], altura, detalhes } = {}) {
        const altLinha = 39;
        const { ctx, w, h } = preparar(canvas, altura || 30 + linhas.length * (altLinha + G * 2));
        if (!linhas.length) return vazio(ctx, w, h);
        const esq = 96, topo = 21;
        const larg = (w - esq - 6) / colunas.length;
        colunas.forEach((c, j) => texto(ctx, c, esq + larg * (j + 0.5), 12, { alinhar: 'center' }));
        linhas.forEach((l, i) => {
            const y = topo + i * (altLinha + G * 2);
            texto(ctx, l.rotulo, esq - 9, y + altLinha / 2 + 4, { alinhar: 'right', cor: COR.ink });
            l.valores.forEach((v, j) => {
                const x = esq + larg * j;
                bloco(ctx, x + G, y, larg - G * 2, altLinha, COR.ink);
                bloco(ctx, x + G * 2, y + G, larg - G * 4, altLinha - G * 2, v === null ? COR.paper2 : corCalor(v));
                const t = v === null ? '—' : `${Math.round(v * 100)}%`;
                texto(ctx, t, x + larg / 2, y + altLinha / 2 + 2, { alinhar: 'center', cor: COR.ink, tam: 10, peso: 700 });
                const d = detalhes && detalhes[i] && detalhes[i][j];
                if (d) texto(ctx, d, x + larg / 2, y + altLinha / 2 + 13, { alinhar: 'center', tam: 7 });
            });
        });
    }

    window.PixelCharts = { G, COR, graficoDegraus, graficoBarras, mapaCalor, corCalor };
})();
