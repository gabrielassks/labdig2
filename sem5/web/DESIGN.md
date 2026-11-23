# Sistema visual — LiteralMente 2.0

Guia curto da interface do jogo (`index.html`) e do dashboard (`dashboard.html`). A base fica em `css/pixel-base.css` e é a mesma para as duas páginas.

## Conceito

"Console de cartucho aconchegante": estética 16-bit (referências: EarthBound e Celeste), ligada ao protótipo físico da equipe (console, cartucho e controle). Os modos de jogo são **cartuchos**, a pontuação é um **medidor de pontuação** (barra de XP) de RPG e as perguntas aparecem em **caixas de diálogo** narradas pelo mascote **Lumi**.

Evitamos de propósito: degradês suaves e degradê em texto, blur/vidro, sombras difusas, cantos arredondados, emojis e fontes geométricas modernas.

## Paleta (16 cores, fixa)

| Token | Hex | Uso |
|---|---|---|
| `--ink` | `#2B2140` | contornos e texto |
| `--ink-2` | `#4A3F6B` | contorno interno, texto secundário |
| `--paper` / `--paper-2` | `#FFF6E5` / `#F3E0C2` | caixas de diálogo e a sombra delas |
| `--lilac` / `--lilac-2` | `#C9B8E8` / `#A595D1` | fundo e padrão do fundo |
| `--sky` | `#A8D8EA` | céu, modo Detetive Vocal |
| `--mint` / `--mint-2` | `#B5E2C4` / `#6FB98F` | acerto, alta confiança, pontuação |
| `--butter` | `#FFE08A` | XP, seleção, média confiança |
| `--peach` | `#FFC9A3` | horizonte, sombra do título |
| `--rose` | `#F6B5C6` | erro (suave), baixa confiança |
| `--btn-red/green/yellow/blue` | `#F08A8A` `#8FD19E` `#F7D774` `#8FB8F0` | teclas 1–4, na ordem dos botões físicos |

Não há preto puro nem cores neon. O erro usa rosa suave e o texto "Quase! Vamos tentar a próxima", pensando no público com TEA.

## Tipografia (arquivos locais em `fonts/`, licença SIL OFL)

- **Pixelify Sans**: perguntas, alternativas e diálogos. Mínimo de 16 px lógicos; alternativas longas encolhem até 12 px (`ajustarTexto`).
- **Silkscreen**: rótulos curtos em caixa alta (`FASE 3/7`, `NV. 2`, `XP`) e números em destaque. No Pixelify o "5" parece um "S", por isso números importantes usam Silkscreen.

Nada depende de internet: sem Google Fonts e sem scripts remotos.

## Regras de pixel

- **Palco 16:9 de 960×540** (`#stage`), escalado para caber na tela com tarja (letterbox). Todo o layout do jogo é pensado nessa resolução lógica.
- Unidade `--px: 3px`: bordas, sombras e espaçamentos são múltiplos dela.
- Molduras sem `border-radius`: o contorno usa `box-shadow` deslocado nos 4 lados, o que deixa os cantos chanfrados. `.px-box` é a moldura simples; `.px-win` é a janela de RPG (contorno `ink`, filete `paper` e contorno interno `ink-2`).
- Sprites com `image-rendering: pixelated`; animações com `steps()` (movimento quadro a quadro).
- Fotos e vídeos das fases **não** são pixelizados, para o texto dos balões continuar legível.

## Componentes

| Componente | Onde | Arquivo |
|---|---|---|
| Sprites desenhados à mão (matrizes de caracteres → canvas) | Lumi, coração, estrelas, cartuchos, cursor, check/x, nuvem, tile do fundo | `js/sprites.js` |
| Medidor de pontuação (rótulo PONTUAÇÃO no rodapé): 20 blocos para 140 XP, enche bloco a bloco, marcas em 35/70/105 XP (= limiares de nível) | rodapé da pergunta, tela final | `js/pixel-ui.js` (`MedidorEnergia`) |
| Indicador de proximidade (3 blocos: perto ×2.0, médio ×1.5, longe ×1.0) | rodapé | `css/pixel-base.css` (`.prox`) |
| Lembrete de confiança ("quanto mais certeza, mais perto do sensor" + legenda de pesos) | abaixo das opções da pergunta | `style.css` (`.lembrete-conf`) |
| Caixa de diálogo com efeito de digitação (≤ 0,8 s) | enunciado, seleção de modo | `digitarTexto` |
| Medidor de FPS (tecla **F**): mostra FPS atual, mínimo e médio, e "RF3 OK" se o mínimo for ≥ 30 | qualquer tela | `MedidorFPS` |
| Gráficos pixel (degraus, barras em blocos, mapa de calor) | dashboard | `js/pixel-charts.js` |

## Acessibilidade sensorial

- Com `prefers-reduced-motion`, o rolamento do fundo, o efeito de digitação, as partículas e o enchimento animado são desligados.
- Nada pisca mais rápido que 1 Hz (o "APERTE QUALQUER BOTÃO" alterna a cada 1 s, ou seja, um ciclo a cada 2 s).
- Feedback de erro sem vermelho forte, sem tremor e sem som agressivo.

## Atalhos de desenvolvimento

- `index.html?demo=modo|video|pergunta|acerto|erro|fim` abre direto numa tela (para capturas do relatório). Não envia nada ao servidor.
- No modo simulação: **1–4** responde, **M** troca o modo, **R** reinicia, **D** abre o painel de debug e **F** liga o medidor de FPS.
- `dashboard.html?aba=progresso` abre direto na aba de progresso.
