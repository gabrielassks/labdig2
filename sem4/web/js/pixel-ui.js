/**
 * LiteralMente 2.0 - Componentes de interface pixel (sem dependencias externas).
 *  - escalarPalco: palco logico 960x540 escalado para a tela (letterbox)
 *  - digitarTexto: efeito de digitacao rapido (<= 0,8 s)
 *  - ajustarTexto: reduz a fonte ate o texto caber na caixa
 *  - MedidorEnergia: barra de XP segmentada que enche bloco a bloco
 *  - MedidorFPS: contador de quadros por segundo (evidencia do RF3: >= 30 FPS)
 *  - fundo de tiles, montanhas em camadas, estrelas e explosao de estrelas
 */
(function () {
    'use strict';

    const LARGURA_PALCO = 960;
    const ALTURA_PALCO = 540;

    const semMovimento = () =>
        document.documentElement.classList.contains('sem-movimento') ||
        window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    // ------------------------------------------------------------------
    // Palco 16:9
    // ------------------------------------------------------------------
    function escalarPalco(palco) {
        const aplicar = () => {
            const escala = Math.min(window.innerWidth / LARGURA_PALCO, window.innerHeight / ALTURA_PALCO);
            palco.style.setProperty('--escala', String(escala));
        };
        aplicar();
        window.addEventListener('resize', aplicar);
    }

    // ------------------------------------------------------------------
    // Texto
    // ------------------------------------------------------------------
    const tokensDigitacao = new WeakMap();

    /** Revela o texto aos poucos. O texto completo ja ocupa o espaco (sem "pulo" de layout). */
    function digitarTexto(el, texto, { maxMs = 800, passoMs = 16 } = {}) {
        const token = {};
        tokensDigitacao.set(el, token);
        el.setAttribute('aria-label', texto);
        if (semMovimento() || !texto) {
            el.textContent = texto;
            return Promise.resolve();
        }
        const visivel = document.createElement('span');
        const resto = document.createElement('span');
        resto.className = 'digitar__resto';
        resto.setAttribute('aria-hidden', 'true');
        resto.textContent = texto;
        el.replaceChildren(visivel, resto);

        const passos = Math.max(1, Math.floor(maxMs / passoMs));
        const porPasso = Math.max(1, Math.ceil(texto.length / passos));
        let i = 0;
        return new Promise(resolve => {
            const timer = setInterval(() => {
                if (tokensDigitacao.get(el) !== token) { clearInterval(timer); resolve(); return; }
                i = Math.min(texto.length, i + porPasso);
                visivel.textContent = texto.slice(0, i);
                resto.textContent = texto.slice(i);
                if (i >= texto.length) {
                    clearInterval(timer);
                    el.textContent = texto;
                    resolve();
                }
            }, passoMs);
        });
    }

    /** Diminui a fonte (em px logicos) ate o conteudo caber na altura do proprio elemento. */
    function ajustarTexto(el, { max = 17, min = 13 } = {}) {
        let tam = max;
        el.style.fontSize = tam + 'px';
        while (tam > min && el.scrollHeight > el.clientHeight + 1) {
            tam -= 0.5;
            el.style.fontSize = tam + 'px';
        }
        return tam;
    }

    // ------------------------------------------------------------------
    // Medidor de energia (XP)
    // ------------------------------------------------------------------
    class MedidorEnergia {
        constructor(el, { blocos = 20, maximo = 140, marcas = [35, 70, 105], passoMs = 70 } = {}) {
            this.el = el;
            this.blocos = blocos;
            this.maximo = maximo;
            this.passoMs = passoMs;
            this.cheios = 0;
            this.valor = 0;
            this.timer = null;
            el.classList.add('energia');
            el.setAttribute('role', 'meter');
            el.setAttribute('aria-valuemin', '0');
            el.setAttribute('aria-valuemax', String(maximo));
            el.replaceChildren();
            const blocosMarca = marcas.map(m => Math.round((m / maximo) * blocos));
            this.elsBlocos = [];
            for (let i = 0; i < blocos; i++) {
                const b = document.createElement('span');
                b.className = 'energia__bloco';
                if (blocosMarca.includes(i)) b.classList.add('marca');
                el.appendChild(b);
                this.elsBlocos.push(b);
            }
            this.definir(0, false);
        }

        blocosPara(valor) {
            return Math.max(0, Math.min(this.blocos, Math.floor((valor / this.maximo) * this.blocos + 1e-9)));
        }

        definir(valor, animar = true) {
            this.valor = valor;
            this.el.setAttribute('aria-valuenow', String(valor));
            const alvo = this.blocosPara(valor);
            clearInterval(this.timer);
            if (!animar || semMovimento() || alvo <= this.cheios) {
                this.cheios = alvo;
                this.elsBlocos.forEach((b, i) => { b.classList.toggle('cheio', i < alvo); b.classList.remove('novo'); });
                return;
            }
            this.timer = setInterval(() => {
                const b = this.elsBlocos[this.cheios];
                if (b) { b.classList.add('cheio', 'novo'); }
                this.cheios++;
                if (this.cheios >= alvo) clearInterval(this.timer);
            }, this.passoMs);
        }
    }

    // ------------------------------------------------------------------
    // Medidor de FPS (tecla F)
    // ------------------------------------------------------------------
    class MedidorFPS {
        constructor(el) {
            this.el = el;
            this.ativo = false;
            this.quadros = 0;
            this.inicioJanela = 0;
            this.amostras = [];
            this.raf = null;
        }
        alternar() { this.ativo ? this.parar() : this.iniciar(); }
        iniciar() {
            this.ativo = true;
            this.el.hidden = false;
            this.quadros = 0;
            this.amostras = [];
            this.inicioJanela = performance.now();
            const laco = (t) => {
                this.quadros++;
                const dt = t - this.inicioJanela;
                if (dt >= 500) {
                    const fps = (this.quadros * 1000) / dt;
                    this.amostras.push(fps);
                    if (this.amostras.length > 240) this.amostras.shift();
                    this.quadros = 0;
                    this.inicioJanela = t;
                    this.mostrar(fps);
                }
                if (this.ativo) this.raf = requestAnimationFrame(laco);
            };
            this.raf = requestAnimationFrame(laco);
            this.el.textContent = 'FPS ...';
        }
        parar() {
            this.ativo = false;
            cancelAnimationFrame(this.raf);
            this.el.hidden = true;
        }
        mostrar(fps) {
            const a = this.amostras;
            const min = Math.min(...a);
            const med = a.reduce((s, v) => s + v, 0) / a.length;
            const ok = min >= 30;
            this.el.classList.toggle('fps--ruim', !ok);
            this.el.textContent = `FPS ${fps.toFixed(0)} · MÍN ${min.toFixed(0)} · MÉD ${med.toFixed(1)} · ${ok ? 'RF3 OK' : 'ABAIXO DE 30'}`;
        }
    }

    // ------------------------------------------------------------------
    // Fundo, montanhas e particulas
    // ------------------------------------------------------------------
    function aplicarTileFundo() {
        if (!window.Sprites) return;
        document.documentElement.style.setProperty('--tile-fundo', `url(${Sprites.getSprite('tile', 6)})`);
    }

    /**
     * Gera uma faixa de montanhas "repetivel" (as pontas casam) em blocos de 3 px.
     * A altura e uma soma de senos com periodos inteiros -> a imagem pode repetir em X.
     */
    function gerarMontanhas({ largura = 480, altura = 160, base = 60, amplitude = 60, cor, corTopo, semente = 1 }) {
        const px = 3;
        const cv = document.createElement('canvas');
        cv.width = largura;
        cv.height = altura;
        const ctx = cv.getContext('2d');
        const colunas = largura / px;
        const f1 = 1 + (semente % 2), f2 = 3 + (semente % 3), f3 = 7;
        for (let c = 0; c < colunas; c++) {
            const t = (c / colunas) * Math.PI * 2;
            const h = base + amplitude * (0.55 * Math.sin(t * f1 + semente) + 0.3 * Math.sin(t * f2 + semente * 2) + 0.15 * Math.sin(t * f3));
            const hBloco = Math.max(px, Math.round(h / px) * px);
            ctx.fillStyle = cor;
            ctx.fillRect(c * px, altura - hBloco, px, hBloco);
            if (corTopo) {
                ctx.fillStyle = corTopo;
                ctx.fillRect(c * px, altura - hBloco, px, px);
            }
        }
        return cv.toDataURL();
    }

    function montarCenarioTitulo(ceu, camadas) {
        if (window.Sprites && ceu) {
            const pos = [[60, 40], [180, 90], [300, 30], [420, 70], [560, 45], [700, 100], [820, 35],
                         [900, 80], [120, 150], [640, 140], [760, 170], [240, 180]];
            pos.forEach(([x, y], i) => {
                const img = Sprites.criarImgSprite('brilho', 3);
                img.className = 'sprite brilho';
                img.style.left = x + 'px';
                img.style.top = y + 'px';
                img.style.animationDelay = `${(i * 0.7) % 4}s`;
                ceu.appendChild(img);
            });
        }
        const P = window.Sprites ? Sprites.PALETA : {};
        const config = [
            { cor: P.L, corTopo: P.l, base: 70, amplitude: 50, semente: 2 },
            { cor: P.K, corTopo: P.L, base: 45, amplitude: 40, semente: 5 },
            { cor: P.k, corTopo: P.K, base: 24, amplitude: 18, semente: 9 },
        ];
        camadas.forEach((el, i) => {
            if (el) el.style.backgroundImage = `url(${gerarMontanhas(config[i])})`;
        });
    }

    /** Explosao de estrelas pixel (acerto). */
    function explosaoEstrelas(container, n = 10) {
        if (!window.Sprites || semMovimento()) return;
        container.replaceChildren();
        for (let i = 0; i < n; i++) {
            const ang = (i / n) * Math.PI * 2;
            const dist = 110 + (i % 3) * 30;
            const img = Sprites.criarImgSprite('estrela', i % 2 ? 2 : 3);
            img.className = 'sprite estrela-voo';
            img.style.setProperty('--dx', `${Math.round(Math.cos(ang) * dist / 3) * 3}px`);
            img.style.setProperty('--dy', `${Math.round(Math.sin(ang) * dist * 0.6 / 3) * 3}px`);
            container.appendChild(img);
        }
        setTimeout(() => container.replaceChildren(), 1100);
    }

    /** Lumi pisca de vez em quando (troca de quadro). */
    function animarLumi() {
        if (!window.Sprites) return;
        const aberto = Sprites.getSprite('lumi', 3);
        setInterval(() => {
            if (semMovimento()) return;
            document.querySelectorAll('img[data-sprite-nome="lumi"]').forEach(img => {
                const original = img.src;
                const escala = Math.round(img.width / 16) || 3;
                img.src = Sprites.getSprite('lumi_pisca', escala);
                setTimeout(() => { img.src = original; }, 160);
            });
        }, 3600);
        return aberto;
    }

    window.PixelUI = {
        LARGURA_PALCO, ALTURA_PALCO, semMovimento,
        escalarPalco, digitarTexto, ajustarTexto,
        MedidorEnergia, MedidorFPS,
        aplicarTileFundo, gerarMontanhas, montarCenarioTitulo, explosaoEstrelas, animarLumi,
    };
})();
