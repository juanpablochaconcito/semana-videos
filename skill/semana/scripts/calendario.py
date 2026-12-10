"""Excel de publicacion y plan semanal.
  python calendario.py crear --base B [--redes youtube,facebook] [--forzar]
  python calendario.py redes --base B --redes youtube,tiktok
  python calendario.py semana --base B [--lunes AAAA-MM-DD]     plan con fechas y horas de cada red
  python calendario.py creditos --base B --disponibles 50       que videos animados caben hoy
  python calendario.py confirmar --base B                       tras revisar las horas en el Excel
El usuario edita calendario_publicacion.xlsx y confirma su horario; sin confirmarlo no hay plan."""
import argparse
import datetime as dt
import json
import shutil
import sys
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

NOMBRE = "calendario_publicacion.xlsx"
REDES = ["YouTube", "Facebook", "TikTok", "Instagram"]
DIAS = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado", "Domingo"]
COLUMNAS = ["Orden", "Día", "Contenido", "Formato", "Clips Flow"] + REDES


def filas():
    """Calendario inicial. Vacio en una red = ahi no se publica."""
    out = []

    def f(dia, contenido, formato, clips, yt="", fb="", tt="", ig=""):
        out.append([len(out) + 1, dia, contenido, formato, clips, yt, fb, tt, ig])

    partes = [("11:30", "11:45", "12:00"), ("12:00", "12:15", "12:30"),
              ("12:30", "12:45", "13:00"), ("13:00", "13:15", "13:30")]
    for dia in DIAS[:6]:
        if DIAS.index(dia) % 2 == 0:  # lunes, miercoles, viernes
            f(dia, "animado A", "short", 3, "11:30", "11:30", "11:45", "12:00")
            f(dia, "historia completa anterior", "largo", 0, "", "14:00")
            f(dia, "animado B", "short", 2 if dia == "Lunes" else 3, "16:30", "16:30", "16:45", "17:00")
        else:
            for n, (yt, tt, ig) in enumerate(partes, 1):
                f(dia, f"reddit parte {n}", "short", 0, yt, yt, tt, ig)
            f(dia, "historia completa", "largo", 0, "14:00")
    f("Domingo", "especial", "short", 5, "11:30", "11:30", "11:45", "12:00")
    return out


def ruta(base):
    return Path(base) / NOMBRE


def estilo(hoja, anchos):
    for celda in hoja[1]:
        celda.font = Font(bold=True, color="FFFFFF")
        celda.fill = PatternFill("solid", fgColor="1F4E78")
        celda.alignment = Alignment(horizontal="center")
    for letra, ancho in anchos.items():
        hoja.column_dimensions[letra].width = ancho
    hoja.freeze_panes = "A2"


def activas_de(texto):
    pedidas = [r.strip().lower() for r in texto.split(",") if r.strip()]
    alias = {"yt": "youtube", "fb": "facebook", "tt": "tiktok", "ig": "instagram"}
    pedidas = [alias.get(r, r) for r in pedidas]
    malas = [r for r in pedidas if r not in [x.lower() for x in REDES]]
    if malas or not pedidas:
        sys.exit(f"Redes no validas: {', '.join(malas) or '(ninguna)'}. Usa youtube, facebook, tiktok, instagram.")
    return pedidas


def crear(base, redes, forzar):
    destino = ruta(base)
    if destino.exists():
        if not forzar:
            print(f"Ya existe, no se toca: {destino}")
            return
        copia = destino.with_name(f"{destino.stem}_{dt.datetime.now():%Y%m%d_%H%M%S}.xlsx")
        shutil.copy2(destino, copia)
        print(f"Copia del anterior: {copia}")
    activas = activas_de(redes)
    libro = Workbook()

    h = libro.active
    h.title = "Horarios"
    h.append(COLUMNAS)
    for fila in filas():
        h.append(fila)
    estilo(h, {"A": 8, "B": 12, "C": 28, "D": 9, "E": 11, "F": 11, "G": 11, "H": 11, "I": 11})
    for fila in h.iter_rows(min_row=2):
        for celda in fila[5:]:
            celda.number_format = "@"  # las horas se guardan como texto HH:MM
            celda.alignment = Alignment(horizontal="center")

    r = libro.create_sheet("Redes")
    r.append(["Red", "Publicar (Sí/No)", "Nombre del canal o página"])
    for red in REDES:
        r.append([red, "Sí" if red.lower() in activas else "No", ""])
    estilo(r, {"A": 14, "B": 18, "C": 36})
    validar = DataValidation(type="list", formula1='"Sí,No"')
    r.add_data_validation(validar)
    validar.add("B2:B5")

    a = libro.create_sheet("Ajustes")
    for fila in (["Ajuste", "Valor"], ["Día de guiones", "Domingo"], ["Créditos Flow diarios", 50],
                 ["Créditos por clip", 10], ["Zona horaria", "UTC-5"], ["Horario confirmado", "No"]):
        a.append(fila)
    estilo(a, {"A": 26, "B": 18})
    dias = DataValidation(type="list", formula1='"' + ",".join(DIAS) + '"')
    a.add_data_validation(dias)
    dias.add("B2")

    g = libro.create_sheet("Cómo usar")
    for texto in ("Cómo usar este archivo",
                  "1. Hoja Redes: pon Sí en las redes donde quieres publicar y el nombre de tu canal o página.",
                  "2. Hoja Horarios: cambia las horas (formato 24 h, HH:MM). Deja una celda vacía para no publicar ahí.",
                  "3. La columna Orden decide qué se produce primero cuando hay créditos limitados.",
                  "4. Hoja Ajustes: día en que se escriben todos los guiones de la semana y créditos de Flow.",
                  "5. Guarda y cierra el archivo. Confirma tu horario en el instalador o pídeselo a /semana."):
        g.append([texto])
    g.column_dimensions["A"].width = 100
    g["A1"].font = Font(bold=True, size=14)

    destino.parent.mkdir(parents=True, exist_ok=True)
    libro.save(destino)
    print(f"Creado: {destino} (redes activas: {', '.join(activas)})")


