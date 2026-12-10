"""Uso: python preparar.py --raiz <carpeta>
Crea carpetas y archivos del canal (sin pisar lo existente) e informa el estado."""
import argparse
import json
from pathlib import Path

from comun import CARPETAS, VIDEO, ejemplos, finales

CONFIG = {
    "flow": {"aspecto": "9:16", "modelo": "Omni 1.2 Flash", "calidad": "360p", "duracion_clip_s": 10,
             "salidas_por_prompt": 1, "modo_escena_1": "Ingredientes", "modo_escenas_siguientes": "Fotogramas"},
    "plan": {"tipo": "gratis", "creditos_diarios": 50},
    "tanda": {"videos_min": 2, "videos_max": 3},
    "miniatura": {"formato": "1080x1920", "tipo": "jpg", "calidad": 92},
    "edicion": {"editor": "local"},
}


def fusionar(base, actual):
    """Agrega las claves nuevas y respeta los valores que ya existían."""
    for k, v in base.items():
        if k not in actual:
            actual[k] = v
        elif isinstance(v, dict) and isinstance(actual[k], dict):
            fusionar(v, actual[k])
    return actual


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raiz", required=True)
    raiz = Path(ap.parse_args().raiz).resolve()
    for c in CARPETAS:
        (raiz / c).mkdir(parents=True, exist_ok=True)
    for c in (ejemplos(raiz), finales(raiz, "short"), finales(raiz, "largo")):
        c.mkdir(parents=True, exist_ok=True)

    cfg = raiz / "config.json"
    actual = json.loads(cfg.read_text(encoding="utf-8-sig")) if cfg.exists() else {}
    fusionar(CONFIG, actual)
    actual["raiz"] = str(raiz)
    cfg.write_text(json.dumps(actual, ensure_ascii=False, indent=2), encoding="utf-8")

    estado = raiz / "estado.json"
    if not estado.exists():
        estado.write_text('{"tanda_actual": null, "cola": [], "ideas_ofrecidas": []}', encoding="utf-8")
    registro = raiz / "registro_creditos.csv"
    if not registro.exists():
        registro.write_text("fecha,titulo,escena,creditos_gastados,creditos_restantes\n", encoding="utf-8")

    carpeta = ejemplos(raiz)
    videos = sorted(p.name for p in carpeta.iterdir() if p.suffix.lower() in VIDEO)
    print(json.dumps({"raiz": str(raiz), "videos_de_referencia": videos,
                      "carpeta_referencias": str(carpeta),
                      "guia_de_estilo": (carpeta / "guia_de_estilo.md").exists()},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
