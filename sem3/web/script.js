/**
 * LiteralMente 2.0 - Javascript Logic (Semana 2 - Sensor HC-SR04 + Pontuação Ponderada RF2 + UART)
 */
console.log("🚀 LiteralMente 2.0 (Semana 2) carregado!");

const screens = {
    start: document.getElementById('screen-start'),
    mode: document.getElementById('screen-mode'),
    question: document.getElementById('screen-question'),
    feedback: document.getElementById('screen-feedback'),
    end: document.getElementById('screen-end')
};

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
let currentScreen = 'start';
let videoLoopTimeout = null;

// Estado do Sensor HC-SR04 (RF1) e Pontuação Ponderada (RF2)
let ultimaDistanciaCm = null;
let UltimoCodigoDistancia = "---";
let historicoDistanciasFases = [];
let ws = null;
let modoHardware = "MOCK";
let recebendoDistanciaDaRodada = false;
let ultimoResultadoRodada = null; // true (acerto), false (erro), ou null
let pontuacaoRodadaContabilizada = false;

// Fallback CSV - Modo Vídeos (Caso fetch local falhe por causa de CORS)
const fallbackCSVVideo = `id_fase,entonacao,caminho_video,alt_1,alt_2,alt_3,alt_4,gabarito
1,Ênfase em 'I' (Eu),vid-1/vid-1.mp4,Fui eu quem disse,Outra pessoa disse isso,Ninguém disse nada,Eu esqueci o que disse,2
2,Ênfase em 'Never' (Nunca),vid-2/vid-2.mp4,Eu disse isso ontem,Eu disse baixinho,Eu absolutamente não disse isso,Eu talvez tenha dito,3
3,Ênfase em 'Said' (Disse),vid-3/vid-3.mp4,Eu escrevi ou dei a entender,Eu falei isso gritando,Eu disse para todo mundo,Ela escutou errado,1
4,Ênfase em 'She' (Ela),vid-4/vid-4.mp4,Ela roubou mesmo,Fui eu quem roubou,Ninguém roubou nada,Foi outra pessoa que roubou,4
5,Ênfase em 'Stole' (Roubou),vid-5/vid-5.mp4,Ela apenas pegou emprestado,Ela escondeu por brincadeira,Ela roubou e fugiu,Ela perdeu o dinheiro,1
6,Ênfase em 'My' (Meu),vid-6/vid-6.mp4,Ela roubou o meu dinheiro,O dinheiro era de outra pessoa,O dinheiro era de mentira,Eu dei o dinheiro para ela,2
7,Ênfase em 'Money' (Dinheiro),vid-7/vid-7.mp4,Ela pegou outra coisa que não era dinheiro,Ela roubou exatamente o dinheiro,Ela não pegou nada meu,Ela rasgou o dinheiro,1`;

