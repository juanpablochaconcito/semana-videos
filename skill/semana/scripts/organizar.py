"""Reune las carpetas antiguas en una sola carpeta base, sin borrar ni sobrescribir nada.
  python organizar.py --base B [--animado "videos canal"] [--reddit "historias de reddit"]   muestra el plan
  ... --aplicar                                                                             lo ejecuta
  python organizar.py --base B --deshacer                                                   lo revierte
Cada movimiento queda anotado en <base>/archivo/movimientos.json."""
import argparse
import json
import shutil
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def plan(base, animado, reddit):
    """Lista de (origen, destino). El orden importa: primero lo interior, al final la carpeta."""
    ref, fin, arch = base / "referencias", base / "videos_finales", base / "archivo"
    pasos = []
    if animado:
        pasos += [
            (animado / "01_ejemplos", ref / "stickman"),
            (animado / "videos" / "shorts final", fin / "stickman" / "shorts"),
            (animado / "videos" / "videos largos final", fin / "stickman" / "largos"),
            (animado / "03_videos_finales", base / "trabajo" / "stickman" / "montajes"),
            (animado / "02_miniaturas", base / "trabajo" / "stickman" / "miniaturas"),
        ]
        pasos += [(animado / n, arch / "stickman" / n) for n in ("videos", "videoslargosfinal", "editor_consola", "scripts")]
        pasos += [(z, arch / "stickman" / z.name) for z in sorted(animado.glob("*.zip"))]
        pasos += [(animado / "instalar.ps1", arch / "stickman" / "instalar.ps1")]
        pasos += [(animado, base / "trabajo" / "stickman")]
    if reddit:
        pasos += [
            (reddit / "videos base", ref / "fondos"),
            (reddit / "01_ejemplos", ref / "reddit"),
            (reddit / "videos largos" / "salida", fin / "reddit" / "largos"),
            (reddit / "videos cortos" / "salida", fin / "reddit" / "shorts"),
        ]
        guiones = base / "trabajo" / "reddit" / "guiones"
        pasos += [(reddit / "videos largos" / n, guiones / n) for n in ("historia.txt", "borrador.txt")]
        pasos += [(reddit / n, arch / "reddit" / n)
                  for n in ("videos largos", "videos cortos", "muestras", "muestra_voz.wav", ".claude")]
        pasos += [(m, base / "trabajo" / "reddit" / "publicaciones" / m.name)
                  for m in sorted(reddit.glob("publicacion_*.md"))]
        pasos += [(reddit, base / "trabajo" / "reddit")]
    pasos += [(base / "miniaturas", fin / "reddit" / "miniaturas"),
              (base / "facebook", base / "trabajo" / "reddit" / "publicaciones" / "facebook"),
              (base / "subir_manana", base / "por_subir"),
              (base / "subir_hoy", arch / "subir_hoy"),
              (base / "recordatorio_domingo.ics", arch / "recordatorio_domingo.ics"),
              (base / "semana.zip", arch / "semana.zip")]
    return pasos


def mover(origen, destino, hechos):
    if not origen.exists():
        return
    if not destino.exists():
        destino.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(origen), str(destino))
        hechos.append([str(origen), str(destino)])
    elif origen.is_dir() and destino.is_dir():
        for hijo in sorted(origen.iterdir()):
            mover(hijo, destino / hijo.name, hechos)
        if not any(origen.iterdir()):
            try:
                origen.rmdir()  # carpeta ya vacia
                hechos.append([str(origen), None])
            except OSError:
                print(f"AVISO: {origen} quedo vacia pero Windows la tiene en uso; puedes borrarla despues.")
    else:  # nunca se sobrescribe
        mover(origen, destino.with_name(f"{destino.stem}_anterior{destino.suffix}"), hechos)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", required=True)
    ap.add_argument("--animado")
    ap.add_argument("--reddit")
    ap.add_argument("--aplicar", action="store_true")
    ap.add_argument("--deshacer", action="store_true")
    a = ap.parse_args()
    base = Path(a.base).resolve()
    registro = base / "archivo" / "movimientos.json"
    hechos = json.loads(registro.read_text(encoding="utf-8")) if registro.exists() else []

    if a.deshacer:
        for origen, destino in reversed(hechos):
            if destino is None:
                Path(origen).mkdir(parents=True, exist_ok=True)
            elif Path(destino).exists() and not Path(origen).exists():
                Path(origen).parent.mkdir(parents=True, exist_ok=True)
                shutil.move(destino, origen)
        registro.unlink(missing_ok=True)
        print(f"Revertidos {len(hechos)} movimientos.")
        return

    pasos = plan(base, Path(a.animado).resolve() if a.animado else None,
                 Path(a.reddit).resolve() if a.reddit else None)
    if not a.aplicar:
        for origen, destino in pasos:
            if origen.exists():
                print(f"{origen}  ->  {destino}")
        print("Nada se ha movido. Repite con --aplicar.")
        return
    registro.parent.mkdir(parents=True, exist_ok=True)
    try:
        for origen, destino in pasos:
            mover(origen, destino, hechos)
    finally:  # aunque algo falle, queda anotado lo movido
        registro.write_text(json.dumps(hechos, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"Movimientos anotados: {len(hechos)} en {registro}")


if __name__ == "__main__":
    main()
