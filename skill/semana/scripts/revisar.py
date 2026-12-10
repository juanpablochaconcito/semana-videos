"""Uso: python revisar.py <video.mp4> <carpeta_salida>
Saca hojas con 4 fotogramas por segundo, en grande, para revisar manos, piernas, objetos y boca."""
import subprocess
import sys
from pathlib import Path


def main():
    video, salida = Path(sys.argv[1]), Path(sys.argv[2])
    salida.mkdir(parents=True, exist_ok=True)
    patron = salida / f"{video.stem}_detalle_%02d.jpg"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(video), "-vf",
                    "fps=4,scale=270:-2,tile=5x2", str(patron)], check=True)
    for hoja in sorted(salida.glob(f"{video.stem}_detalle_*.jpg")):
        print(hoja)


if __name__ == "__main__":
    main()
