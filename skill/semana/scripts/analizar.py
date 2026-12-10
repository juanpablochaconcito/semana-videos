"""Análisis de video.
  python analizar.py ejemplos --raiz R            analiza todos los videos de referencia
  python analizar.py video <video> <salida>       specs, hojas de contacto y primer/último fotograma
  python analizar.py continuidad <a> <b> <salida.jpg>   último de a contra primero de b
"""
import argparse
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from comun import VIDEO, duracion, ejemplos, run, sondear


def fotograma(video, destino, ultimo=False):
    if ultimo:
        run("ffmpeg", "-y", "-v", "error", "-sseof", "-0.5", "-i", str(video), "-update", "1", str(destino))
    else:
        run("ffmpeg", "-y", "-v", "error", "-i", str(video), "-frames:v", "1", str(destino))
    return destino


def analizar(video, salida):
    video, salida = Path(video).resolve(), Path(salida).resolve()
    salida.mkdir(parents=True, exist_ok=True)
    info = sondear(video)
    if not info:
        raise SystemExit(f"Archivo dañado o incompleto: {video}")
    streams = {s["codec_type"]: s for s in info["streams"]}
    v, total = streams["video"], duracion(video)

    fotograma(video, salida / "primer_fotograma.png")
    fotograma(video, salida / "ultimo_fotograma.png", ultimo=True)

    # Hojas de contacto: 30 fotogramas por segundo, una imagen por segundo.
    with tempfile.TemporaryDirectory() as tmp:
        run("ffmpeg", "-v", "error", "-i", str(video), "-vf", "fps=30,scale=180:-2", f"{tmp}/%06d.png")
        cuadros = sorted(Path(tmp).glob("*.png"))
        w, h = Image.open(cuadros[0]).size
        cambios, previo = [], None
        for i, f in enumerate(cuadros):
            gris = np.asarray(Image.open(f).convert("L"), dtype=float)
            if previo is not None and np.abs(gris - previo).mean() > 30:
                cambios.append(round(i / 30, 2))
            previo = gris
        for s in range(0, len(cuadros), 30):
            hoja = Image.new("RGB", (w * 6, h * 5), "black")
            for k, f in enumerate(cuadros[s:s + 30]):
                hoja.paste(Image.open(f), ((k % 6) * w, (k // 6) * h))
            hoja.save(salida / f"seg_{s // 30:03d}.jpg", quality=85)

    ficha = (f"# {video.name}\n- {v['width']}x{v['height']}, {v['r_frame_rate']} fps, {v['codec_name']}, "
             f"{total:.2f} s, audio: {streams.get('audio', {}).get('codec_name', 'sin audio')}\n"
             f"- Cambios de plano (s): {cambios or 'ninguno'}\n- Hojas de contacto: {len(range(0, len(cuadros), 30))}\n")
    (salida / "tecnico.md").write_text(ficha, encoding="utf-8")
    print(ficha)


def continuidad(a, b, salida):
    salida = Path(salida).resolve()
    salida.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        fin = Image.open(fotograma(a, Path(tmp) / "a.png", ultimo=True)).convert("RGB")
        ini = Image.open(fotograma(b, Path(tmp) / "b.png")).convert("RGB").resize(fin.size)
    par = Image.new("RGB", (fin.width * 2, fin.height))
    par.paste(fin, (0, 0))
    par.paste(ini, (fin.width, 0))
    par.save(salida, quality=90)
    chico = lambda im: np.asarray(im.convert("L").resize((90, 160)), dtype=float)
    dif = np.abs(chico(fin) - chico(ini)).mean()
    veredicto = "continuo" if dif < 8 else "revisar" if dif < 18 else "SALTO VISIBLE"
    print(f"Diferencia: {dif:.1f} ({veredicto}). Mira siempre la imagen: {salida}")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="accion", required=True)
    sub.add_parser("ejemplos").add_argument("--raiz", required=True)
    p = sub.add_parser("video")
    p.add_argument("video")
    p.add_argument("salida")
    p = sub.add_parser("continuidad")
    p.add_argument("a")
    p.add_argument("b")
    p.add_argument("salida")
    a = ap.parse_args()

    if a.accion == "video":
        analizar(a.video, a.salida)
    elif a.accion == "continuidad":
        continuidad(a.a, a.b, a.salida)
    else:
        raiz = Path(a.raiz).resolve()
        carpeta = ejemplos(raiz)
        videos = sorted(p for p in carpeta.glob("*") if p.suffix.lower() in VIDEO)
        if not videos:
            raise SystemExit(f"No hay videos de referencia. Ponlos en: {carpeta}")
        for v in videos:
            analizar(v, raiz / "_trabajo" / "_ejemplos" / v.stem)


if __name__ == "__main__":
    main()
