"""Funciones compartidas por los scripts de /crearvideoanimado."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

CARPETAS = ["miniaturas", "montajes", "archivos", "_trabajo"]
VIDEO = {".mp4", ".mov", ".webm", ".mkv", ".m4v"}

for flujo in (sys.stdout, sys.stderr):
    flujo.reconfigure(encoding="utf-8", errors="replace")


def base_de(raiz):
    """Carpeta base del sistema si raiz es <base>/trabajo/<tipo>; si no, None."""
    raiz = Path(raiz).resolve()
    return raiz.parent.parent if raiz.parent.name == "trabajo" else None


def ejemplos(raiz):
    """Videos de referencia del estilo."""
    base = base_de(raiz)
    return base / "referencias" / Path(raiz).name if base else Path(raiz) / "01_ejemplos"


def finales(raiz, tipo):
    """Videos terminados; tipo es short o largo."""
    base = base_de(raiz)
    padre = base / "videos_finales" / Path(raiz).name if base else Path(raiz) / "videos"
    return padre / {"short": "shorts", "largo": "largos"}[tipo]


def nombre_seguro(titulo):
    limpio = re.sub(r"[/\\:*?\"<>|#&']", "", titulo).strip().rstrip(". ")
    if not limpio:
        sys.exit("El título queda vacío al quitar los caracteres no permitidos.")
    return limpio


def run(*a, cwd=None):
    r = subprocess.run(a, capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=cwd)
    if r.returncode:
        sys.exit(f"Falló {a[0]}:\n{r.stderr[-3000:]}")
    return r


def sondear(video):
    """Datos de ffprobe, o None si el archivo está incompleto o no es video."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        return None
    info = json.loads(r.stdout)
    return info if any(s["codec_type"] == "video" for s in info.get("streams", [])) else None


def duracion(video):
    info = sondear(video)
    if not info:
        sys.exit(f"Archivo de video dañado o incompleto: {video}")
    return float(info["format"]["duration"])


def exportar(destino, *args, cwd=None):
    """ffmpeg escribe en un archivo temporal y solo al terminar bien reemplaza el destino."""
    destino = Path(destino).resolve()
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_name(destino.stem + ".part" + destino.suffix)
    run("ffmpeg", "-y", "-v", "error", *args, str(temporal), cwd=cwd)
    duracion(temporal)
    os.replace(temporal, destino)
    return destino


def escenas(carpeta, titulo):
    """Clips <Título>_escena_NN.mp4 en orden. Falla si falta algún número."""
    patron = re.compile(re.escape(titulo) + r"_escena_(\d+)\.mp4$", re.IGNORECASE)
    halladas = sorted((int(m.group(1)), p) for p in Path(carpeta).glob("*.mp4") if (m := patron.match(p.name)))
    if not halladas:
        sys.exit(f"No hay clips '{titulo}_escena_NN.mp4' en {carpeta}")
    numeros = [n for n, _ in halladas]
    if numeros != list(range(1, len(numeros) + 1)):
        sys.exit(f"Faltan escenas: hay {numeros} y deberían ser consecutivas desde 1.")
    return [p for _, p in halladas]
