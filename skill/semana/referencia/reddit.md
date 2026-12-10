# Historias de Reddit

Carpeta de trabajo: `$B\trabajo\reddit` (ahí están `crear_video.py` y `verificar.py`; los instala `instalar_todo.ps1`). Los comandos se ejecutan desde esa carpeta.

## Flujo completo

0. Dependencias (obligatorio) → 1. Conexión con YouTube → 2. Cinco ideas → 3. Resumen y "continuar" → 4. Guion → 5. Videos → 6. Revisión → 7. Hoja de texto → 8. Publicar → 9. ¿Otro video?

Muestra el avance al usuario y no saltes pasos.

## Reglas que no se saltan

1. **Sin dependencias completas no se crea nada.**
2. **Nada se genera hasta que el usuario escriba "continuar"** sobre el resumen de la idea elegida. "s" también vale. Cualquier otra respuesta es una corrección: ajusta y vuelve a mostrar el resumen.
3. **Publicar necesita permiso aparte.** "continuar" no autoriza subir nada.
4. **Solo fondos con licencia comprobada.** "No Copyright" en el título no es una licencia. Abre la página del video y confirma que diga CC BY (u otro permiso claro).
5. **Nunca pidas ni escribas contraseñas.** El usuario inicia sesión.
6. **Todo local.** No uses servicios de voz o edición en internet sin que el usuario lo pida.
7. No borres videos anteriores ni archivos del usuario.

## Estructura

| Ruta (dentro de `$B`) | Uso |
|---|---|
| `trabajo\reddit\crear_video.py` | Genera los videos |
| `referencias\fondos\` | Fondos con licencia (los de `sin licencia\` no se usan) |
| `trabajo\reddit\guiones\borrador.txt` | Guion pendiente de aprobar |
| `trabajo\reddit\guiones\historia.txt` | Guion aprobado |
| `videos_finales\reddit\largos\` | Video largo 16:9 |
| `videos_finales\reddit\shorts\` | Partes 9:16 |
| `trabajo\reddit\pruebas\` | Videos de prueba |
| `trabajo\reddit\voces\` | Modelos Piper |
| `trabajo\reddit\musica\` | Música propia opcional (`tension.mp3`, `triste.mp3`) |
| `trabajo\reddit\publicaciones\historia_NN.txt` | Hoja de texto |

## Paso 0: dependencias (obligatorio)

Ejecuta `python verificar.py`. Si `python` no existe, ese es el primer faltante: `winget install --id Python.Python.3.12 -e`.

| Necesario | Para qué | Cómo se instala |
|---|---|---|
| Python | ejecutar el programa | `winget install --id Python.Python.3.12 -e` |
| FFmpeg y FFprobe | editor de video | `winget install --id Gyan.FFmpeg -e` |
| piper-tts (trae numpy) | voz y música | `python -m pip install piper-tts` |
| Voces `davefx` y `daniela` | narración | el comando `curl.exe` que imprime `verificar.py` (unos 60 y 110 MB) |
| Video de fondo CC BY | fondo | el usuario lo pone en `referencias\\fondos\\` |

Si algo falta, la instalación es obligatoria. Guía al usuario así:

1. Di qué falta, para qué sirve, de dónde se descarga y cuánto pesa aproximadamente.
2. Pide permiso para instalarlo. Si acepta, instálalo tú; si prefiere hacerlo él, dale un comando por bloque y espera.
3. Tras instalar con winget, hay que abrir una terminal nueva (o reiniciar la app) para que se reconozca.
4. Vuelve a ejecutar `python verificar.py` hasta que diga `Todo listo.`
5. Si el usuario no quiere instalar algo, detente y explica que sin eso no se puede crear el video.

Si falla la descarga de una voz por DNS, repite el comando; `--retry` ya está incluido.

## Paso 2: cinco ideas

Si el usuario dio un tema en el comando, las cinco ideas giran alrededor de él. Si no, varía los temas. Preséntalas numeradas:

```text
1. Título gancho
   Narrador: hombre/mujer · Tema: traición
   De qué va: una o dos frases, sin revelar el final.