// Fallback CSV - Modo Decifrador de Indiretas (Caso fetch local falhe por causa de CORS)
const fallbackCSVFoto = `id_fase,entonacao,caminho_video,alt_1,alt_2,alt_3,alt_4,gabarito
1,"O que a pessoa realmente espera ao dizer isso?",photo/photo-1/literalmente_frio_1.jpeg,"Apenas informar a temperatura exata da sala como curiosidade científica.","Avisar que vai começar a nevar lá fora.","Reclamar que não gosta de estudar com você.","Pedir indiretamente para fechar a janela ou pegar um agasalho.",4
2,"No contexto escolar ou de trabalho, o que significa 'seria interessante revisar'?",photo/photo-2/literalmente_revisar_2.jpeg,"É apenas uma ideia solta e opcional; o texto já está perfeito.","O professor achou o parágrafo tão curioso que quer ler de novo.","É um pedido direto de correção; há um erro ali que precisa ser refeito.","O trabalho foi cancelado e não precisa mais ser entregue.",3
3,"Qual é a função social dessa pergunta nesse exato momento?",photo/photo-3/literalmente_reuniao_3.jpeg,"É um convite para abrir um novo debate longo de meia hora sobre cada detalhe.","É uma fórmula para encerrar a conversa rápido, esperando apenas um 'sim' para todos saírem.","O líder esqueceu o que acabou de falar e precisa que alguém repita tudo.","Ele está fazendo uma prova oral valendo nota com o grupo.",2
4,"Por que as pessoas usam a frase 'não precisa, imagina' em datas especiais?",photo/photo-4/literalmente_aniv_4.jpeg,"Porque é proibido por lei receber presentes ou parabéns no aniversário.","Porque a pessoa odeia ganhar coisas boas dos amigos.","É uma ordem severa para você ir embora imediatamente.","É uma regra social de modéstia para não parecer interesseiro, mas um gesto ou lembrança ainda deixará a pessoa feliz.",4
5,"O que a expressão figurada 'quebrar o galho' significa nessa conversa?",photo/photo-5/literalmente_calc_5.jpeg,"Ir até o jardim da escola e arrancar um pedaço de árvore.","Fazer um favor e ajudar a resolver um problema improvisado (emprestar a calculadora).","Estragar o material escolar do colega de propósito.","Desistir de assistir à aula de matemática.",2
6,"Olhando para o corpo da pessoa e a situação, o que essa frase indica?",,"Que ela está super animada e concorda 100% com a sua escolha.","Que ela não tem opinião nenhuma e adorou ser ignorada.","Que ela tem uma preferência e ficou chateada; vale parar e perguntar a opinião dela de forma direta.","Que ela acabou de perder a memória sobre o que estavam conversando.",3
7,"Segundo a boa comunicação direta, qual é a melhor pergunta-'atalho' para evitar mal-entendidos nessa hora?",photo/photo-7/literalmente_prob_7.jpeg,"'Sinto muito por isso. Você quer que eu te ajude a pensar numa solução prática ou quer só desabafar?'","Ficar em silêncio absoluto e sair andando sem falar nada para não incomodar.","Fingir que entendeu tudo fazendo caras e bocas até ficar exausto.","Dizer que ele está errado em se sentir cansado porque o dia tem 24 horas para todo mundo.",1`;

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

function transitionTo(screenName) {
    isAnimating = true;
    currentScreen = screenName;

    Object.values(screens).forEach(screen => screen.classList.remove('active'));

    const newScreen = screens[screenName];
    if (newScreen) {
        newScreen.classList.add('active');
    }

    setTimeout(() => {
        isAnimating = false;
    }, 600);
}

const PONTUACAO_MAXIMA_PARTIDA = 140; // 7 fases * 20 XP max (peso 2.0x)

function obterNivelBarraPontuacao(xpTotal) {
    if (xpTotal >= 120) return { nivel: 4, rotulo: 'NV. 4 MAX', titulo: 'Mestre da Prosódia' };
    if (xpTotal >= 80)  return { nivel: 3, rotulo: 'NV. 3', titulo: 'Comunicador Confiante' };
    if (xpTotal >= 40)  return { nivel: 2, rotulo: 'NV. 2', titulo: 'Observador Atento' };
    return { nivel: 1, rotulo: 'NV. 1', titulo: 'Explorador Iniciante' };
}

/**
 * Atualiza e anima a Barra de Pontuação estilo RPG (RF3 / Figura 2 / Figura 4 do PDF)
 * Equivalente a PC_animar_barra_de_pontuacao(pts_rodada, peso_confianca)
 */