def hora(valor, donde):
    """Acepta '11:30' o una celda de hora de Excel; devuelve HH:MM o '' si esta vacia."""
    if valor is None or str(valor).strip() == "":
        return ""
    if isinstance(valor, (dt.time, dt.datetime)):
        return f"{valor.hour:02d}:{valor.minute:02d}"
    if isinstance(valor, float) and 0 <= valor < 1:
        minutos = round(valor * 24 * 60)
        return f"{minutos // 60:02d}:{minutos % 60:02d}"
    try:
        h, m = str(valor).strip().split(":")[:2]
        h, m = int(h), int(m)
        if 0 <= h < 24 and 0 <= m < 60:
            return f"{h:02d}:{m:02d}"
    except ValueError:
        pass
    raise SystemExit(f"Hora no válida en {donde}: {valor!r}. Usa HH:MM, por ejemplo 16:30.")


def leer(base):
    origen = ruta(base)
    if not origen.exists():
        sys.exit(f"No existe {origen}. Ejecuta: calendario.py crear --base \"{base}\"")
    libro = load_workbook(origen, data_only=True)
    redes = {}
    for red, publicar, nombre in libro["Redes"].iter_rows(min_row=2, max_col=3, values_only=True):
        if red in REDES:
            redes[red] = {"activa": str(publicar or "").strip().lower().startswith("s"), "cuenta": nombre or ""}
    ajustes = {k: v for k, v in libro["Ajustes"].iter_rows(min_row=2, max_col=2, values_only=True) if k}
    hoja = libro["Horarios"]
    titulos = [c.value for c in hoja[1]]
    faltan = [c for c in COLUMNAS if c not in titulos]
    if faltan:
        sys.exit(f"A la hoja Horarios le faltan columnas: {', '.join(faltan)}")
    horarios = []
    for n, valores in enumerate(hoja.iter_rows(min_row=2, values_only=True), 2):
        fila = dict(zip(titulos, valores))
        if not fila.get("Contenido"):
            continue
        if fila.get("Día") not in DIAS:
            sys.exit(f"Fila {n}: día no válido {fila.get('Día')!r}.")
        for red in REDES:
            fila[red] = hora(fila.get(red), f"fila {n}, {red}")
        horarios.append(fila)
    ocupadas = {}
    for fila in horarios:
        for red in REDES:
            if fila[red] and redes.get(red, {}).get("activa"):
                clave = (red, fila["Día"], fila[red])
                if clave in ocupadas:
                    sys.exit(f"{red}, {fila['Día']} {fila[red]}: dos videos a la misma hora "
                             f"({ocupadas[clave]} y {fila['Contenido']}).")
                ocupadas[clave] = fila["Contenido"]
    return {"redes": redes, "ajustes": ajustes, "horarios": horarios}


def confirmar(base):
    """Valida el Excel y marca el horario como definido por el usuario."""
    datos = leer(base)
    activas = [r for r, v in datos["redes"].items() if v["activa"]]
    if not activas:
        sys.exit("No hay ninguna red activa. Pon Sí en la hoja Redes.")
    vacias = [r for r in activas if not any(f[r] for f in datos["horarios"])]
    if vacias:
        sys.exit(f"Sin ninguna hora de publicación: {', '.join(vacias)}.")
    libro = load_workbook(ruta(base))
    hoja = libro["Ajustes"]
    for fila in hoja.iter_rows(min_row=2):
        if fila[0].value == "Horario confirmado":
            fila[1].value = "Sí"
            break
    else:
        hoja.append(["Horario confirmado", "Sí"])
    try:
        libro.save(ruta(base))
    except PermissionError:
        sys.exit("Cierra el Excel y repite.")
    for red in activas:
        horas = sorted({f[red] for f in datos["horarios"] if f[red]})
        print(f"{red}: {', '.join(horas)}")
    print("Horario confirmado.")


