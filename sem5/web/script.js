/**
 * LiteralMente 2.0 - Logica do jogo (Semana 3)
 * Selecao de modos (M/V) + Sensor HC-SR04 + Pontuacao Ponderada (RF2) + Barra de Pontuacao (RF3)
 *
 * Protocolo recebido da FPGA (ou do simulador), via servidor.py -> WebSocket:
 *   'R'        reset: tela escura 'insira o cartucho para iniciar'
 *   'I'        botao iniciar (cartucho inserido): tela de titulo com a logo
 *   'M' / 'V'  tela de selecao (Decifrador de Indiretas / Detetive Vocal)
 *   'S'        inicio da partida            '1' / '0'  acerto / erro
 *   'Dxxx'     distancia em cm (999 = timeout)
 *   'P'        proxima fase   'F' fim de jogo
 *
 * No modo simulacao, as respostas do teclado/mouse tambem viajam pelo WebSocket
 * ('1Dxxx', '0Dxxx', 'P', 'F'), pelo mesmo caminho da FPGA, para que o servidor
 * registre a partida. Sem servidor (arquivo aberto direto), tudo roda localmente.
 */
console.log("LiteralMente 2.0 (Semana 3) carregado.");

const stage = document.getElementById('stage');
const screens = {
    insert: document.getElementById('screen-insert'),
    start: document.getElementById('screen-start'),
    mode: document.getElementById('screen-mode'),
    question: document.getElementById('screen-question'),
    end: document.getElementById('screen-end')
};
const feedbackOverlay = document.getElementById('feedback');

const videoPlayer = document.getElementById('question-video');
const imagePlayer = document.getElementById('question-image');

// Variáveis de Estado Global
let dbQuestionsVideo = [];
let dbQuestionsFoto = [];
let dbQuestions = [];
let modoSelecionado = 'FOTO'; // 'FOTO' (padrão inicial) ou 'VIDEO'
let modoTravado = false;      // Trava o modo enquanto uma partida está em andamento
let currentQuestionIndex = 0;
let correctAnswersCount = 0;
let totalPlaysCount = 0;
let weightedScoreTotal = 0;
let isAnimating = false;
let currentScreen = 'insert'; // 'insert' | 'start' | 'mode' | 'question' | 'feedback' | 'end'
let videoLoopTimeout = null;

// Estado do Sensor HC-SR04 (RF1) e Pontuação Ponderada (RF2)
let ultimaDistanciaCm = null;
let UltimoCodigoDistancia = "---";
let historicoFases = [];      // [{acertou, distancia, codigo, peso, pontos}]
let ws = null;
let modoHardware = "MOCK";
let tipoControle = "IMPRESSO";   // 'USB' quando o servidor roda com --controle usb
let wsConectado = false;
let recebendoDistanciaDaRodada = false;
let ultimoResultadoRodada = null; // true (acerto), false (erro), ou null
let pontuacaoRodadaContabilizada = false;
let aguardandoResposta = false;   // evita enviar duas respostas na mesma fase
let aguardandoAvanco = false;     // evita enviar dois 'P'

// Componentes visuais
let medidorHud = null;
let medidorFim = null;
let medidorFps = null;

const NOMES_MODO = { FOTO: 'Decifrador de Indiretas', VIDEO: 'Detetive Vocal' };
const TRANSICAO_MS = 300; // mesmo valor de ATRASO_TRANSICAO_MS no servidor.py

// Fallback CSV - Modo Vídeos (Caso fetch local falhe por causa de CORS)
const fallbackCSVVideo = `id_fase,entonacao,caminho_video,alt_1,alt_2,alt_3,alt_4,gabarito
1,Ênfase em 'I' (Eu),vid/vid-1/vid-1.mp4,Fui eu quem disse,Outra pessoa disse isso,Ninguém disse nada,Eu esqueci o que disse,2
2,Ênfase em 'Never' (Nunca),vid/vid-2/vid-2.mp4,Eu disse isso ontem,Eu disse baixinho,Eu absolutamente não disse isso,Eu talvez tenha dito,3
3,Ênfase em 'Said' (Disse),vid/vid-3/vid-3.mp4,Eu escrevi ou dei a entender,Eu falei isso gritando,Eu disse para todo mundo,Ela escutou errado,1
4,Ênfase em 'She' (Ela),vid/vid-4/vid-4.mp4,Ela roubou mesmo,Fui eu quem roubou,Ninguém roubou nada,Foi outra pessoa que roubou,4
5,Ênfase em 'Stole' (Roubou),vid/vid-5/vid-5.mp4,Ela apenas pegou emprestado,Ela escondeu por brincadeira,Ela roubou e fugiu,Ela perdeu o dinheiro,1
6,Ênfase em 'My' (Meu),vid/vid-6/vid-6.mp4,Ela roubou o meu dinheiro,O dinheiro era de outra pessoa,O dinheiro era de mentira,Eu dei o dinheiro para ela,2
7,Ênfase em 'Money' (Dinheiro),vid/vid-7/vid-7.mp4,Ela pegou outra coisa que não era dinheiro,Ela roubou exatamente o dinheiro,Ela não pegou nada meu,Ela rasgou o dinheiro,1`;