function animarBarraDePontuacao(ptsRodada = 0, pesoConfianca = 1.0, nivelTexto = 'Aguardando leitura do sensor...') {
    const pct = Math.min(100, Math.round((weightedScoreTotal / PONTUACAO_MAXIMA_PARTIDA) * 100));
    const infoNivel = obterNivelBarraPontuacao(weightedScoreTotal);

    // 1. Barra Vertical na Tela de Pergunta (Figura 4 do PDF)
    const vFill = document.getElementById('rpg-vertical-fill');
    const vScore = document.getElementById('rpg-vertical-score');
    const vLvl = document.getElementById('rpg-level-badge');
    const vMult = document.getElementById('rpg-vertical-mult');
    const vBar = document.getElementById('rpg-vertical-progressbar');

    if (vFill) {
        vFill.style.height = `${pct}%`;
        if (ptsRodada > 0) {
            vFill.classList.add('pulse-bonus');
            setTimeout(() => vFill.classList.remove('pulse-bonus'), 900);
        }
    }
    if (vScore) vScore.textContent = `${weightedScoreTotal}`;
    if (vLvl) vLvl.textContent = infoNivel.rotulo;
    if (vMult) vMult.textContent = `${pesoConfianca.toFixed(1)}x`;
    if (vBar) vBar.setAttribute('aria-valuenow', String(weightedScoreTotal));

    // 2. Barra Horizontal Animada na Tela de Feedback (RF3 / Figura 2 do PDF)
    const fFill = document.getElementById('feedback-rpg-fill');
    const fLvl = document.getElementById('feedback-rpg-level');
    const fGain = document.getElementById('feedback-rpg-gain');
    const fConf = document.getElementById('feedback-rpg-confidence-label');
    const fTotal = document.getElementById('feedback-rpg-total-label');

    if (fFill) fFill.style.width = `${pct}%`;
    if (fLvl) fLvl.textContent = infoNivel.rotulo;
    if (fGain) {
        fGain.textContent = ptsRodada > 0 ? `+${ptsRodada} XP (${pesoConfianca.toFixed(1)}x)` : `+0 XP`;
        fGain.classList.toggle('gain-zero', ptsRodada === 0);
    }
    if (fConf) fConf.textContent = nivelTexto;
    if (fTotal) fTotal.textContent = `${weightedScoreTotal} / ${PONTUACAO_MAXIMA_PARTIDA} XP (${pct}%)`;

    // 3. Barra de Resumo Final na Tela de Fim de Jogo (PC_exibir_resumo_e_barra_final)
    const eFill = document.getElementById('end-rpg-fill');
    const eLvl = document.getElementById('end-rpg-level');
    const eRank = document.getElementById('end-rpg-rank');
    const eTotal = document.getElementById('end-rpg-total-label');

    if (eFill) eFill.style.width = `${pct}%`;
    if (eLvl) eLvl.textContent = infoNivel.rotulo;
    if (eRank) eRank.textContent = infoNivel.titulo;
    if (eTotal) eTotal.textContent = `${weightedScoreTotal} / ${PONTUACAO_MAXIMA_PARTIDA} XP (${pct}%)`;
}

function atualizarIndicadorFaseHUD() {
    const el = document.getElementById('hud-phase-indicator');
    if (el) {
        const total = dbQuestions.length || 7;
        const atual = Math.min(currentQuestionIndex + 1, total);
        el.textContent = `Fase ${atual}/${total}`;
    }
    const scoreEl = document.getElementById('hud-score-value');
    if (scoreEl) {
        scoreEl.textContent = `${weightedScoreTotal} pts`;
    }
}

/**
 * Classifica a distância em níveis de confiança conforme Figura 10 da Semana 2 (RF2):
 * - distancia < 30 cm  -> peso 2.0 (Alta confiança)
 * - distancia < 60 cm  -> peso 1.5 (Média confiança)
 * - distancia >= 60 cm -> peso 1.0 (Baixa confiança)
 */
function calcularPesoConfianca(distanciaCm) {
    if (distanciaCm === null || isNaN(distanciaCm) || distanciaCm >= 999) {
        return { peso: 1.0, nivelTexto: 'Baixa confiança (1.0x · Timeout)', classe: 'conf-low', pct: 20 };
    }
    if (distanciaCm < 30) {
        const pct = Math.max(75, Math.min(100, 100 - Math.max(0, distanciaCm - 5)));
        return { peso: 2.0, nivelTexto: 'Alta confiança (2.0x)', classe: 'conf-high', pct };
    } else if (distanciaCm < 60) {
        return { peso: 1.5, nivelTexto: 'Média confiança (1.5x)', classe: 'conf-med', pct: 60 };
    } else {
        return { peso: 1.0, nivelTexto: 'Baixa confiança (1.0x)', classe: 'conf-low', pct: 30 };
    }
}

