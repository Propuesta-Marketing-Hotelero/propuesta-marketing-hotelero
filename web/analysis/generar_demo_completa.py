"""Crea un HTML autónomo con las seis páginas y sus datos sintéticos."""
from pathlib import Path
import argparse
import base64
import json
import mimetypes

ROOT = Path(__file__).resolve().parents[1]


def generar(salida):
    files = {}
    for path in sorted((ROOT / 'dist').rglob('*')):
        if not path.is_file() or path.suffix not in {'.html', '.css', '.js', '.json', '.csv', '.zip'}:
            continue
        relative = path.relative_to(ROOT / 'dist').as_posix()
        if relative.startswith('__qa-') or path.name in {'analytics.js', 'google941c58bb43201dd8.html'}:
            continue
        binary = path.suffix == '.zip'
        files[relative] = {
            'body': base64.b64encode(path.read_bytes()).decode() if binary else path.read_text(encoding='utf-8'),
            'encoding': 'base64' if binary else 'utf8',
            'mime': mimetypes.guess_type(path.name)[0] or 'application/octet-stream',
        }
    data = json.dumps(files, ensure_ascii=False).replace('<', '\\u003c')
    runtime = (ROOT / 'analysis/demo_runtime.js').read_text(encoding='utf-8')
    html = '''<!doctype html><html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Hotel Intelligence · Web completa</title><style>html,body{margin:0;width:100%;height:100%;overflow:hidden;background:#f6f7f4}#hi-app{display:block;width:100%;height:100%;border:0}#hi-loading{position:fixed;inset:0;display:grid;place-items:center;background:#f6f7f4;color:#244c38;font:18px system-ui;z-index:10}</style></head><body><div id="hi-loading" role="status">Cargando Hotel Intelligence…</div><iframe id="hi-app" title="Hotel Intelligence"></iframe><noscript>Activa JavaScript para explorar esta demostración interactiva.</noscript>'''
    html += '<script id="hi-files" type="application/json">' + data + '</script>'
    html += '<script>' + runtime + '</script></body></html>'
    salida.parent.mkdir(parents=True, exist_ok=True)
    salida.write_text(html, encoding='utf-8')
    print(f'Demostración completa: {len(files)} archivos incluidos; {salida.stat().st_size} bytes')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('salida', type=Path)
    generar(parser.parse_args().salida)