// Fallback CSV - Modo Decifrador de Indiretas (Caso fetch local falhe por causa de CORS)
const fallbackCSVFoto = `id_fase,entonacao,caminho_video,alt_1,alt_2,alt_3,alt_4,gabarito
1,"O que a pessoa realmente espera ao dizer isso?",photo/photo-1/literalmente_1.png,"Apenas informar a temperatura exata da sala como curiosidade científica.","Avisar que vai começar a nevar lá fora.","Reclamar que não gosta de estudar com você.","Pedir indiretamente para fechar a janela ou pegar um agasalho.",4
2,"No contexto escolar ou de trabalho, o que significa 'seria interessante revisar'?",photo/photo-2/literalmente_2.png,"É apenas uma ideia solta e opcional; o texto já está perfeito.","O professor achou o parágrafo tão curioso que quer ler de novo.","É um pedido direto de correção; há um erro ali que precisa ser refeito.","O trabalho foi cancelado e não precisa mais ser entregue.",3
3,"Qual é a função social dessa pergunta nesse exato momento?",photo/photo-3/literalmente_3.png,"É um convite para abrir um novo debate longo de meia hora sobre cada detalhe.","É uma fórmula para encerrar a conversa rápido, esperando apenas um 'sim' para todos saírem.","O líder esqueceu o que acabou de falar e precisa que alguém repita tudo.","Ele está fazendo uma prova oral valendo nota com o grupo.",2
4,"Por que as pessoas usam a frase 'não precisa, imagina' em datas especiais?",photo/photo-4/literalmente_4.png,"Porque é proibido por lei receber presentes ou parabéns no aniversário.","Porque a pessoa odeia ganhar coisas boas dos amigos.","É uma ordem severa para você ir embora imediatamente.","É uma regra social de modéstia para não parecer interesseiro, mas um gesto ou lembrança ainda deixará a pessoa feliz.",4
5,"O que a expressão figurada 'quebrar o galho' significa nessa conversa?",photo/photo-5/literalmente_5.png,"Ir até o jardim da escola e arrancar um pedaço de árvore.","Fazer um favor e ajudar a resolver um problema improvisado (emprestar a calculadora).","Estragar o material escolar do colega de propósito.","Desistir de assistir à aula de matemática.",2
6,"Olhando para o corpo da pessoa e a situação, o que essa frase indica?",photo/photo-6/literalmente_6.png,"Que ela está super animada e concorda 100% com a sua escolha.","Que ela não tem opinião nenhuma e adorou ser ignorada.","Que ela tem uma preferência e ficou chateada; vale parar e perguntar a opinião dela de forma direta.","Que ela acabou de perder a memória sobre o que estavam conversando.",3
7,"Segundo a boa comunicação direta, qual é a melhor pergunta-'atalho' para evitar mal-entendidos nessa hora?",photo/photo-7/literalmente_7.png,"'Sinto muito por isso. Você quer que eu te ajude a pensar numa solução prática ou quer só desabafar?'","Ficar em silêncio absoluto e sair andando sem falar nada para não incomodar.","Fingir que entendeu tudo fazendo caras e bocas até ficar exausto.","Dizer que ele está errado em se sentir cansado porque o dia tem 24 horas para todo mundo.",1`;

function splitCSVLine(line) {
    const result = [];
    let current = '';
    let inQuotes = false;
    for (let i = 0; i < line.length; i++) {
        const ch = line[i];
        if (ch === '"') {
            if (inQuotes && line[i + 1] === '"') {
                current += '"';
                i++;
            } else {
                inQuotes = !inQuotes;
            }
        } else if (ch === ',' && !inQuotes) {
            result.push(current.trim());
            current = '';
        } else {
            current += ch;
        }
    }
    result.push(current.trim());
    return result;
}

function parseCSV(csvText) {
    const lines = csvText.trim().split(/\r?\n/);
    const headers = splitCSVLine(lines[0]);
    return lines.slice(1).map(line => {
        const values = splitCSVLine(line);
        const obj = {};
        headers.forEach((header, i) => {
            obj[header] = values[i] !== undefined ? values[i] : '';
        });
        obj.id_fase = parseInt(obj.id_fase, 10);
        obj.gabarito = parseInt(obj.gabarito, 10);
        return obj;
    });
}

async function initDatabase() {
    try {
        const responseVideo = await fetch('../assets/database/index.csv');
        if (!responseVideo.ok) throw new Error('Não foi possível ler o CSV de vídeos.');
        dbQuestionsVideo = parseCSV(await responseVideo.text());
    } catch (e) {
        console.warn("Fetch de vídeos bloqueado. Usando fallback interno.", e);
        dbQuestionsVideo = parseCSV(fallbackCSVVideo);
    }

    try {
        const responseFoto = await fetch('../assets/database/index_fotos.csv');
        if (!responseFoto.ok) throw new Error('Não foi possível ler o CSV de fotos.');
        dbQuestionsFoto = parseCSV(await responseFoto.text());
    } catch (e) {
        console.warn("Fetch de fotos bloqueado. Usando fallback interno.", e);
        dbQuestionsFoto = parseCSV(fallbackCSVFoto);
    }

    dbQuestions = modoSelecionado === 'VIDEO' ? dbQuestionsVideo : dbQuestionsFoto;
}

/**
 * Troca de tela. 'feedback' nao e uma tela separada: abre a sobreposicao
 * por cima da tela de pergunta (o medidor de pontuação continua visivel).
 */
function transitionTo(screenName) {
    isAnimating = true;
    currentScreen = screenName;
    stage.dataset.tela = screenName;

    const secao = screenName === 'feedback' ? 'question' : screenName;
    Object.entries(screens).forEach(([nome, el]) => el.classList.toggle('active', nome === secao));
    feedbackOverlay.classList.toggle('aberto', screenName === 'feedback');

    setTimeout(() => {
        isAnimating = false;
    }, TRANSICAO_MS);
}

