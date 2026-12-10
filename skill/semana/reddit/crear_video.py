"""Crea videos de historias de Reddit sobre un fondo de parkour, 100 % en local.

Uso:
    python crear_video.py            (video largo y todas las partes cortas)
    python crear_video.py largo
    python crear_video.py corto

Guion: "guiones/historia.txt". La primera linea es el titulo y una linea
con --- separa las partes. El largo junta todas; cada parte es un video corto.

Fondo: un video al azar de <base>/referencias/fondos, vertical para shorts y horizontal para el largo.
Voz: la primera linea del guion puede ser "voz: hombre" o "voz: mujer".
"""
import argparse
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

RAIZ = Path(__file__).resolve().parent
# En la estructura de /semana este archivo vive en <base>/trabajo/reddit
BASE = RAIZ.parent.parent if RAIZ.parent.name == "trabajo" else None
FONDOS = BASE / "referencias" / "fondos" if BASE else RAIZ / "videos base"
EXTENSIONES = {".mp4", ".mov", ".mkv", ".webm", ".avi"}
FORMATOS = {
    # carpeta, ancho, alto, tamano de subtitulo, palabras por subtitulo
    "corto": ("shorts", 1080, 1920, 135, 3),
    "largo": ("largos", 1920, 1080, 105, 4),
}
DESENFOQUE = 4  # sube el numero para difuminar mas el fondo
OPACIDAD = 0.15 # capa negra sobre el fondo (0 = nada, 1 = negro)
VOCES = {"hombre": "es_ES-davefx-medium.onnx", "mujer": "es_AR-daniela-high.onnx"}
AMARILLO = r"{\c&H00FFFF&}"
BLANCO = r"{\c&HFFFFFF&}"
BRILLO = 0.06  # sube la luz sin tocar el color (0 = original)
VOLUMEN_MUSICA = 0.12  # respecto a la voz
MUSICAS = {"tension", "triste"}
VELOCIDAD = 0.85  # menor que 1 = voz mas rapida


def ejecutar(cmd, **kw):
    subprocess.run(cmd, check=True, **kw)


def duracion(archivo):
    r = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "csv=p=0", str(archivo)],
        check=True, capture_output=True, text=True)
    return float(r.stdout.strip())


def trocear(texto, max_palabras):
    """Divide en frases y luego en grupos cortos. Devuelve (grupo, fin_de_frase)."""
    trozos = []
    for frase in re.split(r"(?<=[.!?…])\s+", " ".join(texto.split())):
        partes = [p for p in re.split(r"(?<=[,;:])\s+", frase) if p]
        grupos = []
        for parte in partes:
            palabras = parte.split()
            n = -(-len(palabras) // max_palabras)  # grupos de tamano parejo
            tam = -(-len(palabras) // n)
            grupos += [" ".join(palabras[i:i + tam])
                       for i in range(0, len(palabras), tam)]
        trozos += [(g, i == len(grupos) - 1) for i, g in enumerate(grupos)]
    return trozos


def frases(texto):
    return [f for f in re.split(r"(?<=[.!?…])\s+", " ".join(texto.split())) if f]


def voz_piper(modelo, textos, destinos):
    try:
        from piper_tts import PiperVoice, SynthesisConfig
    except ImportError:  # versiones antiguas del paquete
        from piper import PiperVoice, SynthesisConfig
    voz = PiperVoice.load(str(modelo))
    for texto, destino in zip(textos, destinos):
        with wave.open(str(destino), "wb") as w:
            voz.synthesize_wav(texto, w, syn_config=SynthesisConfig(length_scale=VELOCIDAD))


def voz_windows(textos, destinos, tmp):
    datos = tmp / "voz.json"
    datos.write_text(json.dumps(
        [{"t": t, "f": str(d)} for t, d in zip(textos, destinos)]), encoding="utf-8")
    guion = tmp / "voz.ps1"
    guion.write_text(
        "param($datos)\n"
        "Add-Type -AssemblyName System.Speech\n"
        "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer\n"
        "$s.SelectVoice('Microsoft Sabina Desktop')\n"
        "$s.Rate = 2\n"
        "$lista = Get-Content -Raw -Encoding UTF8 $datos | ConvertFrom-Json\n"
        "foreach ($x in $lista) { $s.SetOutputToWaveFile($x.f); $s.Speak($x.t) }\n"
        "$s.Dispose()\n", encoding="utf-8-sig")
    ejecutar(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
              "-File", str(guion), str(datos)])


def narrar(textos, tmp, genero):
    """Genera un wav por frase."""
    destinos = [tmp / f"frase{i:04}.wav" for i in range(len(textos))]
    modelo = RAIZ / "voces" / VOCES[genero]
    if modelo.is_file():
        print(f"Voz: Piper ({modelo.name})")
        voz_piper(modelo, textos, destinos)
    else:
        print("Voz: Windows (Sabina, es-MX)")
        voz_windows(textos, destinos, tmp)
    return destinos


def recortar_silencio(origen, destino):
    filtro = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
              "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
              "apad=pad_dur=0.25")
    ejecutar(["ffmpeg", "-v", "error", "-y", "-i", str(origen), "-af", filtro,
              "-ar", "44100", "-ac", "1", str(destino)])