function consolidarPontuacaoDaRodada() {
    if (pontuacaoRodadaContabilizada || ultimoResultadoRodada === null || !recebendoDistanciaDaRodada) {
        return;
    }
    pontuacaoRodadaContabilizada = true;

    const { peso, nivelTexto } = calcularPesoConfianca(ultimaDistanciaCm);
    const pontosRodada = ultimoResultadoRodada ? Math.round(10 * peso) : 0;
    weightedScoreTotal += pontosRodada;

    const scoreEl = document.getElementById('hud-score-value');
    if (scoreEl) {
        scoreEl.textContent = `${weightedScoreTotal} pts`;
    }

    const distStr = ultimaDistanciaCm === null ? `Timeout (${UltimoCodigoDistancia})` : `${ultimaDistanciaCm} cm (${UltimoCodigoDistancia})`;
    const feedbackInfo = document.getElementById('feedback-distance-info');
    if (feedbackInfo) {
        feedbackInfo.textContent = `📏 ${distStr} — ${nivelTexto} → +${pontosRodada} pts (Total: ${weightedScoreTotal} pts)`;
    }

    animarBarraDePontuacao(
        pontosRodada,
        peso,
        ultimoResultadoRodada
            ? `${distStr} · ${nivelTexto} → Bônus aplicado!`
            : `${distStr} · Resposta incorreta (+0 XP)`
    );

    historicoDistanciasFases[currentQuestionIndex] =
        `Fase ${currentQuestionIndex + 1}: ${distStr} · ${peso.toFixed(1)}x · +${pontosRodada} pts`;
}

/**
 * Atualiza o HUD de distância do sensor HC-SR04 (RF1) e confiança (RF2) na fase atual e no feedback
 */
function registrarRecebimentoDistancia(codigoD) {
    // codigoD vem no formato "D015", "D030", "D999", etc.
    UltimoCodigoDistancia = codigoD;
    recebendoDistanciaDaRodada = true;
    const digitos = codigoD.substring(1);

    const hudVal = document.getElementById('hud-distance-value');
    const hudBadge = document.getElementById('hud-confidence-badge');
    const hudBar = document.getElementById('hud-confidence-bar');
    const phaseText = document.getElementById('phase-distance-text');
    const feedbackInfo = document.getElementById('feedback-distance-info');
    const logEl = document.getElementById('mock-serial-log');

    if (logEl) {
        logEl.textContent = `UART RX: pacote ${codigoD} recebido na Fase ${currentQuestionIndex + 1}`;
    }

    hudBadge.classList.remove('conf-high', 'conf-med', 'conf-low');

    if (digitos === '999' || isNaN(parseInt(digitos, 10))) {
        ultimaDistanciaCm = null;
        const infoConf = calcularPesoConfianca(null);
        hudVal.textContent = `TIMEOUT (${codigoD})`;
        hudBadge.textContent = infoConf.nivelTexto;
        hudBadge.classList.add(infoConf.classe);
        hudBar.style.width = `${infoConf.pct}%`;
        if (phaseText) phaseText.textContent = `Timeout (${codigoD})`;
        if (feedbackInfo && ultimoResultadoRodada === null) {
            feedbackInfo.textContent = `📏 Sensor HC-SR04 na Fase ${currentQuestionIndex + 1}: Timeout (${codigoD}) — ${infoConf.nivelTexto}`;
        }
        if (ultimoResultadoRodada === null) {
            historicoDistanciasFases[currentQuestionIndex] = `Fase ${currentQuestionIndex + 1}: Timeout (${codigoD})`;
        }
        consolidarPontuacaoDaRodada();
        return;
    }

    const cm = parseInt(digitos, 10);
    ultimaDistanciaCm = cm;

    hudVal.textContent = `${cm} cm (${codigoD})`;

    // Classificação de confiança e multiplicador (RF1 / RF2 - Semana 2)
    const { peso, nivelTexto, classe, pct } = calcularPesoConfianca(cm);

    hudBadge.textContent = nivelTexto;
    hudBadge.classList.add(classe);
    hudBar.style.width = `${pct}%`;

    const vMult = document.getElementById('rpg-vertical-mult');
    if (vMult) vMult.textContent = `${peso.toFixed(1)}x`;

    if (phaseText) {
        phaseText.textContent = `${cm} cm (${codigoD})`;
    }
    if (feedbackInfo && ultimoResultadoRodada === null) {
        feedbackInfo.textContent = `📏 Distância recebida na Fase ${currentQuestionIndex + 1}: ${cm} cm (${codigoD}) — ${nivelTexto}`;
    }
    if (ultimoResultadoRodada === null) {
        historicoDistanciasFases[currentQuestionIndex] = `Fase ${currentQuestionIndex + 1}: ${cm} cm (${codigoD})`;
    }

    consolidarPontuacaoDaRodada();
}