const PONTUACAO_MAXIMA_PARTIDA = 140; // 7 fases * 20 XP max (peso 2.0x)
// Limiares de nível = marcas do medidor (blocos 5, 10 e 15 de 20) = servidor.py (NIVEIS)
const LIMIARES_NIVEL = [35, 70, 105];

function obterNivelBarraPontuacao(xpTotal) {
    if (xpTotal >= 105) return { nivel: 4, rotulo: 'NV. 4', titulo: 'Mestre da Prosódia' };
    if (xpTotal >= 70)  return { nivel: 3, rotulo: 'NV. 3', titulo: 'Comunicador Confiante' };
    if (xpTotal >= 35)  return { nivel: 2, rotulo: 'NV. 2', titulo: 'Observador Atento' };
    return { nivel: 1, rotulo: 'NV. 1', titulo: 'Explorador Iniciante' };
}

/**
 * Atualiza e anima a Barra de Pontuação estilo RPG (RF3).
 * Equivalente a PC_animar_barra_de_pontuacao(pts_rodada, peso_confianca):
 * o medidor de pontuação do rodapé enche bloco a bloco.
 */
function animarBarraDePontuacao(ptsRodada = 0, pesoConfianca = 1.0, nivelTexto = '') {
    const infoNivel = obterNivelBarraPontuacao(weightedScoreTotal);

    if (medidorHud) medidorHud.definir(weightedScoreTotal, ptsRodada > 0);
    setTexto('rpg-level-badge', infoNivel.rotulo);
    setTexto('rpg-vertical-score', `${weightedScoreTotal}/${PONTUACAO_MAXIMA_PARTIDA}`);
    setTexto('rpg-vertical-mult', `×${pesoConfianca.toFixed(1)}`);

    // Tela de fim de jogo (PC_exibir_resumo_e_barra_final)
    setTexto('end-rpg-level', infoNivel.rotulo);
    setTexto('end-rpg-rank', infoNivel.titulo);
    setTexto('end-rpg-total-label', `${weightedScoreTotal}/${PONTUACAO_MAXIMA_PARTIDA} XP`);

    if (nivelTexto) console.log(`[Barra] ${nivelTexto}`);
}

function setTexto(id, texto) {
    const el = document.getElementById(id);
    if (el) el.textContent = texto;
}

function atualizarIndicadorFaseHUD() {
    const total = dbQuestions.length || 7;
    const atual = Math.min(currentQuestionIndex + 1, total);
    setTexto('hud-phase-indicator', `${atual}/${total}`);
    const diamantes = document.getElementById('hud-diamantes');
    if (diamantes) {
        diamantes.replaceChildren();
        for (let i = 0; i < total; i++) {
            const d = document.createElement('span');
            d.className = 'diamante' + (i < currentQuestionIndex ? ' feito' : i === currentQuestionIndex ? ' atual' : '');
            diamantes.appendChild(d);
        }
    }
    setTexto('hud-modo-nome', NOMES_MODO[modoSelecionado].toUpperCase());
}

/**
 * Classifica a distância em níveis de confiança conforme Figura 10 da Semana 2 (RF2):
 * - distancia < 30 cm  -> peso 2.0 (Alta confiança)
 * - distancia < 60 cm  -> peso 1.5 (Média confiança)
 * - distancia >= 60 cm -> peso 1.0 (Baixa confiança)
 */
function calcularPesoConfianca(distanciaCm) {
    if (distanciaCm === null || isNaN(distanciaCm) || distanciaCm >= 999) {
        return { peso: 1.0, nivelTexto: 'Sem leitura (timeout)', nivel: 0 };
    }
    if (distanciaCm < 30) return { peso: 2.0, nivelTexto: 'Alta confiança', nivel: 3 };
    if (distanciaCm < 60) return { peso: 1.5, nivelTexto: 'Média confiança', nivel: 2 };
    return { peso: 1.0, nivelTexto: 'Baixa confiança', nivel: 1 };
}

function atualizarSensorHUD(cm, codigo) {
    const info = calcularPesoConfianca(cm);
    const prox = document.getElementById('hud-prox');
    if (prox) prox.dataset.nivel = String(info.nivel);
    setTexto('hud-distance-value', cm === null ? (codigo === '---' ? '-- cm' : 'SEM ECO') : `${cm} cm`);
    setTexto('rpg-vertical-mult', `×${info.peso.toFixed(1)}`);
}

/** Soma os pontos da rodada quando o veredito ('1'/'0') e a distância (Dxxx) já chegaram. */
function consolidarPontuacaoDaRodada() {
    if (pontuacaoRodadaContabilizada || ultimoResultadoRodada === null || !recebendoDistanciaDaRodada) {
        return;
    }
    pontuacaoRodadaContabilizada = true;

    const { peso, nivelTexto } = calcularPesoConfianca(ultimaDistanciaCm);
    const pontosRodada = ultimoResultadoRodada ? Math.round(10 * peso) : 0;
    weightedScoreTotal += pontosRodada;

    const gain = document.getElementById('feedback-rpg-gain');
    if (gain) {
        gain.textContent = `+${pontosRodada} XP`;
        gain.classList.remove('sobe');
        void gain.offsetWidth;
        gain.classList.add('sobe');
    }
    const info = document.getElementById('feedback-distance-info');
    if (info) {
        info.replaceChildren();
        if (ultimaDistanciaCm === null) {
            info.append('Sensor sem leitura nesta resposta · ', negrito(`×${peso.toFixed(1)}`));
        } else {
            info.append('Você respondeu a ', negrito(`${ultimaDistanciaCm} cm`), ` · ${nivelTexto.toUpperCase()} `, negrito(`×${peso.toFixed(1)}`));
        }
    }

    animarBarraDePontuacao(pontosRodada, peso,
        `${UltimoCodigoDistancia} · ${nivelTexto} → +${pontosRodada} XP (total ${weightedScoreTotal})`);

    historicoFases[currentQuestionIndex] = {
        acertou: ultimoResultadoRodada,
        distancia: ultimaDistanciaCm,
        codigo: UltimoCodigoDistancia,
        peso,
        pontos: pontosRodada
    };
}

