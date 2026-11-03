"""Empaqueta código, datos sintéticos y web para ejecutar el proyecto localmente."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
ROOT=Path(__file__).resolve().parents[1]
output=ROOT/'dist/downloads/hotel_intelligence_proyecto.zip'
output.parent.mkdir(parents=True,exist_ok=True)
with ZipFile(output,'w',ZIP_DEFLATED) as archive:
    for folder in ['analysis','data','dist']:
        for f in sorted((ROOT/folder).rglob('*')):
            if f.is_file() and f!=output and '__pycache__' not in f.parts:
                archive.write(f,'web/'+str(f.relative_to(ROOT)))
    for name in ['README.md','requirements.txt']:
        archive.write(ROOT/name,'web/'+name)
with ZipFile(output) as archive:
    assert archive.testzip() is None
    print(f'ZIP verificado: {len(archive.namelist())} archivos; {output.stat().st_size} bytes')
