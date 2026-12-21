#!/usr/bin/env python3
"""
Gera comunicado PDF Singular a partir de YAML.

Uso:
    python3 scripts/gerar.py documentos/comunicado.yaml
    python3 scripts/gerar.py documentos/comunicado.yaml --keep-html
"""
import sys
import shutil
import subprocess
import argparse
from pathlib import Path

try:
    import yaml
    from jinja2 import Environment, FileSystemLoader
except ImportError:
    print("ERRO: deps faltando. Rode: ./install.sh", file=sys.stderr)
    sys.exit(1)

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE_DIR = ROOT / "template"


def find_chrome():
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
        "/usr/bin/chromium-browser",
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chrome"),
    ]
    for c in candidates:
        if c and Path(c).exists():
            return c
    raise FileNotFoundError("Chrome/Chromium não encontrado.")


def load_yaml(path):
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_context(data):
    required = ["title", "cover_brand", "cover_h1", "pages"]
    for r in required:
        if r not in data:
            raise ValueError(f"Campo obrigatório faltando: '{r}'")

    logo_path = TEMPLATE_DIR / "logo.svg"
    with open(logo_path, "r", encoding="utf-8") as f:
        logo_raw = f.read()
    # Inline style for cover (green, big)
    logo_inline = logo_raw.replace('<svg ', '<svg viewBox="0 0 1674.01 310.97" ', 1) if 'viewBox' not in logo_raw else logo_raw

    ctx = dict(data)
    ctx["logo"] = logo_inline
    ctx.setdefault("year", "2026")
    ctx.setdefault("whatsapp_intl", "5554991000520")
    ctx.setdefault("whatsapp_display", "(54) 99100-0520")
    ctx.setdefault("cover_footer_left", "Singular Contabilidade")
    ctx.setdefault("cover_footer_right", "")
    ctx.setdefault("header_logo_text", "Singular · Comunicado")
    ctx.setdefault("footer_right", data["title"])
    return ctx


def render_html(ctx):
    env = Environment(loader=FileSystemLoader(str(TEMPLATE_DIR)), autoescape=False)
    template = env.get_template("comunicado.html.j2")
    return template.render(**ctx)


def html_to_pdf(html_path, pdf_path):
    chrome = find_chrome()
    cmd = [chrome, "--headless", "--disable-gpu", "--no-pdf-header-footer",
           f"--print-to-pdf={pdf_path}", f"file://{html_path}"]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if not Path(pdf_path).exists():
        print("STDERR:", result.stderr, file=sys.stderr)
        raise RuntimeError("Falha ao gerar PDF.")


def main():
    parser = argparse.ArgumentParser(description="Gera comunicado PDF Singular.")
    parser.add_argument("yaml_path")
    parser.add_argument("--keep-html", action="store_true")
    parser.add_argument("--html-only", action="store_true")
    parser.add_argument("-o", "--output")
    args = parser.parse_args()

    yaml_path = Path(args.yaml_path).resolve()
    if not yaml_path.exists():
        print(f"ERRO: YAML não encontrado: {yaml_path}", file=sys.stderr)
        sys.exit(1)

    data = load_yaml(yaml_path)
    ctx = build_context(data)
    html = render_html(ctx)

    out_dir = yaml_path.parent
    stem = data.get("filename", yaml_path.stem)
    html_path = out_dir / f"{stem}.html"
    pdf_path = Path(args.output) if args.output else out_dir / f"{stem}.pdf"

    with open(html_path, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"✓ HTML: {html_path}")

    if args.html_only:
        return

    html_to_pdf(str(html_path), str(pdf_path))
    print(f"✓ PDF:  {pdf_path}")

    if not args.keep_html:
        html_path.unlink()


if __name__ == "__main__":
    main()