function negrito(texto) {
    const b = document.createElement('strong');
    b.textContent = texto;
    return b;
}

/**
 * Pacote Dxxx do sensor HC-SR04 (RF1). Como na FPGA, a distância só pertence à
 * rodada quando chega depois do veredito; antes disso apenas atualiza o HUD.
 */
function registrarRecebimentoDistancia(codigoD) {
    const digitos = codigoD.substring(1);
    const cm = (digitos === '999' || isNaN(parseInt(digitos, 10))) ? null : parseInt(digitos, 10);

    setTexto('mock-serial-log', `UART RX: ${codigoD} (fase ${currentQuestionIndex + 1})`);
    atualizarSensorHUD(cm, codigoD);

    if (ultimoResultadoRodada === null || pontuacaoRodadaContabilizada) return;

    UltimoCodigoDistancia = codigoD;
    ultimaDistanciaCm = cm;
    recebendoDistanciaDaRodada = true;
    consolidarPontuacaoDaRodada();
}

function atualizarUISelecaoModo() {
    const cardFoto = document.getElementById('mode-card-foto');
    const cardVideo = document.getElementById('mode-card-video');
    const isFoto = (modoSelecionado === 'FOTO');

    if (cardFoto) cardFoto.classList.toggle('selected', isFoto);
    if (cardVideo) cardVideo.classList.toggle('selected', !isFoto);
    setTexto('mode-status-foto', isFoto ? 'SELECIONADO' : 'DISPONÍVEL');
    setTexto('mode-status-video', !isFoto ? 'SELECIONADO' : 'DISPONÍVEL');
    screens.question?.classList.toggle('layout-video-side', !isFoto);
}

function selecionarModo(novoModo, forcar = false) {
    if (modoTravado && !forcar) {
        return;
    }
    modoSelecionado = (novoModo === 'VIDEO') ? 'VIDEO' : 'FOTO';
    dbQuestions = (modoSelecionado === 'VIDEO') ? dbQuestionsVideo : dbQuestionsFoto;
    atualizarUISelecaoModo();
}

function alternarModo() {
    if (currentScreen !== 'mode' || modoTravado) {
        return;
    }
    const proximoModo = (modoSelecionado === 'FOTO') ? 'VIDEO' : 'FOTO';
    selecionarModo(proximoModo);
}

function zerarPartida() {
    currentQuestionIndex = 0;
    correctAnswersCount = 0;
    totalPlaysCount = 0;
    weightedScoreTotal = 0;
    historicoFases = [];
    aguardandoResposta = false;
    aguardandoAvanco = false;
    limparDistanciaRodada();
    if (medidorHud) medidorHud.definir(0, false);
    if (medidorFim) medidorFim.definir(0, false);
    atualizarSensorHUD(null, '---');
}

function irParaSelecaoModo(modoInicial = 'FOTO') {
    pararVideo();
    modoTravado = false;
    zerarPartida();
    selecionarModo(modoInicial, true);
    atualizarIndicadorFaseHUD();
    animarBarraDePontuacao(0, 1.0, 'Escolha o modo de jogo');
    transitionTo('mode');
}

function startGame() {
    modoTravado = true;
    dbQuestions = (modoSelecionado === 'VIDEO') ? dbQuestionsVideo : dbQuestionsFoto;
    zerarPartida();
    atualizarIndicadorFaseHUD();
    animarBarraDePontuacao(0, 1.0, 'Início da partida');
    transitionTo('question');
    loadQuestion(currentQuestionIndex);
}

function pararVideo() {
    if (videoLoopTimeout) clearTimeout(videoLoopTimeout);
    videoPlayer.pause();
}

function loadQuestion(index) {
    if (index >= dbQuestions.length) {
        finishGame();
        return;
    }

    atualizarIndicadorFaseHUD();
    limparDistanciaRodada();
    aguardandoResposta = false;
    const question = dbQuestions[index];
    const temMidia = Boolean(question.caminho_video && question.caminho_video.trim() !== '');
    const caminhoMidia = temMidia ? `../assets/media/${question.caminho_video}` : '';
    const vazio = document.getElementById('midia-vazia');

    pararVideo();

    if (modoSelecionado === 'FOTO') {
        screens.question?.classList.remove('layout-video-side');
        videoPlayer.hidden = true;
        videoPlayer.removeAttribute('src');
        if (temMidia) {
            imagePlayer.hidden = false;
            imagePlayer.src = caminhoMidia;
        } else {
            imagePlayer.hidden = true;
            imagePlayer.removeAttribute('src');
        }
        if (vazio) vazio.hidden = temMidia;
    } else {
        screens.question?.classList.add('layout-video-side');
        imagePlayer.hidden = true;
        imagePlayer.removeAttribute('src');
        if (vazio) vazio.hidden = true;
        videoPlayer.hidden = false;
        videoPlayer.src = caminhoMidia;
        videoPlayer.play().catch(e => console.warn("Autoplay aguardando interação:", e));
    }

    const titleEl = document.getElementById('question-title-text');
    if (titleEl) {
        const enunciado = (modoSelecionado === 'FOTO' && question.entonacao)
            ? question.entonacao
            : 'O que a pessoa quis dizer?';
        titleEl.style.fontSize = '';
        titleEl.textContent = enunciado;
        PixelUI.ajustarTexto(titleEl, { max: 18, min: 14 });
        PixelUI.digitarTexto(titleEl, enunciado);
    }

    for (let i = 1; i <= 4; i++) {
        const el = document.getElementById(`opt-text-${i}`);
        el.textContent = question[`alt_${i}`];
        PixelUI.ajustarTexto(el, { max: 17, min: 12 });
    }

    document.querySelectorAll('.option-card').forEach(card => card.classList.remove('selected'));
}

