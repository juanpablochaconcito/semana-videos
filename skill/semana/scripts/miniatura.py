"""Uso: python miniatura.py --raiz R --titulo T --imagen <png|jpg> [--texto "3 A 5 PALABRAS"]
Crea miniaturas/T.jpg (1080x1920, menos de 2 MB)."""
import argparse
import os
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

from comun import nombre_seguro


def partir(dibujo, texto, fuente, ancho):
    lineas = []
    for palabra in texto.split():
        prueba = f"{lineas[-1]} {palabra}" if lineas else palabra
        if lineas and dibujo.textlength(prueba, font=fuente) <= ancho:
            lineas[-1] = prueba
        else:
            lineas.append(palabra)
    return lineas


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raiz", required=True)
    ap.add_argument("--titulo", required=True)
    ap.add_argument("--imagen", required=True)
    ap.add_argument("--texto")
    a = ap.parse_args()
    titulo = nombre_seguro(a.titulo)
    texto = (a.texto or " ".join(titulo.split()[:5])).upper()

    img = ImageOps.fit(Image.open(a.imagen).convert("RGB"), (1080, 1920), Image.LANCZOS)
    img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=80))
    d = ImageDraw.Draw(img)
    ruta = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "ariblk.ttf"
    for tam in range(150, 60, -6):  # la letra más grande que quepa en 3 líneas
        fuente = ImageFont.truetype(str(ruta), tam)
        lineas = partir(d, texto, fuente, 900)
        if len(lineas) <= 3 and all(d.textlength(l, font=fuente) <= 900 for l in lineas):
            break
    y = 180
    for i, linea in enumerate(lineas):
        color = "#FFE000" if i == len(lineas) - 1 else "white"
        d.text((540, y), linea, font=fuente, fill=color, anchor="ma", stroke_width=12, stroke_fill="black")
        y += int(tam * 1.15)

    destino = Path(a.raiz).resolve() / "miniaturas" / f"{titulo}.jpg"
    destino.parent.mkdir(parents=True, exist_ok=True)
    for calidad in (92, 85, 75):
        img.save(destino, quality=calidad)
        if destino.stat().st_size < 2_000_000:
            break
    print("Miniatura:", destino)


if __name__ == "__main__":
    main()
