"""Edita el video en este equipo.
  python editar.py --raiz R --titulo T
      archivos/T/para_editar/T_escena_NN.mp4: sin silencios, 1080x1920, -14 LUFS, con subtítulos
      montajes/T.mp4: las escenas unidas
Necesita _trabajo/T/guion.txt con una línea de narración por escena."""
import argparse
import difflib
import json
import shutil
import subprocess
import sys
import unicodedata
from pathlib import Path

import numpy as np

from comun import duracion, escenas, exportar, nombre_seguro, run

FPS = 30


def transcribir(modelo, video):
    # Audio decodificado con ffmpeg: pasarle la ruta a faster-whisper falla con versiones nuevas de PyAV.
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    segs, _ = modelo.transcribe(np.frombuffer(pcm, np.float32), language="es", word_timestamps=True, beam_size=5)
    return [(w.word.strip(), w.start, w.end) for s in segs for w in s.words]


def tramos(oidas, total, margen, pausa):
    """Partes que se conservan, según dónde hay voz. El volumen no sirve: Flow pone sonido ambiente."""
    if not oidas:
        return [(0.0, total)]
    partes = [[max(0.0, oidas[0][1] - margen), oidas[0][2]]]
    for _, ini, fin in oidas[1:]:
        if ini - partes[-1][1] > max(pausa, 2 * margen):
            partes[-1][1] += margen
            partes.append([ini - margen, fin])
        else:
            partes[-1][1] = max(partes[-1][1], fin)
    partes[-1][1] = min(total, partes[-1][1] + margen)
    return [(a, b) for a, b in partes]


def norm(w):
    return "".join(c for c in unicodedata.normalize("NFD", w.lower()) if c.isalnum())


def alinear(guion, oidas):
    """Texto exacto del guion con los tiempos de lo que se oye. Devuelve también la coincidencia."""
    sm = difflib.SequenceMatcher(None, [norm(w) for w in guion], [norm(w[0]) for w in oidas], autojunk=False)
    t = [None] * len(guion)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                t[i1 + k] = (oidas[j1 + k][1], oidas[j1 + k][2])
        elif tag == "replace":
            ini, paso = oidas[j1][1], (oidas[j2 - 1][2] - oidas[j1][1]) / (i2 - i1)
            for k in range(i2 - i1):
                t[i1 + k] = (ini + k * paso, ini + (k + 1) * paso)
    for i in range(len(guion)):
        if t[i] is None:
            previo = t[i - 1][1] if i else 0.0
            t[i] = (previo, previo + 0.2)
    iguales = sum(b.size for b in sm.get_matching_blocks()) / max(1, len(guion))
    return [(w, *t[i]) for i, w in enumerate(guion)], iguales


