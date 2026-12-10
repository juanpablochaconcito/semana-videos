"""Descargas ordenadas y registro de créditos.
  python archivos.py marca
      Imprime la hora actual. Anótala ANTES de pulsar «Descargar».
  python archivos.py escena --raiz R --titulo T --numero 1 --desde <marca>
      Espera el MP4 nuevo y lo guarda como archivos/T/T_escena_01.mp4
  python archivos.py registrar --raiz R --titulo T --numero 1 --gastados 10 --restantes 40
"""
import argparse
import csv
import datetime
import shutil
import sys
import time
from pathlib import Path

from comun import duracion, nombre_seguro, sondear


def carpeta_descargas():
    try:
        import winreg
        clave = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, clave) as k:
            valor = winreg.QueryValueEx(k, "{374DE290-123F-4565-9164-39C4925E467B}")[0]
            return Path(winreg.ExpandEnvironmentStrings(valor))
    except (ImportError, OSError):
        return Path.home() / "Downloads"


def creado(p):
    s = p.stat()
    # En Windows la fecha de creación es la de la descarga; la de modificación puede venir del servidor.
    return getattr(s, "st_birthtime", s.st_ctime)


def esperar_descarga(origen, desde, espera):
    limite = time.time() + espera
    tamanos = {}
    while True:
        nuevos = [p for p in origen.glob("*.mp4") if creado(p) >= desde - 2]
        if len(nuevos) > 1:
            sys.exit("Hay varios MP4 nuevos, no sé cuál es: " + ", ".join(p.name for p in nuevos))
        if nuevos:
            p = nuevos[0]
            tam = p.stat().st_size
            if tam and tamanos.get(p) == tam and sondear(p):
                return p
            tamanos[p] = tam
        if time.time() > limite:
            sys.exit(f"No apareció ningún MP4 completo en {origen} tras {espera} s.")
        time.sleep(2)


def guardar(origen, destino):
    destino.parent.mkdir(parents=True, exist_ok=True)
    if destino.exists():  # no se borra nada: la versión anterior se aparta
        previo = destino.parent / "anteriores" / f"{destino.stem}_{int(time.time())}{destino.suffix}"
        previo.parent.mkdir(exist_ok=True)
        shutil.move(destino, previo)
    shutil.move(origen, destino)
    print(f"Guardado: {destino} ({duracion(destino):.2f} s)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=["marca", "escena", "registrar"])
    ap.add_argument("--raiz")
    ap.add_argument("--titulo")
    ap.add_argument("--numero", type=int)
    ap.add_argument("--desde", type=float)
    ap.add_argument("--origen", help="Carpeta de descargas (por defecto la de Windows)")
    ap.add_argument("--espera", type=int, default=120)
    ap.add_argument("--gastados", type=int)
    ap.add_argument("--restantes", type=int)
    a = ap.parse_args()

    if a.accion == "marca":
        print(int(time.time()))
        return
    necesarios = {"escena": ["raiz", "titulo", "numero", "desde"],
                  "registrar": ["raiz", "titulo", "numero", "gastados", "restantes"]}[a.accion]
    faltan = [n for n in necesarios if getattr(a, n) is None]
    if faltan:
        ap.error("faltan: " + ", ".join("--" + n for n in faltan))
    raiz, titulo = Path(a.raiz).resolve(), nombre_seguro(a.titulo)

    if a.accion == "registrar":
        with open(raiz / "registro_creditos.csv", "a", newline="", encoding="utf-8") as f:
            csv.writer(f).writerow([datetime.date.today().isoformat(), titulo, a.numero, a.gastados, a.restantes])
        print("Registrado.")
        return

    origen = Path(a.origen) if a.origen else carpeta_descargas()
    archivo = esperar_descarga(origen, a.desde, a.espera)
    guardar(archivo, raiz / "archivos" / titulo / f"{titulo}_escena_{a.numero:02d}.mp4")


if __name__ == "__main__":
    main()
