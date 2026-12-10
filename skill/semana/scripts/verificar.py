"""Verificación del equipo y del canal antes de producir.
  python verificar.py --raiz R [--sin-referencias]
Salida 0 = todo listo, 2 = falta algo. Flow se comprueba en el navegador (ver SKILL.md)."""
import argparse
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

from comun import CARPETAS, VIDEO, ejemplos, sondear

AQUI = Path(__file__).resolve().parent
SKILL = ["SKILL.md", "referencia/flow.md", "scripts/fuentes/Anton-Regular.ttf"] + [
    f"scripts/{n}" for n in ("instalar.ps1", "comun.py", "preparar.py", "verificar.py", "archivos.py",
                             "analizar.py", "editar.py", "miniatura.py",
                             "publicar.py", "revisar.py", "calendario.py", "organizar.py")]
faltas = []


def ok(texto):
    print(f"[ OK  ] {texto}")


def aviso(texto):
    print(f"[AVISO] {texto}")


def falta(texto, arreglo):
    faltas.append(texto)
    print(f"[FALTA] {texto}\n        -> {arreglo}")


def dependencias():
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(AQUI / "instalar.ps1")],
                       capture_output=True, text=True, errors="replace")
    if r.returncode == 0:
        ok("Dependencias (Python, ffmpeg, paquetes, modelo de voz, fuente)")
    else:
        lista = ", ".join(l.split("]")[1].strip() for l in r.stdout.splitlines() if l.startswith("[FALTA]"))
        falta(f"Dependencias: {lista or 'no se pudieron revisar'}", "ejecuta instalar.ps1 -Instalar")


def archivos_de_la_skill():
    perdidos = [n for n in SKILL if not (AQUI.parent / n).is_file()]
    if perdidos:
        falta(f"Archivos de la skill: {', '.join(perdidos)}", "vuelve a descomprimir el zip de la skill")
    else:
        ok("Archivos de la skill completos")


def carpetas(raiz):
    for nombre in CARPETAS:
        carpeta = raiz / nombre
        if not carpeta.is_dir():
            falta(f"Carpeta {nombre}", f'ejecuta preparar.py --raiz "{raiz}"')
            continue
        try:
            with tempfile.TemporaryFile(dir=carpeta):
                pass
            ok(f"Carpeta {nombre}")
        except OSError as e:
            falta(f"Carpeta {nombre} sin permiso de escritura ({e})", "revisa permisos o elige otra raíz")

    for nombre in ("config.json", "estado.json", "registro_creditos.csv"):
        archivo = raiz / nombre
        try:
            texto = archivo.read_text(encoding="utf-8-sig")
            if nombre.endswith(".json"):
                json.loads(texto)
            ok(nombre)
        except OSError:
            falta(nombre, f'ejecuta preparar.py --raiz "{raiz}"')
        except ValueError:
            falta(f"{nombre} está dañado", "enséñaselo al usuario antes de corregirlo o reemplazarlo")

    libres = shutil.disk_usage(raiz if raiz.exists() else raiz.anchor).free / 1024 ** 3
    if libres < 2:
        falta(f"Espacio en disco: {libres:.1f} GB libres", "libera al menos 2 GB")
    else:
        ok(f"Espacio en disco: {libres:.0f} GB libres")


def referencias(raiz, sin_referencias):
    carpeta = ejemplos(raiz)
    videos = sorted(p for p in carpeta.iterdir() if p.suffix.lower() in VIDEO) if carpeta.is_dir() else []
    if not videos:
        if sin_referencias:
            aviso("Sin videos guía (el usuario decidió seguir así)")
        else:
            falta("No hay videos guía", f"el usuario debe copiar sus videos en: {carpeta}")
        return
    if not shutil.which("ffprobe"):
        falta("No se pueden revisar los videos guía sin ffprobe", "instala las dependencias")
        return

    sin_analizar = []
    for v in videos:
        info = sondear(v)
        if not info:
            falta(f"Video guía dañado o incompleto: {v.name}", "pide al usuario que lo vuelva a copiar")
            continue
        s = next(s for s in info["streams"] if s["codec_type"] == "video")
        ok(f"Video guía: {v.name} ({s['width']}x{s['height']}, {float(info['format']['duration']):.0f} s)")
        if s["width"] > s["height"]:
            aviso(f"{v.name} es horizontal; los shorts se hacen en vertical 9:16")
        if not (raiz / "_trabajo" / "_ejemplos" / v.stem / "tecnico.md").exists():
            sin_analizar.append(v.name)
    if sin_analizar:
        falta(f"Videos guía sin analizar: {', '.join(sin_analizar)}", f'analizar.py ejemplos --raiz "{raiz}"')

    guia = carpeta / "guia_de_estilo.md"
    # En Windows un video copiado conserva su fecha original: cuenta también cuándo llegó a la carpeta.
    ultimo = max(max(v.stat().st_mtime, v.stat().st_ctime) for v in videos)
    if not guia.exists():
        falta("Falta la guía de estilo", f"mira las hojas de contacto y escribe {guia}")
    elif guia.stat().st_mtime < ultimo:
        falta("La guía de estilo es anterior a algún video guía", "analiza los videos nuevos y actualízala")
    elif "BLOQUE FIJO" not in guia.read_text(encoding="utf-8-sig").upper():
        falta("La guía de estilo no tiene BLOQUE FIJO", "añádelo al final de guia_de_estilo.md")
    else:
        ok("Guía de estilo al día")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raiz", required=True)
    ap.add_argument("--sin-referencias", action="store_true",
                    help="Solo si el usuario dice expresamente que no tiene videos guía")
    a = ap.parse_args()
    raiz = Path(a.raiz).resolve()

    dependencias()
    archivos_de_la_skill()
    carpetas(raiz)
    referencias(raiz, a.sin_referencias)

    if faltas:
        print(f"\nPendientes: {len(faltas)}. No empieces a producir.")
        raise SystemExit(2)
    print("\nEquipo y carpetas listos. Falta confirmar Flow en el navegador.")


if __name__ == "__main__":
    main()