def hora(t):
    h, r = divmod(max(0.0, t), 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def escribir_ass(palabras, destino):
    cab = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n\n[V4+ Styles]\n"
           "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, "
           "Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, "
           "MarginR, MarginV, Encoding\n"
           "Style: S,Anton,196,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,3,6,5,40,40,0,1\n\n"
           "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    eventos = []
    # Una palabra a la vez, con su puntuación, abajo del todo.
    for n, (w, ini, fin) in enumerate(palabras):
        tope = fin + 0.3
        if n + 1 < len(palabras):
            tope = min(tope, palabras[n + 1][1])
        eventos.append(f"Dialogue: 0,{hora(ini)},{hora(tope)},S,,0,0,0,,{{\\pos(540,1790)}}{w.upper()}")
    destino.write_text(cab + "\n".join(eventos) + "\n", encoding="utf-8-sig")

def recortar(video, partes, destino):
    filtros, pares = [], ""
    for i, (a, b) in enumerate(partes):
        filtros.append(f"[0:v]trim={a:.3f}:{b:.3f},setpts=PTS-STARTPTS[v{i}];"
                       f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS[a{i}]")
        pares += f"[v{i}][a{i}]"
    filtros.append(f"{pares}concat=n={len(partes)}:v=1:a=1[vc][a]")
    filtros.append(f"[vc]fps={FPS},scale=1080:1920:force_original_aspect_ratio=increase:flags=lanczos,"
                   "crop=1080:1920,setsar=1,format=yuv420p[v]")
    return exportar(destino, "-i", str(video), "-filter_complex", ";".join(filtros), "-map", "[v]", "-map", "[a]",
                    "-c:v", "libx264", "-crf", "16", "-c:a", "pcm_s16le")


def terminar(video, destino, ass=None):
    """Normaliza a -14 LUFS (dos pasadas) y quema subtítulos si los hay."""
    base = "loudnorm=I=-14:TP=-1.5:LRA=11"
    log = run("ffmpeg", "-hide_banner", "-i", str(video), "-vn", "-af", base + ":print_format=json", "-f", "null", "-").stderr
    m = json.loads(log[log.rindex("{"):log.rindex("}") + 1])
    af = (f"{base}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
          f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
    # El filtro ass se lanza desde la carpeta del .ass: las rutas de Windows rompen el filtro.
    video_args = ["-vf", f"ass={ass.name}:fontsdir=."] if ass else []
    return exportar(destino, "-i", str(Path(video).resolve()), *video_args, "-af", af, "-c:v", "libx264", "-crf", "18",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
                    cwd=ass.parent if ass else None)


def preparar(raiz, titulo, margen, pausa):
    from faster_whisper import WhisperModel

    origen = raiz / "archivos" / titulo
    trabajo = raiz / "_trabajo" / titulo
    trabajo.mkdir(parents=True, exist_ok=True)
    clips = escenas(origen, titulo)
    guion_txt = trabajo / "guion.txt"
    if not guion_txt.exists():
        sys.exit(f"Falta {guion_txt} (una línea de narración por escena).")
    lineas = [l.split() for l in guion_txt.read_text(encoding="utf-8-sig").splitlines() if l.strip()]
    if len(lineas) != len(clips):
        sys.exit(f"El guion tiene {len(lineas)} líneas y hay {len(clips)} clips.")

    modelo = WhisperModel("small", device="cpu", compute_type="int8")
    salidas, avisos = [], []
    for n, (clip, guion) in enumerate(zip(clips, lineas), 1):
        oidas = transcribir(modelo, clip)
        iguales = alinear(guion, oidas)[1] if oidas else 0.0
        if iguales < 0.8:
            avisos.append(f"Escena {n}: la voz coincide {iguales:.0%} con el guion. Escúchala antes de seguir. "
                          f"Se oye: {' '.join(w[0] for w in oidas)}")
        temporal = trabajo / f"recorte_{n:02d}.mov"
        recortar(clip, tramos(oidas, duracion(clip), margen, pausa), temporal)
        ass = trabajo / f"escena_{n:02d}.ass"
        shutil.copy(Path(__file__).parent / "fuentes" / "Anton-Regular.ttf", trabajo)
        escribir_ass(alinear(guion, transcribir(modelo, temporal))[0], ass)
        salida = terminar(temporal, origen / "para_editar" / clip.name, ass)
        temporal.unlink()
        salidas.append(salida)
        print(f"Escena {n}: {duracion(clip):.2f} s -> {duracion(salida):.2f} s  (voz/guion {iguales:.0%})")

    for a in avisos:
        print("AVISO:", a)
    print("Clips listos, en orden, en:", origen / "para_editar")
    return salidas


def montar(raiz, titulo, salidas):
    args, pares = [], ""
    for i, p in enumerate(salidas):
        args += ["-i", str(p)]
        pares += f"[{i}:v][{i}:a]"
    final = exportar(raiz / "montajes" / f"{titulo}.mp4", *args, "-filter_complex",
                     f"{pares}concat=n={len(salidas)}:v=1:a=1[v][a]", "-map", "[v]", "-map", "[a]",
                     "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                     "-movflags", "+faststart")
    print("Final:", final, f"{duracion(final):.2f} s")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raiz", required=True)
    ap.add_argument("--titulo", required=True)
    ap.add_argument("--margen", type=float, default=0.4, help="Segundos que se dejan alrededor de la voz")
    ap.add_argument("--pausa", type=float, default=1.0, help="Pausa interna mínima que se recorta")
    a = ap.parse_args()
    raiz, titulo = Path(a.raiz).resolve(), nombre_seguro(a.titulo)
    montar(raiz, titulo, preparar(raiz, titulo, a.margen, a.pausa))


if __name__ == "__main__":
    main()
