/**
 * LiteralMente 2.0 - Sprites pixel desenhados a mao em codigo.
 * Cada sprite e uma matriz de caracteres: '.' = transparente; letras = cores da paleta.
 * Os sprites viram <canvas>/dataURL (com cache) e sao exibidos com image-rendering: pixelated.
 *
 * Uso no HTML:  <i data-sprite="estrela" data-escala="3" data-troca="y:l"></i>
 * Uso no JS:    Sprites.getSprite('coracao', 3)  -> dataURL
 */
(function () {
    'use strict';

    const PALETA = {
        k: '#2B2140', K: '#4A3F6B', p: '#FFF6E5', P: '#F3E0C2',
        l: '#C9B8E8', L: '#A595D1', s: '#A8D8EA', m: '#B5E2C4',
        M: '#6FB98F', y: '#FFE08A', o: '#FFC9A3', r: '#F6B5C6',
        R: '#F08A8A', g: '#8FD19E', Y: '#F7D774', b: '#8FB8F0',
    };

    const SPRITES = {
        // Mascote narrador "Lumi": lampada sorridente (frame normal e piscando)
        lumi: [
            '....kkkkkkkk....',
            '..kkyyyyyyyykk..',
            '.kyyppyyyyyyyyk.',
            '.kyppyyyyyyyyyk.',
            'kyypyyyyyyyyyyyk',
            'kyyyykyyyykyyyyk',
            'kyyyykyyyykyyyyk',
            'kyrryyyyyyyyrryk',
            'kyyyyyyyyyyyyyyk',
            'kyyyyykyykyyyyyk',
            'kyyyyyykkyyyyyyk',
            'kyyyyyyyyyyyyyyk',
            '.kyyyyyyyyyyyyk.',
            '..kkyyyyyyyykk..',
            '...kLLLLLLLLk...',
            '....kKKKKKKk....',
        ],
        lumi_pisca: [
            '....kkkkkkkk....',
            '..kkyyyyyyyykk..',
            '.kyyppyyyyyyyyk.',
            '.kyppyyyyyyyyyk.',
            'kyypyyyyyyyyyyyk',
            'kyyyyyyyyyyyyyyk',
            'kyyykkyyyykkyyyk',
            'kyrryyyyyyyyrryk',
            'kyyyyyyyyyyyyyyk',
            'kyyyyykyykyyyyyk',
            'kyyyyyykkyyyyyyk',
            'kyyyyyyyyyyyyyyk',
            '.kyyyyyyyyyyyyk.',
            '..kkyyyyyyyykk..',
            '...kLLLLLLLLk...',
            '....kKKKKKKk....',
        ],
        coracao: [
            '.kk.kk.',
            'kRpkRRk',
            'kRRRRRk',
            '.kRRRk.',
            '..kRk..',
            '...k...',
        ],
        estrela: [
            '....k....',
            '...kyk...',
            'kkkyyykkk',
            'kyyyyyyyk',
            '.kyyyyyk.',
            '..kyyyk..',
            '.kyykyyk.',
            '.kyk.kyk.',
            '.kk...kk.',
        ],
        cursor: [
            'k....',
            'kk...',
            'kyk..',
            'kyyk.',
            'kyk..',
            'kk...',
            'k....',
        ],
        check: [
            '......kk',
            '.....kMk',
            'k...kMk.',
            'kk.kMk..',
            'kMkMk...',
            '.kMk....',
            '..k.....',
        ],
        xis: [
            'kk...kk',
            'kRk.kRk',
            '.kRkRk.',
            '..kRk..',
            '.kRkRk.',
            'kRk.kRk',
            'kk...kk',
        ],
        sensor: [
            '......k..',
            '...k...k.',
            'k...k...k',
            'kk..k...k',
            'k...k...k',
            '...k...k.',
            '......k..',
        ],
        nuvem: [
            '.....kkkk.......',
            '...kkppppkkkk...',
            '..kppppppppppk..',
            '.kppppppppppppk.',
            'kPPPPPPPPPPPPPPk',
            '.kkkkkkkkkkkkkk.',
        ],
        // Cartucho "Decifrador de Indiretas": etiqueta com uma foto (ceu, sol e morro)
        cartucho_foto: [
            '..kkkkkkkkkkkk..',
            '.kLLLLLLLLLLLLk.',
            '.kLkkkkkkkkkkLk.',
            '.kLkssssyysskLk.',
            '.kLkssssyysskLk.',
            '.kLksssMsssskLk.',
            '.kLkssMMMssskLk.',
            '.kLksMMMMMsskLk.',
            '.kLkMMMMMMMMkLk.',
            '.kLkkkkkkkkkkLk.',
            '.kLLLLLLLLLLLLk.',
            '.kLLkkkkkkkkLLk.',
            '.kLLLLLLLLLLLLk.',
            '.kLLkkkkkkkkLLk.',
            '.kKKKKKKKKKKKKk.',
            '..kkkkkkkkkkkk..',
        ],
        // Cartucho "Detetive Vocal": etiqueta com lupa e ondas sonoras
        cartucho_voz: [
            '..kkkkkkkkkkkk..',
            '.kLLLLLLLLLLLLk.',
            '.kLkkkkkkkkkkLk.',
            '.kLkpkkkpbppkLk.',
            '.kLkkpsskpbpkLk.',
            '.kLkkssskpbpkLk.',
            '.kLkkssskpbpkLk.',
            '.kLkpkkkkbppkLk.',
            '.kLkppppkkppkLk.',
            '.kLkkkkkkkkkkLk.',
            '.kLLLLLLLLLLLLk.',
            '.kLLkkkkkkkkLLk.',
            '.kLLLLLLLLLLLLk.',
            '.kLLkkkkkkkkLLk.',
            '.kKKKKKKKKKKKKk.',
            '..kkkkkkkkkkkk..',
        ],
        // Tile 8x8 do fundo (diagonais lilas)
        tile: [
            'LlllLlll',
            'lLlllLll',
            'llLlllLl',
            'lllLlllL',
            'LlllLlll',
            'lLlllLll',
            'llLlllLl',
            'lllLlllL',
        ],
        // Estrela pequena do ceu da tela de titulo
        brilho: [
            '.p.',
            'ppp',
            '.p.',
        ],
    };

    const cache = new Map();

    function parseTroca(troca) {
        if (!troca) return null;
        if (typeof troca === 'object') return troca;
        const obj = {};
        String(troca).split(',').forEach(par => {
            const [de, para] = par.split(':');
            if (de && para) obj[de.trim()] = para.trim();
        });
        return obj;
    }

    /** Desenha o sprite em um canvas (escala inteira, sem suavizacao). */
    function getSpriteCanvas(nome, escala = 3, troca = null) {
        const matriz = SPRITES[nome];
        if (!matriz) throw new Error(`Sprite desconhecido: ${nome}`);
        const mapa = parseTroca(troca);
        const altura = matriz.length;
        const largura = Math.max(...matriz.map(l => l.length));
        const cv = document.createElement('canvas');
        cv.width = largura * escala;
        cv.height = altura * escala;
        const ctx = cv.getContext('2d');
        ctx.imageSmoothingEnabled = false;
        for (let y = 0; y < altura; y++) {
            const linha = matriz[y];
            for (let x = 0; x < linha.length; x++) {
                let c = linha[x];
                if (c === '.' || c === ' ') continue;
                if (mapa && mapa[c]) c = mapa[c];
                const cor = PALETA[c] || c;
                ctx.fillStyle = cor;
                ctx.fillRect(x * escala, y * escala, escala, escala);
            }
        }
        return cv;
    }

    /** dataURL do sprite (com cache). */
    function getSprite(nome, escala = 3, troca = null) {
        const chave = `${nome}|${escala}|${troca ? JSON.stringify(parseTroca(troca)) : ''}`;
        if (!cache.has(chave)) cache.set(chave, getSpriteCanvas(nome, escala, troca).toDataURL());
        return cache.get(chave);
    }

    function criarImgSprite(nome, escala = 3, troca = null, alt = '') {
        const img = document.createElement('img');
        img.className = 'sprite';
        img.src = getSprite(nome, escala, troca);
        img.alt = alt;
        img.draggable = false;
        const matriz = SPRITES[nome];
        img.width = Math.max(...matriz.map(l => l.length)) * escala;
        img.height = matriz.length * escala;
        img.dataset.spriteNome = nome;
        return img;
    }

    /** Preenche todos os elementos com data-sprite dentro de 'raiz'. */
    function preencherSprites(raiz = document) {
        raiz.querySelectorAll('[data-sprite]').forEach(el => {
            const nome = el.getAttribute('data-sprite');
            if (!SPRITES[nome]) return;
            const escala = parseInt(el.getAttribute('data-escala') || '3', 10);
            const troca = el.getAttribute('data-troca');
            const img = criarImgSprite(nome, escala, troca, el.getAttribute('aria-label') || '');
            if (!el.getAttribute('aria-label')) img.setAttribute('aria-hidden', 'true');
            el.replaceChildren(img);
        });
    }

    window.Sprites = { PALETA, SPRITES, getSprite, getSpriteCanvas, criarImgSprite, preencherSprites };
})();
