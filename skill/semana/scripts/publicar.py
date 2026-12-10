"""Uso: python publicar.py --raiz <canal> --tipo short|largo --video <mp4> --nombre <nombre>
        --titulo <titulo> --descripcion <texto> --hashtags <"#a #b">
Copia el video terminado a videos_finales/<canal>/<shorts | largos> y anota su texto en textos.txt."""
import argparse
import re
import shutil
from pathlib import Path

from comun import finales

SEPARADOR = "\n\n" + "-" * 50 + "\n\n"


def main():
    ap = argparse.ArgumentParser()
    for campo in ("raiz", "tipo", "video", "nombre", "titulo", "descripcion", "hashtags"):
        ap.add_argument(f"--{campo}", required=True)
    a = ap.parse_args()
    if a.tipo not in ("short", "largo"):
        ap.error("--tipo debe ser short o largo")

    origen = Path(a.video)
    destino = finales(a.raiz, a.tipo)
    destino.mkdir(parents=True, exist_ok=True)
    nombre = re.sub(r'[<>:"/\\|?*]', "", a.nombre).strip()
    copia = destino / f"{nombre}{origen.suffix}"
    shutil.copy2(origen, copia)

    cabecera = f"VIDEO: {copia.name}"
    bloque = f"{cabecera}\n{a.titulo}\n\n{a.descripcion}\n\n{a.hashtags}"
    txt = destino / "textos.txt"
    previo = txt.read_text(encoding="utf-8-sig").strip() if txt.exists() else ""
    bloques = [b for b in previo.split(SEPARADOR) if b and b.split("\n", 1)[0] != cabecera]
    txt.write_text(SEPARADOR.join(bloques + [bloque]) + "\n", encoding="utf-8-sig")
    print(f"Publicado: {copia}\nTexto en: {txt}")


if __name__ == "__main__":
    main()