/**
 * Resposta pelo teclado/clique (modo simulação). Envia '1Dxxx' ou '0Dxxx' pelo
 * WebSocket, igual à FPGA, usando a distância configurada no painel de debug.
 */
function processAnswer(optionIndex) {
    if (isAnimating || modoHardware === 'REAL' || aguardandoResposta) return;
    const question = dbQuestions[currentQuestionIndex];
    if (!question) return;
    aguardandoResposta = true;

    document.querySelectorAll('.option-card').forEach(card =>
        card.classList.toggle('selected', parseInt(card.dataset.opt, 10) === optionIndex));

    const isCorrect = (optionIndex === question.gabarito);
    dispararPacoteMock(`${isCorrect ? '1' : '0'}${obterCodigoDistanciaMock()}`);
}

function showFeedback(isCorrect) {
    pararVideo();
    ultimoResultadoRodada = isCorrect;
    aguardandoResposta = true;
    aguardandoAvanco = false;

    const painel = document.getElementById('feedback-panel');
    const titulo = document.getElementById('feedback-title');
    const icone = document.getElementById('feedback-icone');
    painel.classList.remove('state-success', 'state-error');

    if (isCorrect) {
        correctAnswersCount++;
        painel.classList.add('state-success');
        titulo.textContent = "ACERTOU!";
        icone.replaceChildren(Sprites.criarImgSprite('check', 3));
        PixelUI.explosaoEstrelas(document.getElementById('feedback-estrelas'));
    } else {
        painel.classList.add('state-error');
        titulo.textContent = "Quase! Vamos tentar a próxima";
        icone.replaceChildren(Sprites.criarImgSprite('coracao', 3));
    }
    totalPlaysCount++;
    setTexto('feedback-rpg-gain', '... XP');
    setTexto('feedback-distance-info', 'Lendo o sensor...');

    transitionTo('feedback');
    consolidarPontuacaoDaRodada();
}

function avancarFase() {
    // Avança sempre, alinhado ao control_unit.v (ACERTO e ERRO vão para AVANCA)
    currentQuestionIndex++;
    aguardandoAvanco = false;

    if (currentQuestionIndex < dbQuestions.length) {
        transitionTo('question');
        loadQuestion(currentQuestionIndex);
    } else {
        finishGame();
    }
}

function aplicarDadosQrRelatorio(dados) {
    if (!dados) return;
    const img = document.getElementById('end-relatorio-qr-img');
    const link = document.getElementById('end-relatorio-link');
    const dash = document.getElementById('end-dashboard-link');
    if (img && dados.qr_url) { img.src = dados.qr_url; img.hidden = false; }
    if (link && dados.url_local) { link.href = dados.url_local; link.textContent = 'ABRIR RELATÓRIO'; }
    if (dash && dados.id) dash.href = `/web/dashboard.html?id=${encodeURIComponent(dados.id)}`;
}

function atualizarQrCodeRelatorio() {
    fetch('/api/relatorio-qr')
        .then(r => (r.ok ? r.json() : Promise.reject()))
        .then(dados => aplicarDadosQrRelatorio(dados))
        .catch(() => {
            // Sem servidor Python não há partida salva nem relatório: esconde o QR.
            const img = document.getElementById('end-relatorio-qr-img');
            const link = document.getElementById('end-relatorio-link');
            if (img) img.hidden = true;
            if (link) { link.removeAttribute('href'); link.textContent = 'SERVIDOR OFFLINE'; }
        });
}

function finishGame() {
    pararVideo();
    aguardandoAvanco = false;

    setTexto('final-score', String(weightedScoreTotal));
    setTexto('final-correct', String(correctAnswersCount));
    setTexto('final-total', String(totalPlaysCount));
    setTexto('end-modo', NOMES_MODO[modoSelecionado].toUpperCase());

    const dists = historicoFases.filter(h => h && h.distancia !== null).map(h => h.distancia);
    setTexto('final-dist', dists.length ? `${Math.round(dists.reduce((a, b) => a + b, 0) / dists.length)} cm` : '--');

    // Uma estrela por fase: cheia = acerto; a cor indica a confiança (proximidade)
    const estrelas = document.getElementById('end-estrelas');
    if (estrelas) {
        estrelas.replaceChildren();
        const total = dbQuestions.length || 7;
        for (let i = 0; i < total; i++) {
            const h = historicoFases[i];
            let troca = 'y:l';
            if (h && h.acertou) troca = h.peso >= 2 ? 'y:M' : h.peso >= 1.5 ? 'y:y' : 'y:r';
            const caixa = document.createElement('span');
            caixa.className = 'fase-estrela';
            caixa.append(Sprites.criarImgSprite('estrela', 4, troca), `F${i + 1}`);
            caixa.title = h ? `Fase ${i + 1}: ${h.acertou ? 'acerto' : 'erro'}, ${h.distancia === null ? 'sem leitura' : h.distancia + ' cm'}, +${h.pontos} XP` : `Fase ${i + 1}`;
            estrelas.appendChild(caixa);
        }
    }

    atualizarQrCodeRelatorio();
    animarBarraDePontuacao(0, 1.0, 'Partida concluída');
    transitionTo('end');
    if (medidorFim) {
        medidorFim.definir(0, false);
        setTimeout(() => medidorFim.definir(weightedScoreTotal, true), 350);
    }
}