...
5. ...
```

Termina con: `Escribe el número (1 a 5), "otras" para cinco ideas nuevas, o describe tu propia idea.`
No repitas tramas ya usadas (revisa `publicaciones/`).

## Paso 3: resumen y aprobación

Con la idea elegida, escribe el guion completo en `guiones/borrador.txt` (paso 4) y muestra en el chat solo un resumen breve:

- Título, voz, música y duración estimada.
- Qué pasa en cada una de las 4 partes, en una línea (incluye el giro y el final).
- Enlace a `borrador.txt` por si quiere leerlo completo.

Termina con: `Escribe "continuar" para crear el video largo y los shorts, o dime qué cambiar.` Espera la respuesta.

## Paso 4: reglas del guion

**Temas:** desamor, traición, infidelidad, secretos de familia, herencias, venganzas, bodas. No repitas una trama ya usada (revisa `publicaciones/`).

**Estructura obligatoria**
- Título que sea un gancho: un hecho concreto e inquietante en primera persona, de una línea.
- Primeras dos frases: objeto o prueba concreta que abre una pregunta.
- 4 partes. Cada parte cierra con suspenso.
- Parte 3: giro que cambia lo que el espectador creía. Deja pistas antes para que sea justo.
- Parte 4: final inesperado, consecuencia para el narrador y una pregunta al público.
- Frases cortas, lenguaje hablado, español neutro. Escribe con palabras los números y evita siglas (la voz los lee mal).

**Extensión:** unas 150 palabras ≈ 1 minuto. Historia normal: 500 a 700 palabras. Si el usuario quiere anuncios intermedios, mínimo 8 minutos (unas 1300 palabras o más). Di la duración real estimada, sin inflarla.

**Contenido:** ficción original (no copies publicaciones reales), sin menores en situaciones sexuales, sin sexo explícito, sin violencia gráfica y sin nombrar personas reales.

**Formato del archivo** `guiones/borrador.txt`:

```text
voz: hombre
musica: tension
Título gancho
Texto de la parte 1.
---
Texto de la parte 2.
```

- `voz:` según el protagonista que narra: `hombre` o `mujer`. Debe ir primero.
- `musica:` `tension` (traición, sospechas) o `triste` (desamor, pérdida). Va en la segunda línea.
- `---` separa las partes. No escribas "Sígueme para la parte N": el programa lo añade.

## Paso 5: generar (solo tras "continuar")

Copia `borrador.txt` a `historia.txt`. Haz primero una prueba de la parte 1 y mira sus fotogramas; si está bien, sigue sin pedir otra aprobación:

```powershell
python crear_video.py corto --parte 1 --salida pruebas
```

Luego todo (tarda unos 15 minutos; ejecútalo en segundo plano):

```powershell
python -u crear_video.py
```

Cada corrida usa un número nuevo y no pisa las anteriores.

**Ajustes aprobados por el usuario** (constantes al inicio de `crear_video.py`):

| Ajuste | Valor |
|---|---|
| Voz hombre | `es_ES-davefx-medium` |
| Voz mujer | `es_AR-daniela-high` |
| Velocidad (`VELOCIDAD`) | 0.85 (algo acelerada) |
| Capa negra (`OPACIDAD`) | 0.15 |
| Brillo (`BRILLO`) | 0.06, sin alterar colores |
| Desenfoque (`DESENFOQUE`) | 4 (ligero) |
| Música (`VOLUMEN_MUSICA`) | 0.12 |
| Subtítulos | grandes, Arial Black, palabra actual en amarillo |

La música la genera el programa en el equipo. Si hay un archivo en `musica/` con el nombre del estilo, usa ese; confirma que el usuario tenga licencia y añade el crédito.

## Paso 6: revisar

- Comprueba duración y resolución con `ffprobe` (cortos 1080×1920, largo 1920×1080).
- Extrae y mira fotogramas: título, subtítulos dentro del cuadro, brillo y colores.
- Revisa que cada línea `Fondo (formato):` de la salida corresponda a un video de `LICENCIAS.md`.
- No puedes oír el audio: pide al usuario que revise voz, volumen de la música y ritmo del amarillo (los tiempos por palabra son aproximados).
- Envía los videos al usuario y di qué revisaste y qué no.

## Paso 7: hoja de texto

Crea siempre `publicaciones/historia_NN.txt` (mismo número que los videos), en texto plano y listo para copiar y pegar. Un bloque por video:

```text
=== VIDEO LARGO: historia_NN.mp4 ===
TÍTULO:
DESCRIPCIÓN:
HASHTAGS:
CRÉDITOS:

=== SHORT PARTE 1: historia_NN_parte_1.mp4 ===
TÍTULO:
...
```

- Títulos de menos de 100 caracteres, con gancho; los shorts con "(Parte N)" y `#shorts`.
- Descripción: dos líneas de gancho, una pregunta e "Historia de ficción.".
- Hashtags: `#historiasdereddit #infidelidad #traicion #desamor #storytime` (ajústalos al tema).
- Audiencia: no es contenido para niños.
- Cada bloque lleva sus créditos completos, para que ninguno se suba sin ellos.

**Créditos del fondo** (obligatorios por CC BY 4.0): el programa elige un fondo por cada video (vertical para shorts, horizontal para el largo) e imprime `Fondo (formato): archivo`. Anota cada uno y copia en su bloque de la hoja de texto el crédito que le corresponde en `referencias\\fondos\\LICENCIAS.md`.

Si la narración usa la voz de mujer, añade además el crédito de voz que está en `voces/LICENCIAS_VOCES.md`.

Si hay un video nuevo que no está en `LICENCIAS.md`, abre su página, confirma autor y licencia, y añádelo. Si no hay licencia visible, muévelo a `referencias\\fondos\\sin licencia\\` y avisa.

## Publicar

Se programa como indica `SKILL.md` (con permiso aparte).
