#!/usr/bin/env bash
# Singular Propostas — instalador local
# Roda 1x por máquina. Instala deps Python e valida Chrome.

set -e

cd "$(dirname "$0")"

echo "🔧 Singular Propostas — Setup"
echo ""

# Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 não encontrado. Instale: https://www.python.org/downloads/"
    exit 1
fi
echo "✓ Python 3: $(python3 --version)"

# pip deps
echo ""
echo "📦 Instalando dependências Python..."
python3 -m pip install --user -q jinja2 pyyaml || {
    echo "❌ Falha ao instalar deps. Tente: python3 -m pip install jinja2 pyyaml"
    exit 1
}
echo "✓ jinja2 + pyyaml instalados"

# Chrome
echo ""
echo "🔍 Verificando Chrome/Chromium..."
CHROME=""
for c in \
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
    "/usr/bin/google-chrome" \
    "/usr/bin/chromium" \
    "/usr/bin/chromium-browser"; do
    if [ -x "$c" ]; then
        CHROME="$c"
        break
    fi
done

if [ -z "$CHROME" ]; then
    echo "⚠️  Chrome/Chromium não encontrado."
    echo "   macOS:  baixe em https://www.google.com/chrome/"
    echo "   Linux:  sudo apt install chromium-browser  (ou chrome equivalente)"
    echo "   Você pode usar --html-only por enquanto."
else
    echo "✓ Chrome encontrado: $CHROME"
fi

echo ""
echo "✅ Setup completo."
echo ""
echo "Próximo passo:"
echo "  cp exemplos/_exemplo.yaml propostas/cliente.yaml"
echo "  # edita yaml"
echo "  python3 scripts/gerar.py propostas/cliente.yaml"