function resetGame() {
    pararVideo();
    modoTravado = false;
    selecionarModo('FOTO', true);
    zerarPartida();
    atualizarIndicadorFaseHUD();
    animarBarraDePontuacao(0, 1.0, 'Sistema reiniciado');
    transitionTo('insert'); // Tela escura: aguarda o botao iniciar ('I')
}

/** 'I': botao iniciar (cartucho inserido) ou botao_sistema durante partida -> tela de titulo com a logo. */
function inserirCartucho() {
    pararVideo();
    modoTravado = false;
    selecionarModo('FOTO', true);
    zerarPartida();
    atualizarIndicadorFaseHUD();
    animarBarraDePontuacao(0, 1.0, 'Sistema reiniciado');
    transitionTo('start');
}

function limparDistanciaRodada() {
    ultimaDistanciaCm = null;
    recebendoDistanciaDaRodada = false;
    ultimoResultadoRodada = null;
    pontuacaoRodadaContabilizada = false;
    UltimoCodigoDistancia = '---';
}

/** Atualiza os indicadores de conexão (tela de modo e HUD da pergunta). */
function atualizarConexao() {
    let rotulo = 'OFFLINE · LOCAL';
    let classe = '';
    if (wsConectado && modoHardware === 'REAL') {
        rotulo = tipoControle === 'USB' ? 'FPGA · CONTROLE USB' : 'FPGA ONLINE';
        classe = 'online';
    }
    else if (wsConectado) { rotulo = 'SIMULAÇÃO'; classe = 'sim'; }
    document.querySelectorAll('.js-conexao').forEach(el => { el.textContent = rotulo; });
    document.querySelectorAll('.js-led').forEach(el => {
        el.classList.remove('online', 'sim');
        if (classe) el.classList.add(classe);
    });
}

function configurarModo(modo) {
    modoHardware = modo;
    const painel = document.getElementById('mock-panel');
    if (painel) painel.style.display = modo === 'REAL' ? 'none' : '';
    atualizarConexao();
}

/**
 * Trata todos os comandos vindos da FPGA (ou do Simulador Mock)
 */
function tratarComandoFPGA(comando) {
    if (comando.startsWith('MODE:')) { configurarModo(comando.substring(5)); return; }
    if (comando.startsWith('CONTROLE:')) { tipoControle = comando.substring(9); atualizarConexao(); return; }
    if (comando.startsWith('RELATORIO_QR:')) {
        try { aplicarDadosQrRelatorio(JSON.parse(comando.substring(13))); } catch (_) {}
        return;
    }
    console.log(`Comando processado: ${comando}`);
    if (!comando.startsWith('D')) setTexto('mock-serial-log', `UART RX: '${comando}'`);

    if (comando === 'M') {
        if (currentScreen === 'mode') {
            selecionarModo('FOTO');
        } else {
            irParaSelecaoModo('FOTO');
        }
    } else if (comando === 'V') {
        if (currentScreen === 'mode') {
            selecionarModo('VIDEO');
        } else if (!modoTravado) {
            irParaSelecaoModo('VIDEO');
        }
    } else if (comando === 'S') {
        startGame();
    } else if (comando === '1') {
        showFeedback(true);
    } else if (comando === '0') {
        showFeedback(false);
    } else if (comando === 'P') {
        avancarFase();
    } else if (comando === 'F') {
        finishGame();
    } else if (comando === 'R') {
        console.log("Reset acionado!");
        resetGame();
    } else if (comando === 'I') {
        console.log("Cartucho inserido (botao iniciar)!");
        inserirCartucho();
    } else if (comando.startsWith('D') && comando.length === 4) {
        registrarRecebimentoDistancia(comando);
    }
}

/**
 * Envia comando pelo WebSocket (se conectado ao servidor.py) ou executa localmente no navegador
 */
function dispararPacoteMock(pacote) {
    if (modoHardware === 'REAL') return;
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(pacote);
    } else {
        // Executa direto no front caso index.html tenha sido aberto sem servidor Python
        if ((pacote.startsWith('1D') || pacote.startsWith('0D')) && pacote.length >= 5) {
            tratarComandoFPGA(pacote[0]);
            tratarComandoFPGA(pacote.substring(1, 5));
        } else {
            tratarComandoFPGA(pacote);
        }
    }
}

function obterCodigoDistanciaMock() {
    const preview = document.getElementById('mock-code-preview');
    if (preview && preview.dataset.override === 'D999') return 'D999';
    const slider = document.getElementById('mock-dist-slider');
    const val = slider ? parseInt(slider.value, 10) : 15;
    return 'D' + String(val).padStart(3, '0');
}