def marca(s):
    cs = round(s * 100)
    return f"{cs // 360000}:{cs // 6000 % 60:02}:{cs // 100 % 60:02}.{cs % 100:02}"


def limpio(texto):
    return texto.replace("\\", "").replace("{", "(").replace("}", ")")


def es_vertical(video):
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                        "stream=width,height", "-of", "csv=p=0", str(video)],
                       check=True, capture_output=True, text=True)
    ancho, alto = map(int, r.stdout.strip().split(",")[:2])
    return alto > ancho


def buscar_fondo(vertical):
    videos = sorted(p for p in FONDOS.glob("*")
                    if p.suffix.lower() in EXTENSIONES)
    if not videos:
        sys.exit(f'Pon un video de fondo con licencia en "{FONDOS}"')
    # Prefiere la orientacion del formato para no recortar de mas
    iguales = [v for v in videos if es_vertical(v) == vertical]
    return random.choice(iguales or videos)


def crear_musica(estilo, destino):
    """Musica original hecha en el equipo: no tiene derechos de terceros."""
    import numpy as np
    sr = 44100
    if estilo == "triste":
        acordes, paso = [(57, 60, 64), (53, 57, 60), (48, 52, 55), (55, 59, 62)], 4.0
    else:  # tension
        acordes, paso = [(50, 53, 57), (46, 50, 53), (43, 46, 50), (45, 49, 52)], 4.0

    def hz(n):
        return 440 * 2 ** ((n - 69) / 12)

    pista = np.zeros(int(sr * paso * len(acordes)))
    for i, acorde in enumerate(acordes):
        t = np.arange(int(sr * paso)) / sr
        envolvente = np.minimum(1, np.minimum(t / 0.8, (paso - t) / 0.8))
        bloque = sum(np.sin(2 * np.pi * hz(n) * t) + 0.5 * np.sin(2 * np.pi * hz(n) * 1.003 * t)
                     for n in acorde) / 4.5
        bloque += 0.35 * np.sin(2 * np.pi * hz(acorde[0] - 12) * t)
        bloque *= envolvente
        # Notas sueltas tipo piano sobre el acorde
        for k, n in enumerate([acorde[0], acorde[1], acorde[2], acorde[1]]):
            ini = int(k * sr)
            tn = t[:len(t) - ini]
            nota = np.sin(2 * np.pi * hz(n + 12) * tn) * np.exp(-3 * tn) * np.minimum(1, tn / 0.01)
            bloque[ini:] += 0.45 * nota * np.minimum(1, (tn[-1] - tn) / 0.1)
        a = int(i * paso * sr)
        pista[a:a + len(bloque)] = bloque
    pista = (pista / np.abs(pista).max() * 0.7 * 32767).astype("<i2")
    with wave.open(str(destino), "wb") as w:
        w.setparams((1, 2, sr, 0, "NONE", ""))
        w.writeframes(pista.tobytes())