function atualizarUISelecaoModo() {
    const cardFoto = document.getElementById('mode-card-foto');
    const cardVideo = document.getElementById('mode-card-video');
    const statusFoto = document.getElementById('mode-status-foto');
    const statusVideo = document.getElementById('mode-status-video');

    const isFoto = (modoSelecionado === 'FOTO');

    if (cardFoto) cardFoto.classList.toggle('selected', isFoto);
    if (cardVideo) cardVideo.classList.toggle('selected', !isFoto);
    if (statusFoto) statusFoto.textContent = isFoto ? 'SELECIONADO' : 'DISPONÍVEL';
    if (statusVideo) statusVideo.textContent = !isFoto ? 'SELECIONADO' : 'DISPONÍVEL';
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

function irParaSelecaoModo(modoInicial = 'FOTO') {
    if (videoLoopTimeout) clearTimeout(videoLoopTimeout);
    videoPlayer.pause();

    modoTravado = false;
    currentQuestionIndex = 0;
    correctAnswersCount = 0;
    totalPlaysCount = 0;
    weightedScoreTotal = 0;
    historicoDistanciasFases = [];

    selecionarModo(modoInicial, true);
    limparDistanciaRodada();
    atualizarIndicadorFaseHUD();
    animarBarraDePontuacao(0, 1.0, 'Escolha o modo de jogo');

    transitionTo('mode');
}

function startGame() {
    modoTravado = true;
    dbQuestions = (modoSelecionado === 'VIDEO') ? dbQuestionsVideo : dbQuestionsFoto;
    currentQuestionIndex = 0;
    correctAnswersCount = 0;
    totalPlaysCount = 0;
    weightedScoreTotal = 0;
    historicoDistanciasFases = [];
    limparDistanciaRodada();
    atualizarIndicadorFaseHUD();
    animarBarraDePontuacao(0, 1.0, 'Início da partida');

    transitionTo('question');

    setTimeout(() => {
        loadQuestion(currentQuestionIndex);
    }, 650);
}

function loadQuestion(index) {
    if (index >= dbQuestions.length) {
        finishGame();
        return;
    }

    atualizarIndicadorFaseHUD();
    limparDistanciaRodada();
    const question = dbQuestions[index];
    const temMidia = Boolean(question.caminho_video && question.caminho_video.trim() !== '');
    const caminhoMidia = temMidia ? `../assets/media/${question.caminho_video}` : '';

    if (videoLoopTimeout) clearTimeout(videoLoopTimeout);
    videoPlayer.pause();

    const titleEl = document.getElementById('question-title-text');
    if (titleEl) {
        titleEl.textContent = (modoSelecionado === 'FOTO' && question.entonacao)
            ? question.entonacao
            : 'O que a pessoa quis dizer?';
    }

    if (modoSelecionado === 'FOTO') {
        screens.question?.classList.remove('layout-video-side');
        videoPlayer.style.display = 'none';
        if (imagePlayer) {
            if (temMidia) {
                imagePlayer.style.display = 'block';
                imagePlayer.src = caminhoMidia;
            } else {
                // Deixa o quadro de mídia em branco enquanto não há foto cadastrada
                imagePlayer.style.display = 'none';
                imagePlayer.removeAttribute('src');
            }
        }
    } else {
        screens.question?.classList.add('layout-video-side');
        if (imagePlayer) {
            imagePlayer.style.display = 'none';
            imagePlayer.removeAttribute('src');
        }
        videoPlayer.style.display = 'block';
        videoPlayer.src = caminhoMidia;
        videoPlayer.play().catch(e => console.warn("Autoplay aguardando interação:", e));
    }

    document.getElementById('opt-text-1').textContent = question.alt_1;
    document.getElementById('opt-text-2').textContent = question.alt_2;
    document.getElementById('opt-text-3').textContent = question.alt_3;
    document.getElementById('opt-text-4').textContent = question.alt_4;

    const cards = document.querySelectorAll('.option-card');
    cards.forEach(card => card.classList.remove('selected'));
}

/**
 * Processa resposta quando jogado via teclado/clique local (sem botões físicos na FPGA)
 * e simula também o pacote de distância Dxxx configurado no slider Mock!
 */
function processAnswer(optionIndex) {
    if (isAnimating || modoHardware === 'REAL') return;

    if (videoLoopTimeout) clearTimeout(videoLoopTimeout);
    videoPlayer.pause();

    const question = dbQuestions[currentQuestionIndex];
    const isCorrect = (optionIndex === question.gabarito);

    // Se o usuário respondeu pelo teclado/clique local, registra também a distância atual do slider Mock
    const slider = document.getElementById('mock-dist-slider');
    if (slider) {
        const code = document.getElementById('mock-code-preview');
        const codigo = code?.dataset.override === 'D999'
            ? 'D999' : `D${String(slider.value).padStart(3, '0')}`;
        registrarRecebimentoDistancia(codigo);
    }

    showFeedback(isCorrect);
}

function showFeedback(isCorrect) {
    if (videoLoopTimeout) clearTimeout(videoLoopTimeout);
    videoPlayer.pause();

    ultimoResultadoRodada = isCorrect;

    const feedbackPanel = document.getElementById('feedback-panel');
    const feedbackTitle = document.getElementById('feedback-title');

    feedbackPanel.classList.remove('state-success', 'state-error');

    if (isCorrect) {
        correctAnswersCount++;
        feedbackPanel.classList.add('state-success');
        feedbackTitle.textContent = "Acertou!";
    } else {
        feedbackPanel.classList.add('state-error');
        feedbackTitle.textContent = "Errou!";
    }
    totalPlaysCount++;
    const info = document.getElementById('feedback-distance-info');
    if (info && !recebendoDistanciaDaRodada) {
        info.textContent = '📏 Aguardando distância da resposta...';
    } else {
        consolidarPontuacaoDaRodada();
    }

    transitionTo('feedback');
}

function avancarFase() {
    // Avança sempre, alinhado ao control_unit.v (ACERTO e ERRO vão para AVANCA)
    currentQuestionIndex++;

    if (currentQuestionIndex < dbQuestions.length) {
        transitionTo('question');
        setTimeout(() => {
            loadQuestion(currentQuestionIndex);
        }, 650);
    } else {
        finishGame();
    }
}

function finishGame() {
    if (videoLoopTimeout) clearTimeout(videoLoopTimeout);
    videoPlayer.pause();

    const finalScoreEl = document.getElementById('final-score');
    if (finalScoreEl) finalScoreEl.textContent = `${weightedScoreTotal} pts`;
    document.getElementById('final-correct').textContent = correctAnswersCount;
    document.getElementById('final-total').textContent = totalPlaysCount;
    animarBarraDePontuacao(0, 1.0, 'Partida concluída');

    // Renderiza histórico de distâncias recebidas em cada fase
    const histList = document.getElementById('distance-history-list');
    if (histList) {
        const itensValidos = historicoDistanciasFases.filter(Boolean);
        if (itensValidos.length === 0) {
            histList.textContent = 'Nenhuma leitura de distância registrada nesta partida.';
        } else {
            histList.innerHTML = '';
            itensValidos.forEach(item => {
                const span = document.createElement('span');
                span.className = 'history-tag';
                span.textContent = item;
                histList.appendChild(span);
            });
        }
    }

    transitionTo('end');
}

function resetGame() {
    if (videoLoopTimeout) clearTimeout(videoLoopTimeout);
    videoPlayer.pause();
    modoTravado = false;
    selecionarModo('FOTO', true);
    currentQuestionIndex = 0;
    correctAnswersCount = 0;
    totalPlaysCount = 0;
    weightedScoreTotal = 0;
    historicoDistanciasFases = [];
    limparDistanciaRodada();
    atualizarIndicadorFaseHUD();
    animarBarraDePontuacao(0, 1.0, 'Sistema reiniciado');
    transitionTo('start');
}

/**
 * Trata todos os comandos vindos da FPGA (ou do Simulador Mock)
 */
function limparDistanciaRodada() {
    ultimaDistanciaCm = null;
    recebendoDistanciaDaRodada = false;
    ultimoResultadoRodada = null;
    pontuacaoRodadaContabilizada = false;
    UltimoCodigoDistancia = '---';
    const val = document.getElementById('hud-distance-value');
    const badge = document.getElementById('hud-confidence-badge');
    const bar = document.getElementById('hud-confidence-bar');
    const fase = document.getElementById('phase-distance-text');
    const feedback = document.getElementById('feedback-distance-info');
    if (val) val.textContent = '-- cm';
    if (badge) { badge.textContent = 'Aguardando resposta'; badge.classList.remove('conf-high','conf-med','conf-low'); }
    if (bar) bar.style.width = '0%';
    if (fase) fase.textContent = '-- cm';
    if (feedback) feedback.textContent = '📏 Aguardando distância da resposta...';
}

function configurarModo(modo) {
    modoHardware = modo;
    const painel = document.getElementById('mock-panel');
    const identificador = document.getElementById('mode-status');
    if (identificador) identificador.textContent = modo === 'REAL'
        ? 'FPGA conectada · Botões físicos ativos'
        : 'Simulação · Use teclado, mouse ou painel de teste';
    if (painel) painel.style.display = modo === 'REAL' ? 'none' : '';
}

function tratarComandoFPGA(comando) {
    if (comando.startsWith('MODE:')) { configurarModo(comando.substring(5)); return; }
    console.log(`📡 Comando processado: ${comando}`);
    const logEl = document.getElementById('mock-serial-log');
    if (logEl) {
        logEl.textContent = `UART RX: '${comando}' recebido`;
    }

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
        console.log("🔄 Reset acionado!");
        resetGame();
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

// Controlador de Eventos de Teclado
document.addEventListener('keydown', (event) => {
    const key = event.key.toUpperCase();

    if (modoHardware === 'REAL') return;

    if (key === 'R' && !isAnimating) {
        dispararPacoteMock('R');
        return;
    }

    if (isAnimating) return;

    switch (currentScreen) {
        case 'start':
            if (['1', '2', '3', '4', 'M', 'S', 'ENTER', ' '].includes(key)) {
                event.preventDefault();
                dispararPacoteMock('M');
            }
            break;

        case 'mode':
            if (['T', 'TAB', '0', 'ARROWLEFT', 'ARROWRIGHT', 'M', 'V'].includes(key)) {
                event.preventDefault();
                const proximoPacote = (modoSelecionado === 'FOTO') ? 'V' : 'M';
                dispararPacoteMock(proximoPacote);
            } else if (['1', '2', '3', '4', 'S', 'ENTER', ' '].includes(key)) {
                event.preventDefault();
                dispararPacoteMock('S');
            }
            break;

        case 'question':
            if (['1', '2', '3', '4'].includes(key)) {
                const choice = parseInt(key, 10);
                processAnswer(choice);
            }
            break;

        case 'feedback':
            if (['P', '1', '2', '3', '4', 'ENTER', ' '].includes(key)) {
                event.preventDefault();
                avancarFase();
            }
            break;

        case 'end':
            if (['1', '2', '3', '4', 'M', 'S', 'ENTER', ' '].includes(key)) {
                event.preventDefault();
                dispararPacoteMock('M');
            }
            break;
    }
});

// Inicialização da página, cliques nas opções e painel Mock
window.onload = () => {
    initDatabase();
    atualizarUISelecaoModo();

    videoPlayer.addEventListener('ended', () => {
        if (modoSelecionado !== 'VIDEO') return;
        videoLoopTimeout = setTimeout(() => {
            if (currentScreen === 'question' && modoSelecionado === 'VIDEO') {
                videoPlayer.play().catch(e => console.warn(e));
            }
        }, 2000);
    });

    // Permite clicar nos cards de seleção de modo quando em modo simulação/local
    document.querySelectorAll('.mode-card').forEach(card => {
        card.addEventListener('click', () => {
            if (modoHardware !== 'REAL' && currentScreen === 'mode' && !isAnimating) {
                const targetMode = card.getAttribute('data-mode');
                dispararPacoteMock(targetMode === 'VIDEO' ? 'V' : 'M');
            }
        });
    });

    // Permite clicar nas alternativas com o mouse (útil hoje sem os botões arcade!)
    document.querySelectorAll('.option-card').forEach(card => {
        card.addEventListener('click', () => {
            if (modoHardware !== 'REAL' && currentScreen === 'question' && !isAnimating) {
                const opt = parseInt(card.getAttribute('data-opt'), 10);
                if (opt) processAnswer(opt);
            }
        });
    });

    // Configuração do Painel Mock (Simulador FPGA + HC-SR04)
    const slider = document.getElementById('mock-dist-slider');
    const distLabel = document.getElementById('mock-dist-label');
    const codePreview = document.getElementById('mock-code-preview');

    function obterCodigoDAtual() {
        if (codePreview && codePreview.dataset.override === 'D999') {
            return 'D999';
        }
        const val = slider ? parseInt(slider.value, 10) : 15;
        return 'D' + String(val).padStart(3, '0');
    }

    if (slider) {
        slider.addEventListener('input', () => {
            if (codePreview) delete codePreview.dataset.override;
            const codigo = obterCodigoDAtual();
            if (distLabel) distLabel.textContent = `${slider.value} cm`;
            if (codePreview) codePreview.textContent = codigo;
        });
    }

    document.querySelectorAll('.mock-chip').forEach(chip => {
        chip.addEventListener('click', () => {
            const d = chip.getAttribute('data-dist');
            if (d === '999') {
                if (distLabel) distLabel.textContent = 'Timeout';
                if (codePreview) {
                    codePreview.textContent = 'D999';
                    codePreview.dataset.override = 'D999';
                }
                dispararPacoteMock('D999');
            } else if (slider) {
                if (codePreview) delete codePreview.dataset.override;
                slider.value = d;
                const codigo = 'D' + String(d).padStart(3, '0');
                if (distLabel) distLabel.textContent = `${d} cm`;
                if (codePreview) codePreview.textContent = codigo;
                dispararPacoteMock(codigo);
            }
        });
    });

    const toggleBtn = document.getElementById('mock-toggle-btn');
    if (toggleBtn) {
        toggleBtn.addEventListener('click', () => {
            const body = document.getElementById('mock-panel-body');
            if (body) body.classList.toggle('collapsed');
        });
    }

    document.getElementById('btn-mock-mode-screen')?.addEventListener('click', () => dispararPacoteMock('M'));
    document.getElementById('btn-mock-mode-toggle')?.addEventListener('click', () => {
        if (currentScreen !== 'mode') {
            dispararPacoteMock('M');
        } else {
            dispararPacoteMock(modoSelecionado === 'FOTO' ? 'V' : 'M');
        }
    });
    document.getElementById('btn-mock-start')?.addEventListener('click', () => dispararPacoteMock('S'));
    document.getElementById('btn-mock-dist')?.addEventListener('click', () => dispararPacoteMock(obterCodigoDAtual()));
    document.getElementById('btn-mock-hit')?.addEventListener('click', () => dispararPacoteMock('1' + obterCodigoDAtual()));
    document.getElementById('btn-mock-err')?.addEventListener('click', () => dispararPacoteMock('0' + obterCodigoDAtual()));
    document.getElementById('btn-mock-next')?.addEventListener('click', () => dispararPacoteMock('P'));
    document.getElementById('btn-mock-reset')?.addEventListener('click', () => dispararPacoteMock('R'));

    // Remove marca d'água do Unicorn Studio se surgir
    const observer = new MutationObserver(() => {
        const marcaDagua = document.querySelector('a[href*="unicorn.studio"]');
        if (marcaDagua) {
            marcaDagua.remove();
            observer.disconnect();
        }
    });
    observer.observe(document.body, { childList: true, subtree: true });

    conectarWebSocket();
};

function conectarWebSocket() {
    const dot = document.getElementById('ws-status-dot');
    try {
        ws = new WebSocket('ws://localhost:8765');

        ws.onopen = () => {
            console.log('✅ Conectado ao Python via WebSocket!');
            if (dot) dot.classList.add('online');
        };

        ws.onmessage = (event) => {
            const comando = event.data.trim();
            tratarComandoFPGA(comando);
        };

        ws.onclose = () => {
            if (dot) dot.classList.remove('online');
            // Falha de conexão não deve reabilitar botões MOCK se FPGA estiver ativa.
            setTimeout(conectarWebSocket, 2000);
        };

        ws.onerror = () => {
            if (dot) dot.classList.remove('online');
        };
    } catch (e) {
        console.warn("WebSocket offline, operando em modo local.", e);
    }
}