/** Abre/recolhe o painel de simulação (recolhido vira uma aba na borda direita). */
function alternarPainelDebug() {
    const painel = document.getElementById('mock-panel');
    if (!painel) return;
    const recolhido = painel.classList.toggle('recolhido');
    setTexto('mock-toggle-btn', recolhido ? '+' : '−');
}

/** Pede o avanço como a FPGA faria: 'P' nas fases 1-6 e 'F' na última. */
function pedirAvanco() {
    if (aguardandoAvanco) return;
    aguardandoAvanco = true;
    const ultima = currentQuestionIndex >= (dbQuestions.length || 7) - 1;
    dispararPacoteMock(ultima ? 'F' : 'P');
}

// Controlador de Eventos de Teclado
document.addEventListener('keydown', (event) => {
    const key = event.key.toUpperCase();

    // Medidor de FPS (evidência do RF3) funciona também com a FPGA real
    if (key === 'F' && !event.repeat) {
        medidorFps?.alternar();
        return;
    }

    // Calibração do controle USB (mostra o índice de cada botão apertado)
    if (key === 'G' && !event.repeat) {
        window.ControleUSB?.alternarCalibracao();
        return;
    }

    if (event.repeat && key !== 'R') return;
    if (acaoTecla(key)) event.preventDefault();
});

/**
 * Ação de uma tecla no modo simulação. Usada pelo teclado e pelo controle USB
 * (que chega aqui como se fosse a tecla equivalente). Retorna true se tratou.
 */
function acaoTecla(key) {
    if (modoHardware === 'REAL') return false;

    if (key === 'D') {
        alternarPainelDebug();
        return true;
    }

    if (key === 'R') {
        if (!isAnimating) dispararPacoteMock('R');
        return true;
    }

    if (isAnimating) return false;

    switch (currentScreen) {
        case 'insert':
            // Simula o botao iniciar da placa (unico botao aceito nesta tela)
            if (['I', 'ENTER', ' '].includes(key)) {
                dispararPacoteMock('I');
                return true;
            }
            break;

        case 'start':
            if (['1', '2', '3', '4', 'M', 'S', 'ENTER', ' '].includes(key)) {
                dispararPacoteMock('M');
                return true;
            }
            break;

        case 'mode':
            if (['T', 'TAB', '0', 'ARROWLEFT', 'ARROWRIGHT', 'M', 'V'].includes(key)) {
                const proximoPacote = (modoSelecionado === 'FOTO') ? 'V' : 'M';
                dispararPacoteMock(proximoPacote);
                return true;
            } else if (['1', '2', '3', '4', 'S', 'ENTER', ' '].includes(key)) {
                dispararPacoteMock('S');
                return true;
            }
            break;

        case 'question':
            if (['1', '2', '3', '4'].includes(key)) {
                processAnswer(parseInt(key, 10));
                return true;
            } else if (key === 'M') {
                dispararPacoteMock('I');
                return true;
            }
            break;

        case 'feedback':
            if (key === 'M') {
                dispararPacoteMock('I');
                return true;
            } else if (['P', '1', '2', '3', '4', 'ENTER', ' '].includes(key)) {
                pedirAvanco();
                return true;
            }
            break;

        case 'end':
            if (['1', '2', '3', '4', 'M', 'S', 'ENTER', ' '].includes(key)) {
                dispararPacoteMock('M');
                return true;
            }
            break;
    }
    return false;
}

