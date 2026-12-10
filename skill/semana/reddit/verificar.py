"""Revisa que este instalado todo lo necesario para crear los videos.

Uso: python verificar.py   (termina con error si falta algo)
"""
import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
VOCES = {
    "es_ES-davefx-medium": "es/es_ES/davefx/medium",
    "es_AR-daniela-high": "es/es_AR/daniela/high",
}
URL = "https://huggingface.co/rhasspy/piper-voices/resolve/main"

faltan = []


def revisar(nombre, ok, arreglo):
    print(f"[{'OK' if ok else 'FALTA'}] {nombre}")
    if not ok:
        faltan.append((nombre, arreglo))


revisar("Python 3.9 o superior", sys.version_info >= (3, 9),
        "winget install --id Python.Python.3.12 -e")
for programa in ("ffmpeg", "ffprobe"):
    revisar(f"{programa} (editor de video)", shutil.which(programa) is not None,
            "winget install --id Gyan.FFmpeg -e   (y abrir una terminal nueva)")

if shutil.which("ffmpeg"):
    filtros = subprocess.run(["ffmpeg", "-hide_banner", "-filters"],
                             capture_output=True, text=True).stdout
    revisar("ffmpeg con subtitulos (filtro ass)", " ass " in filtros,
            "winget install --id Gyan.FFmpeg -e")

for modulo, paquete in (("piper", "piper-tts"), ("numpy", "numpy")):
    revisar(f"{paquete} (voz y musica)", any(importlib.util.find_spec(m) is not None for m in (modulo, "piper_tts" if modulo == "piper" else modulo)),
            f"python -m pip install {paquete}")

for voz, ruta in VOCES.items():
    for archivo in (f"{voz}.onnx", f"{voz}.onnx.json"):
        revisar(f"voz {archivo}", (RAIZ / "voces" / archivo).is_file(),
                f'curl.exe -sSfL --create-dirs --retry 4 --retry-all-errors '
                f'-o "voces\\{archivo}" "{URL}/{ruta}/{archivo}"')

revisar("crear_video.py", (RAIZ / "crear_video.py").is_file(),
        "Copiar crear_video.py a la carpeta del proyecto")
base = RAIZ.parent.parent / "referencias" / "fondos" if RAIZ.parent.name == "trabajo" else RAIZ / "videos base"
revisar("video de fondo",
        any(p.suffix.lower() in {".mp4", ".mov", ".mkv", ".webm"} for p in base.glob("*")),
        f"Poner en {base} un video con licencia comprobada (CC BY)")

if faltan:
    print("\nPara instalar lo que falta:")
    for nombre, arreglo in faltan:
        print(f"- {nombre}:\n    {arreglo}")
    sys.exit(1)
print("\nTodo listo.")
