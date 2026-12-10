"""Instalador de la skill /semana para Claude Code (Windows).

  python instalar.py                      instalacion guiada (hace preguntas)
  python instalar.py --si                 sin preguntas, con los valores indicados
Opciones: --base CARPETA  --redes youtube,facebook,tiktok,instagram  --destino CARPETA_DE_LA_SKILL
          --sin-dependencias (copia la skill y revisa, sin instalar programas ni descargar voces)
No borra videos ni archivos del usuario; si la skill ya existia, guarda una copia."""
import argparse
import datetime
import io
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

REPO = "juanpablochaconcito/semana-videos"
sys.stdout.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)


def preguntar(texto, defecto, automatico):
    if automatico:
        return defecto
    try:
        return input(f"{texto} [{defecto}]: ").strip().strip('"') or defecto
    except EOFError:
        return defecto


def escritorio():
    try:
        import winreg
        clave = r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders"
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, clave) as k:
            return Path(os.path.expandvars(winreg.QueryValueEx(k, "Desktop")[0]))
    except (ImportError, OSError):
        return Path.home() / "Desktop"


def definir_horario(destino, base):
    """El usuario fija sus horas en el Excel; se repite hasta que sea valido o decida dejarlo."""
    excel = base / "calendario_publicacion.xlsx"
    if not excel.exists():
        print("\nNo se creó el Excel; /semana te pedirá el horario cuando esté instalado.")
        return
    print(f"""
=== Define tu horario de publicación ===
Se abrirá {excel}
  - Hoja «Horarios»: la hora de cada video en cada red (HH:MM). Vacío = no se publica.
  - Hoja «Redes»: en cuáles publicas y el nombre de tu canal o página.
  - Hoja «Ajustes»: el día en que se escriben los guiones.
Las horas que ves son solo una propuesta. Cambia lo que quieras, GUARDA y CIERRA el Excel.""")
    while True:
        try:
            os.startfile(excel)
        except OSError:
            print("No pude abrirlo; ábrelo tú.")
        try:
            input("Cuando lo hayas guardado y cerrado, pulsa Enter... ")
        except EOFError:
            return
        if subprocess.run([sys.executable, str(destino / "scripts" / "calendario.py"),
                           "confirmar", "--base", str(base)]).returncode == 0:
            return
        if not preguntar("Hay algo que corregir. ¿Abrir otra vez? (s/n)", "s", False).lower().startswith("s"):
            return


def origen(tmp):
    """La skill junto a este archivo (repositorio clonado) o descargada de GitHub."""
    aqui = Path(__file__).resolve().parent if "__file__" in globals() else None
    if aqui and (aqui / "skill" / "semana" / "SKILL.md").is_file():
        return aqui / "skill" / "semana"
    url = f"https://github.com/{REPO}/archive/refs/heads/main.zip"
    print("Descargando", url)
    try:
        datos = urllib.request.urlopen(url, timeout=60).read()
    except OSError as e:
        sys.exit(f"No se pudo descargar ({e}). Si el repositorio es privado, clónalo con:\n"
                 f"  gh repo clone {REPO}\ny ejecuta instalar.py desde esa carpeta.")
    zipfile.ZipFile(io.BytesIO(datos)).extractall(tmp)
    halladas = list(Path(tmp).glob("*/skill/semana"))
    if not halladas:
        sys.exit("El archivo descargado no contiene la skill.")
    return halladas[0]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base")
    ap.add_argument("--redes")
    ap.add_argument("--destino", default=str(Path.home() / ".claude" / "skills" / "semana"))
    ap.add_argument("--sin-dependencias", action="store_true")
    ap.add_argument("--si", action="store_true", help="no preguntar nada")
    a = ap.parse_args()

    if os.name != "nt":
        sys.exit("Este sistema está preparado para Windows.")
    print("=== Instalador de /semana ===")
    print("Instala la skill, crea las carpetas y el Excel de publicación y, si aceptas,")
    print("instala Python, ffmpeg, paquetes y voces (unos 900 MB).\n")

    destino = Path(a.destino).expanduser().resolve()
    anterior = destino / "base.txt"
    defecto_base = anterior.read_text(encoding="utf-8-sig").strip() if anterior.exists() else str(escritorio() / "semana-videos")
    base = a.base or preguntar("1. ¿Carpeta donde se guardarán los videos?", defecto_base, a.si)
    base = Path(os.path.expandvars(base)).expanduser().resolve()
    redes = a.redes or preguntar("2. ¿En qué redes publicarás? (youtube, facebook, tiktok, instagram)",
                                 "youtube,facebook", a.si)
    instalar = not a.sin_dependencias and preguntar(
        "3. ¿Instalo lo que falte en este equipo? (s/n)", "s", a.si).lower().startswith("s")

    with tempfile.TemporaryDirectory() as tmp:
        fuente = origen(tmp)
        base_previa = anterior.read_bytes() if anterior.exists() else None
        if destino.exists():
            copia = destino.parent.parent / "copias_semana" / f"{datetime.datetime.now():%Y%m%d_%H%M%S}"
            shutil.copytree(destino, copia)
            print("Copia de la versión anterior:", copia)
        shutil.copytree(fuente, destino, dirs_exist_ok=True,
                        ignore=shutil.ignore_patterns("__pycache__", "base.txt"))
        if base_previa:
            anterior.write_bytes(base_previa)
    print("Skill instalada en:", destino, "\n")

    comando = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
               str(destino / "scripts" / "instalar_todo.ps1"), "-Base", str(base), "-Redes", redes]
    if instalar:
        comando.append("-Instalar")
    salida = subprocess.run(comando).returncode
    if not a.si:
        definir_horario(destino, base)

    print(f"""
=== Lo que te toca a ti ===
1. Videos de ejemplo del estilo Stickman (2 o 3):   {base / 'referencias' / 'stickman'}
2. Videos de ejemplo de historias de Reddit:        {base / 'referencias' / 'reddit'}
3. Videos de fondo CC BY (1 vertical y 1 horizontal): {base / 'referencias' / 'fondos'}
   Los enlaces recomendados están en LICENCIAS.md, en esa misma carpeta.
4. Tu horario de publicación (puedes cambiarlo):   {base / 'calendario_publicacion.xlsx'}
5. Abre Claude Code (sesión nueva) y escribe:       /semana
   Claude te guiará para conectar Google Flow (con tu personaje) y tus redes.""")
    if salida:
        print("\nQuedan puntos pendientes (lista de arriba). /semana te ayudará a resolverlos.")
    if not a.si:
        for carpeta in ("stickman", "reddit", "fondos"):
            ruta = base / "referencias" / carpeta
            if ruta.is_dir() and preguntar(f"¿Abrir la carpeta {carpeta}? (s/n)", "s", False).lower().startswith("s"):
                os.startfile(ruta)
    return 0 if salida in (0, 2) else salida


if __name__ == "__main__":
    sys.exit(main())