// Inicialização da página, cliques e painel de simulação
window.addEventListener('load', () => {
    PixelUI.escalarPalco(stage);
    PixelUI.aplicarTileFundo();
    Sprites.preencherSprites();
    PixelUI.montarCenarioTitulo(document.getElementById('ceu'), [
        document.querySelector('.montanhas--longe'),
        document.querySelector('.montanhas--meio'),
        document.querySelector('.montanhas--perto'),
    ]);
    PixelUI.animarLumi();

    medidorHud = new PixelUI.MedidorEnergia(document.getElementById('hud-energia'), { marcas: LIMIARES_NIVEL });
    medidorFim = new PixelUI.MedidorEnergia(document.getElementById('end-energia'), { marcas: LIMIARES_NIVEL, passoMs: 90 });
    medidorFps = new PixelUI.MedidorFPS(document.getElementById('fps-meter'));

    initDatabase().then(() => {
        atualizarIndicadorFaseHUD();
        executarDemo(new URLSearchParams(location.search).get('demo'));
    });
    atualizarUISelecaoModo();
    atualizarConexao();

    videoPlayer.addEventListener('ended', () => {
        if (modoSelecionado !== 'VIDEO') return;
        videoLoopTimeout = setTimeout(() => {
            if (currentScreen === 'question' && modoSelecionado === 'VIDEO') {
                videoPlayer.play().catch(e => console.warn(e));
            }
        }, 2000);
    });

    // Clique nos cartuchos (modo simulação)
    document.querySelectorAll('.cartucho').forEach(card => {
        card.addEventListener('click', () => {
            if (modoHardware !== 'REAL' && currentScreen === 'mode' && !isAnimating) {
                const alvo = card.getAttribute('data-mode');
                if (alvo === modoSelecionado) dispararPacoteMock('S');
                else dispararPacoteMock(alvo === 'VIDEO' ? 'V' : 'M');
            }
        });
    });

    // Clique nas alternativas (modo simulação)
    document.querySelectorAll('.option-card').forEach(card => {
        card.addEventListener('click', () => {
            if (modoHardware !== 'REAL' && currentScreen === 'question' && !isAnimating) {
                const opt = parseInt(card.getAttribute('data-opt'), 10);
                if (opt) processAnswer(opt);
            }
        });
    });

    // Clique em qualquer lugar do feedback / título / fim avança (modo simulação)
    feedbackOverlay.addEventListener('click', () => {
        if (modoHardware !== 'REAL' && currentScreen === 'feedback' && !isAnimating) pedirAvanco();
    });
    screens.insert.addEventListener('click', () => {
        if (modoHardware !== 'REAL' && currentScreen === 'insert' && !isAnimating) dispararPacoteMock('I');
    });
    screens.start.addEventListener('click', () => {
        if (modoHardware !== 'REAL' && currentScreen === 'start' && !isAnimating) dispararPacoteMock('M');
    });
    screens.end.addEventListener('click', (e) => {
        if (e.target.closest('#end-relatorio-card, a')) return;
        if (modoHardware !== 'REAL' && currentScreen === 'end' && !isAnimating) dispararPacoteMock('M');
    });

    // Painel de simulação (FPGA + HC-SR04)
    const slider = document.getElementById('mock-dist-slider');
    const distLabel = document.getElementById('mock-dist-label');
    const codePreview = document.getElementById('mock-code-preview');

    slider?.addEventListener('input', () => {
        if (codePreview) delete codePreview.dataset.override;
        if (distLabel) distLabel.textContent = `${slider.value} cm`;
        if (codePreview) codePreview.textContent = obterCodigoDistanciaMock();
    });

    document.querySelectorAll('.mock-chip').forEach(chip => {
        chip.addEventListener('click', () => {
            const d = chip.getAttribute('data-dist');
            if (d === '999') {
                if (distLabel) distLabel.textContent = 'Timeout';
                if (codePreview) {
                    codePreview.textContent = 'D999';
                    codePreview.dataset.override = 'D999';
                }
            } else if (slider) {
                if (codePreview) delete codePreview.dataset.override;
                slider.value = d;
                if (distLabel) distLabel.textContent = `${d} cm`;
                if (codePreview) codePreview.textContent = obterCodigoDistanciaMock();
            }
        });
    });

    document.getElementById('mock-toggle-btn')?.addEventListener('click', (e) => {
        e.stopPropagation();
        alternarPainelDebug();
    });
    document.getElementById('mock-panel')?.addEventListener('click', (e) => {
        if (e.currentTarget.classList.contains('recolhido')) alternarPainelDebug();
    });

    document.getElementById('btn-mock-cartucho')?.addEventListener('click', () => dispararPacoteMock('I'));
    document.getElementById('btn-mock-mode-screen')?.addEventListener('click', () => dispararPacoteMock('M'));
    document.getElementById('btn-mock-mode-toggle')?.addEventListener('click', () => {
        if (currentScreen !== 'mode') {
            dispararPacoteMock('M');
        } else {
            dispararPacoteMock(modoSelecionado === 'FOTO' ? 'V' : 'M');
        }
    });
    document.getElementById('btn-mock-start')?.addEventListener('click', () => dispararPacoteMock('S'));
    document.getElementById('btn-mock-dist')?.addEventListener('click', () => dispararPacoteMock(obterCodigoDistanciaMock()));
    document.getElementById('btn-mock-hit')?.addEventListener('click', () => dispararPacoteMock('1' + obterCodigoDistanciaMock()));
    document.getElementById('btn-mock-err')?.addEventListener('click', () => dispararPacoteMock('0' + obterCodigoDistanciaMock()));
    document.getElementById('btn-mock-next')?.addEventListener('click', () => dispararPacoteMock('P'));
    document.getElementById('btn-mock-reset')?.addEventListener('click', () => dispararPacoteMock('R'));

    conectarWebSocket();
});

/**
 * Modo demonstração para capturas de tela do relatório (não envia nada ao servidor):
 *   index.html?demo=titulo | modo | video | pergunta | acerto | erro | fim
 */
function executarDemo(demo) {
    if (!demo) return;
    const seq = {
        titulo: ['I'],
        modo: ['M'],
        video: ['M', 'V', 'S'],
        pergunta: ['M', 'S', '1', 'D022', 'P', '0', 'D075', 'P'],
        acerto: ['M', 'S', '1', 'D022', 'P', '0', 'D075', 'P', '1', 'D041'],
        erro: ['M', 'S', '1', 'D022', 'P', '0', 'D075'],
        fim: ['M', 'S', '1', 'D022', 'P', '0', 'D075', 'P', '1', 'D041', 'P', '1', 'D999',
              'P', '1', 'D018', 'P', '0', 'D066', 'P', '1', 'D025', 'F'],
    }[demo];
    if (!seq) return;
    seq.forEach(c => tratarComandoFPGA(c));
    isAnimating = false;
}

function conectarWebSocket() {
    try {
        ws = new WebSocket(`ws://${location.hostname || 'localhost'}:8765`);

        ws.onopen = () => {
            console.log('Conectado ao Python via WebSocket.');
            wsConectado = true;
            atualizarConexao();
        };

        ws.onmessage = (event) => {
            tratarComandoFPGA(event.data.trim());
        };

        ws.onclose = () => {
            wsConectado = false;
            atualizarConexao();
            setTimeout(conectarWebSocket, 2000);
        };

        ws.onerror = () => {
            wsConectado = false;
        };
    } catch (e) {
        console.warn("WebSocket offline, operando em modo local.", e);
    }
}