def buscar_musica(estilo, tmp):
    """Usa musica/<estilo>.* si existe; si no, la genera."""
    propias = sorted(p for p in (RAIZ / "musica").glob(f"{estilo}.*")
                     if p.suffix.lower() in {".mp3", ".wav", ".m4a", ".ogg"})
    if propias:
        return propias[0]
    crear_musica(estilo, tmp / "musica.wav")
    return tmp / "musica.wav"


def renderizar(formato, textos, fondo, final, genero, estilo):
    """textos[0] es la tarjeta de titulo; el resto, frases con subtitulos."""
    _, ancho, alto, letra, max_palabras = FORMATOS[formato]
    tmp = Path(tempfile.mkdtemp(prefix="reddit_"))
    try:
        crudos = narrar(textos, tmp, genero)
        audios = []
        for i, crudo in enumerate(crudos):
            audios.append(tmp / f"limpio{i:04}.wav")
            recortar_silencio(crudo, audios[-1])

        eventos, t = [], 0.0
        with wave.open(str(tmp / "voz.wav"), "wb") as salida_voz:
            for i, (texto, audio) in enumerate(zip(textos, audios)):
                with wave.open(str(audio), "rb") as w:
                    if i == 0:
                        salida_voz.setparams(w.getparams())
                    cuadros = w.readframes(w.getnframes())
                    dur = w.getnframes() / w.getframerate()
                salida_voz.writeframes(cuadros)
                if i == 0:
                    eventos.append((t, t + dur, "Titulo", limpio(texto)))
                else:
                    # El tiempo de cada palabra es proporcional a sus letras,
                    # con un extra donde la voz hace pausa
                    grupos = [g.split() for g, _ in trocear(texto, max_palabras)]
                    def peso(p):
                        return len(p) + 1 + (4 if p[-1] in ",;:" else 0)
                    total = sum(peso(p) for g in grupos for p in g)
                    inicio = t
                    for g in grupos:
                        for k, palabra in enumerate(g):
                            fin = inicio + (dur - 0.25) * peso(palabra) / total
                            linea = " ".join(
                                AMARILLO + limpio(p) + BLANCO if j == k else limpio(p)
                                for j, p in enumerate(g))
                            eventos.append((inicio, fin, "Sub", linea))
                            inicio = fin
                t += dur

        margen = int(ancho * 0.08)
        ass = (
            "[Script Info]\nScriptType: v4.00+\n"
            f"PlayResX: {ancho}\nPlayResY: {alto}\nWrapStyle: 0\n\n"
            "[V4+ Styles]\n"
            "Format: Name,Fontname,Fontsize,PrimaryColour,SecondaryColour,OutlineColour,"
            "BackColour,Bold,Italic,Underline,StrikeOut,ScaleX,ScaleY,Spacing,Angle,"
            "BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV,Encoding\n"
            f"Style: Sub,Arial Black,{letra},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,"
            f"-1,0,0,0,100,100,0,0,1,9,4,5,{margen},{margen},0,1\n"
            f"Style: Titulo,Arial,{int(letra * 0.75)},&H00111111,&H00111111,&H00FFFFFF,"
            f"&H00FFFFFF,-1,0,0,0,100,100,0,0,3,28,0,5,{margen * 2},{margen * 2},0,1\n\n"
            "[Events]\n"
            "Format: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n")
        ass += "".join(f"Dialogue: 0,{marca(a)},{marca(b)},{e},,0,0,0,,{x}\n"
                       for a, b, e, x in eventos)
        (tmp / "subs.ass").write_text(ass, encoding="utf-8-sig")

        # Empieza en un punto al azar para que cada video se vea distinto
        largo_fondo = duracion(fondo)
        inicio = random.uniform(0, largo_fondo - t) if largo_fondo > t else 0

        filtro = (f"scale={ancho}:{alto}:force_original_aspect_ratio=increase,"
                  f"crop={ancho}:{alto},gblur=sigma={DESENFOQUE},eq=brightness={BRILLO},fps=30,"
                  f"drawbox=color=black@{OPACIDAD}:t=fill,ass=subs.ass")
        final.parent.mkdir(parents=True, exist_ok=True)
        print(f"Generando {final.name} ({t:.0f} s)...")
        musica = buscar_musica(estilo, tmp)
        mezcla = (f"[0:v]{filtro}[v];"
                  f"[2:a]volume={VOLUMEN_MUSICA},afade=t=out:st={max(t - 2, 0):.2f}:d=2[m];"
                  "[1:a][m]amix=inputs=2:duration=first:normalize=0,"
                  "loudnorm=I=-14:TP=-1.5[a]")
        ejecutar(["ffmpeg", "-v", "error", "-y",
                  "-stream_loop", "-1", "-ss", f"{inicio:.2f}", "-i", str(fondo),
                  "-i", "voz.wav", "-stream_loop", "-1", "-i", str(musica),
                  "-filter_complex", mezcla, "-map", "[v]", "-map", "[a]",
                  "-c:v", "libx264", "-preset", "veryfast",
                  "-crf", "21", "-pix_fmt", "yuv420p", "-ar", "48000",
                  "-c:a", "aac", "-b:a", "192k", "-t", f"{t:.2f}",
                  "-movflags", "+faststart", str(final)], cwd=tmp)
        print(f"Listo: {final}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("formato", nargs="?", default="todo", choices=["todo", *FORMATOS])
    ap.add_argument("--video", help="video de fondo")
    ap.add_argument("--guion", default=RAIZ / "guiones" / "historia.txt")
    ap.add_argument("--salida", help="carpeta de salida (para pruebas)")
    ap.add_argument("--parte", type=int, help="solo esta parte corta")
    args = ap.parse_args()

    def elegir_fondo(formato):
        fondo = Path(args.video).resolve() if args.video else buscar_fondo(formato == "corto")
        if not fondo.is_file():
            sys.exit(f"No existe el video: {fondo}")
        print(f"Fondo ({formato}): {fondo.name}")
        return fondo

    guion = Path(args.guion).read_text(encoding="utf-8-sig").strip()
    genero = "hombre"
    voz = re.match(r"voz:\s*(hombre|mujer)\s*\n", guion, re.I)
    if voz:
        genero, guion = voz[1].lower(), guion[voz.end():].strip()
    estilo = "tension"
    musica = re.match(r"musica:\s*(\w+)\s*\n", guion, re.I)
    if musica:
        estilo, guion = musica[1].lower(), guion[musica.end():].strip()
    if estilo not in MUSICAS and not list((RAIZ / "musica").glob(f"{estilo}.*")):
        sys.exit(f"Musica desconocida: {estilo}")
    titulo, _, cuerpo = guion.partition("\n")
    titulo = titulo.strip()
    partes = [p.strip() for p in re.split(r"(?m)^\s*---\s*$", cuerpo) if p.strip()]

    def nombre(formato, archivo):
        finales = BASE / "videos_finales" / "reddit" if BASE else RAIZ / "videos"
        base = Path(args.salida) if args.salida else finales / FORMATOS[formato][0]
        return (base / archivo).resolve()

    # Cada corrida usa un numero nuevo para no pisar videos anteriores
    n = 1
    while any(list(nombre(f, "x").parent.glob(f"historia_{n:02}*.mp4")) for f in FORMATOS):
        n += 1

    if args.formato in ("todo", "largo"):
        renderizar("largo", [titulo] + frases(" ".join(partes)), elegir_fondo("largo"),
                   nombre("largo", f"historia_{n:02}.mp4"), genero, estilo)
    if args.formato in ("todo", "corto"):
        for i, parte in enumerate(partes, 1):
            if args.parte and i != args.parte:
                continue
            tarjeta = titulo if i == 1 else f"Parte {i}. {titulo}"
            textos = [tarjeta] + frases(parte)
            if i < len(partes):
                textos.append(f"Sígueme para ver la parte {i + 1}.")
            renderizar("corto", textos, elegir_fondo("corto"),
                       nombre("corto", f"historia_{n:02}_parte_{i}.mp4"), genero, estilo)


if __name__ == "__main__":
    main()