def exigir_confirmado(datos):
    if not str(datos["ajustes"].get("Horario confirmado", "")).strip().lower().startswith("s"):
        sys.exit("El horario aún no está confirmado. Revisa las horas en el Excel, ciérralo y ejecuta: "
                 "calendario.py confirmar --base <carpeta>")


def semana(base, lunes):
    datos = leer(base)
    exigir_confirmado(datos)
    publicaciones = []
    for fila in datos["horarios"]:
        fecha = lunes + dt.timedelta(days=DIAS.index(fila["Día"]))
        for red in REDES:
            if fila[red] and datos["redes"].get(red, {}).get("activa"):
                publicaciones.append({"fecha": fecha.isoformat(), "hora": fila[red], "red": red,
                                      "dia": fila["Día"], "contenido": fila["Contenido"],
                                      "formato": fila["Formato"], "orden": fila["Orden"]})
    publicaciones.sort(key=lambda p: (p["fecha"], p["hora"], p["red"]))
    plan = {"lunes": lunes.isoformat(), "dia_de_guiones": datos["ajustes"].get("Día de guiones", "Domingo"),
            "guiones_el": (lunes - dt.timedelta(days=7 - DIAS.index(datos["ajustes"].get("Día de guiones", "Domingo")))).isoformat(),
            "redes": {r: v["cuenta"] for r, v in datos["redes"].items() if v["activa"]},
            "publicaciones": publicaciones}
    destino = Path(base) / "semana" / f"plan_{lunes.isoformat()}.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    return plan, destino


def reparto(base, disponibles):
    """Videos animados que caben con los creditos de hoy, en el orden del calendario.
    Si sobran clips despues de cubrir la semana, se adelantan los de las siguientes."""
    datos = leer(base)
    exigir_confirmado(datos)
    costo = int(datos["ajustes"].get("Créditos por clip", 10))
    cola = [f for f in sorted(datos["horarios"], key=lambda f: f["Orden"])
            if (f["Clips Flow"] or 0) > 0 and f["Contenido"] != "especial"
            and any(f[r] and datos["redes"].get(r, {}).get("activa") for r in REDES)]
    clips = disponibles // costo
    elegidos, semana_n, quedan = [], 1, clips
    while cola and quedan and semana_n <= 4:
        for fila in cola:
            necesita = int(fila["Clips Flow"])
            hechos = min(necesita, quedan)
            if not hechos:
                break
            elegidos.append({"semana": semana_n, "dia": fila["Día"], "contenido": fila["Contenido"],
                             "clips_hoy": hechos, "clips_total": necesita, "completo": hechos == necesita})
            quedan -= hechos
        semana_n += 1
    return {"creditos": disponibles, "costo_por_clip": costo, "clips_posibles": clips,
            "creditos_sobrantes": disponibles - clips * costo, "producir_en_orden": elegidos}


def proximo_lunes():
    hoy = dt.date.today()
    return hoy + dt.timedelta(days=(7 - hoy.weekday()) % 7 or 7)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("accion", choices=["crear", "redes", "semana", "creditos", "confirmar"])
    ap.add_argument("--base", required=True)
    ap.add_argument("--redes", default="youtube,facebook")
    ap.add_argument("--lunes")
    ap.add_argument("--disponibles", type=int)
    ap.add_argument("--forzar", action="store_true")
    a = ap.parse_args()
    base = Path(a.base).resolve()

    if a.accion == "crear":
        crear(base, a.redes, a.forzar)
    elif a.accion == "confirmar":
        confirmar(base)
    elif a.accion == "redes":
        activas = activas_de(a.redes)
        leer(base)
        libro = load_workbook(ruta(base))
        for fila in libro["Redes"].iter_rows(min_row=2):
            if fila[0].value in REDES:
                fila[1].value = "Sí" if fila[0].value.lower() in activas else "No"
        try:
            libro.save(ruta(base))
        except PermissionError:
            sys.exit("Cierra el Excel y repite.")
        print("Redes activas:", ", ".join(activas))
    elif a.accion == "semana":
        lunes = dt.date.fromisoformat(a.lunes) if a.lunes else proximo_lunes()
        if lunes.weekday():
            sys.exit(f"{lunes} no es lunes.")
        plan, destino = semana(base, lunes)
        for p in plan["publicaciones"]:
            print(f"{p['fecha']} {p['hora']}  {p['red']:<9} {p['contenido']}")
        print(f"\nGuiones el {plan['guiones_el']}. {len(plan['publicaciones'])} publicaciones. Guardado: {destino}")
    else:
        if a.disponibles is None or a.disponibles < 0:
            sys.exit("Indica --disponibles con los créditos que muestra Flow.")
        print(json.dumps(reparto(base, a.disponibles), ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
