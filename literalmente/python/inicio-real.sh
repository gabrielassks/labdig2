#!/bin/bash

echo "🚀 Iniciando o ecossistema LiteralMente 2.0 (Semana 1 - Sensor HC-SR04)..."

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
PORTA_FPGA="${1:-/dev/ttyUSB0}"

cleanup() {
    echo ""
    echo "🛑 Encerrando servidor Python..."
    kill $PYTHON_PID 2>/dev/null
    echo "✅ Ambiente desligado com sucesso."
    exit
}

trap cleanup INT TERM EXIT

# Verifica se a porta serial física existe; se não existir, roda em modo Mock/Simulação
if [ -e "$PORTA_FPGA" ]; then
    if [ ! -r "$PORTA_FPGA" ]; then
        echo "⚠️ Sem permissão de leitura em $PORTA_FPGA. Tentando liberar com sudo chmod 666..."
        sudo chmod 666 "$PORTA_FPGA" || true
    fi
    echo "🔌 Porta serial detectada em: $PORTA_FPGA"
    python3 "$SCRIPT_DIR/servidor.py" "$PORTA_FPGA" &
else
    echo "🧪 Porta $PORTA_FPGA não encontrada. Iniciando em MODO MOCK/SIMULAÇÃO no PC..."
    python3 "$SCRIPT_DIR/servidor.py" --mock &
fi

PYTHON_PID=$!
sleep 1

URL="http://localhost:8000/web/index.html"
echo "🌐 Abrindo a interface gráfica em: $URL"

if command -v wslview >/dev/null 2>&1; then
    wslview "$URL" &
elif command -v explorer.exe >/dev/null 2>&1; then
    explorer.exe "$URL" &
elif command -v google-chrome >/dev/null 2>&1; then
    google-chrome --autoplay-policy=no-user-gesture-required "$URL" &
elif command -v xdg-open >/dev/null 2>&1; then
    xdg-open "$URL" &
fi

echo "======================================================="
echo "🎮 SISTEMA LITERALMENTE 2.0 ONLINE!"
echo "👉 Acesse no navegador: $URL"
echo "👉 Use o painel 'Simulador FPGA + HC-SR04' no canto"
echo "   inferior direito da tela (ou tecla M) para testar!"
echo "-------------------------------------------------------"
echo "Aperte Ctrl + C nesta tela para desligar o sistema."
echo "======================================================="

wait
