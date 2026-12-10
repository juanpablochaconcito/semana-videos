---
name: semana
description: Instala y opera el sistema semanal de videos (animados de Stickman en Google Flow e historias de Reddit narradas) y los programa en YouTube, Facebook, TikTok o Instagram según un Excel de horarios. Se activa con /semana o al pedir el plan semanal de videos o instalar el sistema.
---

# /semana: una semana de contenido

Responde en español. Esta skill es autónoma e incluye sus instrucciones y programas:

- `referencia/animado.md`: videos animados de Stickman (con `referencia/flow.md` y `scripts/`).
- `referencia/reddit.md`: historias de Reddit (con los archivos de `reddit/`).

Lee cada guía antes de usarla. Este archivo define el orden y manda si hay diferencias. `$S` es la carpeta `scripts` de esta skill. `$B` es la **carpeta base**: la ruta escrita en `base.txt`, junto a este archivo. Si `base.txt` no existe, haz primero la instalación guiada.

## Carpeta base

| Ruta dentro de `$B` | Qué hay |
|---|---|
| `calendario_publicacion.xlsx` | Días, horas, redes y ajustes. **Manda el Excel**, no lo que digas de memoria |
| `referencias\stickman`, `referencias\reddit` | Videos de ejemplo que pone el usuario |
| `referencias\fondos` | Fondos CC BY de las historias, con `LICENCIAS.md` |
| `videos_finales\stickman\shorts` y `largos` | Animados terminados |
| `videos_finales\reddit\shorts`, `largos` y `miniaturas` | Historias terminadas |
| `trabajo\stickman` | Raíz del canal animado (`$R` en `animado.md`) |
| `trabajo\reddit` | `crear_video.py`, `guiones\`, `voces\`, `publicaciones\`, `pruebas\` |
| `por_subir` | Lo que el usuario debe subir a mano |
| `semana` | `plan_<lunes>.json` (calendario) y `<lunes>.json` (estado) |

## Instalación guiada

Hazla la primera vez, tras reinstalar o si el usuario lo pide. Un paso a la vez: explica qué es, espera la respuesta y comprueba antes de seguir.

1. **Permiso y carpeta base.** Di qué vas a instalar y crear, y pide permiso. Pregunta dónde quiere la carpeta base (propón `Escritorio\semana-videos`).
2. **Redes.** Pregunta en cuáles publicará: YouTube, Facebook, TikTok, Instagram.
3. **Programas y carpetas.**
   ```powershell
   powershell -NoProfile -ExecutionPolicy Bypass -File "$S\instalar_todo.ps1" -Base "$B" -Redes "youtube,facebook" -Instalar
   ```
   Instala Python, ffmpeg y paquetes, descarga las voces y el modelo de transcripción (unos 900 MB en total), crea las carpetas y el Excel. Salida 2: resuelve cada [FALTA] y repite. Si el Excel ya existía, las redes se cambian con `python "$S\calendario.py" redes --base "$B" --redes ...`.
4. **Videos que debe poner el usuario.** Abre cada carpeta con `explorer` y espera la confirmación:

   | Qué pedir | Dónde |
   |---|---|
   | 2 o 3 shorts verticales del estilo Stickman | `$B\referencias\stickman` |
   | 2 o 3 videos de historias de Reddit del estilo deseado | `$B\referencias\reddit` |
   | Fondos CC BY: mínimo 1 vertical y 1 horizontal (enlaces en `LICENCIAS.md`) | `$B\referencias\fondos` |

   No vienen con la skill por su peso. No descargues videos por tu cuenta sin permiso.
5. **Guías de estilo.**
   ```powershell
   python "$S\analizar.py" ejemplos --raiz "$B\trabajo\stickman"
   python "$S\analizar.py" ejemplos --raiz "$B\trabajo\reddit"
   ```
   Mira las hojas y escribe `guia_de_estilo.md` en `referencias\stickman` (termina con su BLOQUE FIJO) y en `referencias\reddit` (ritmo, subtítulos, tono, música). No copies el contenido de los ejemplos.
6. **Cuentas**, en el navegador integrado. El usuario inicia sesión; nunca escribas contraseñas. Confirma con él cada cuenta y que anote el nombre del canal o página en la hoja `Redes` del Excel.
   - Google Flow (`https://flow.google.com`): sesión, modelo en los ajustes y la imagen del personaje subida al proyecto (la sube el usuario).
   - YouTube Studio, Meta Business Suite, TikTok Studio e Instagram: solo las redes activas.
7. **Horario (obligatorio).** El usuario define sus horas; las del Excel son solo una propuesta. Ábrelo (`explorer "$B\calendario_publicacion.xlsx"`), explica las hojas `Horarios`, `Redes` y `Ajustes`, y espera a que lo guarde y cierre (si prefiere dictártelas, escríbelas tú). Después ejecuta `python "$S\calendario.py" confirmar --base "$B"` y enséñale las horas resultantes. Nunca confirmes sin que él las haya aprobado.
8. **Aviso semanal** (opcional): una tarea programada que avise el día de guiones.
9. **Prueba sin créditos.** Escribe un guion corto en `trabajo\reddit\guiones\prueba.txt` y ejecuta:
   ```powershell
   python "$B\trabajo\reddit\crear_video.py" corto --parte 1 --guion "$B\trabajo\reddit\guiones\prueba.txt" --salida "$B\trabajo\reddit\pruebas"
   python "$S\verificar.py" --raiz "$B\trabajo\stickman"
   python "$S\calendario.py" semana --base "$B"
   ```
   Mira un fotograma de la prueba. No des la instalación por buena si algo falla o falta una cuenta activa.

## Antes de cada sesión de trabajo

1. Lee `$B\semana\<lunes>.json`. Si existe, retoma lo pendiente y no repitas nada que ya haya costado créditos.
2. Genera el plan: `python "$S\calendario.py" semana --base "$B" --lunes AAAA-MM-DD`.
3. Mira el uso de Claude (`get_usage`). Si el límite semanal pasa del 80 % o el de 5 horas del 70 %, termina el paso actual, guarda el estado y di cuándo se reinicia.
4. Mira los créditos reales de Flow y el costo por clip, y pide el reparto:
   `python "$S\calendario.py" creditos --base "$B" --disponibles N`
5. Si hay historias creadas y sin publicar, ofrece usarlas antes de crear otras.

## Aprovechar créditos y uso

- **Todo crédito disponible se convierte en video.** Siempre que haya créditos (diarios nuevos, un plan mayor o saldo extra que el usuario ya tenga), produce en el orden del reparto hasta agotarlos: primero la semana en curso y después adelanta las siguientes. Los créditos diarios no se acumulan: no dejes pasar el día sin usarlos si hay guiones aprobados. Nunca compres créditos.
- Un video que no cabe entero hoy se empieza hoy y se termina mañana con el último fotograma.
- Para gastar menos uso de Claude: todos los guiones en una sola sesión, producción en segundo plano, solo las hojas de contacto necesarias y el estado guardado en el `.json` para no releer.

## Día de guiones (hoja `Ajustes`; por defecto domingo)

Ese día se deja escrita toda la semana siguiente. Orden fijo: **primero los videos animados, después las historias de Reddit.**

1. Mira la analítica de los últimos 7 días (ver «Especial»).
2. Ofrece 10 ideas animadas (elige las que pida el calendario, más 2 de reserva para créditos sobrantes). Cuando estén elegidas, ofrece 5 historias de Reddit (elige 3).
3. Escribe todos los guiones y prompts animados y después las 3 historias (4 partes cada una). Muestra un resumen.
4. Pide **una sola aprobación**: ideas, guiones, créditos de la semana y descargas de Flow. Sustituye las pausas de las guías.
5. Guarda todo en archivos antes de generar nada.

## Producción

Las historias no gastan créditos: se generan en segundo plano, una por una, con `--guion` y un archivo por historia en `trabajo\reddit\guiones`. Los clips van en orden de publicación, con la revisión de detalles de cada uno. Si una revisión falla, detente y pregunta antes de regenerar.

Cada video terminado va a `videos_finales` (los animados con `publicar.py`; las historias salen ahí solas). Actualiza el `.json` de estado tras cada paso: video, estado, archivo, hora y enlace.

## Programar en las redes

Las fechas y horas salen del plan. Antes de programar en cada red muestra la tabla (archivo, título, día, hora) y pide permiso: aprobar la producción **no** autoriza subir, y aprobar una red no autoriza otra. Si el navegador no puede cargar archivos, déjalos en `por_subir\<red>` y el usuario los arrastra. Comprueba que cada video quede programado con su texto.

**No menciones la IA** en títulos, descripciones ni etiquetas. En las preguntas de la plataforma sobre contenido alterado o sintético responde con la verdad según sus reglas: una historia inventada con voz genérica sobre un juego o un dibujo claramente animado no lo requiere; una escena que parezca real puede requerirlo, y entonces avisa al usuario.

Cada video lleva título (menos de 100 caracteres), descripción, hashtags y los créditos CC BY que le toquen.

### YouTube
- Confirma el canal. Sube como privado y usa «Programar».
- En cada historia sube primero el largo y luego las partes 4, 3, 2 y 1, para tener cada enlace antes de escribir la descripción anterior. Cada short dice «Siguiente parte a las HH:MM» con su enlace; la parte 4, «Historia completa» con su hora; el largo enlaza la parte 1.
- Cuando todo sea público, pon «Video relacionado»: parte 1 → 2 → 3 → 4 → largo. Pide permiso antes de cambiar videos ya públicos.

### Facebook
Meta Business Suite → Planner → flecha junto a «Crear publicación» («Criar post») → carga masiva de reels (hasta 50). Sin enlaces de YouTube en la descripción. La historia completa se publica el siguiente día de video animado y la parte 4 anuncia cuándo. Al terminar, abre Contenido → Programados: ningún reel debe aparecer como «Tu reel» («Seu reel»). El último de la carga masiva puede perder su texto aunque se vea escrito; se corrige editando la publicación. Revisa la verificación de derechos de autor.

### TikTok e Instagram
TikTok Studio (`https://www.tiktok.com/tiktokstudio/upload`) y Meta Business Suite para Instagram. Estas dos pantallas aún no se han probado con esta skill: lee cada una antes de actuar y, si no permite programar con la antelación del plan, di qué quedó sin programar.

## Miniaturas de las historias

5 por historia: largo (16:9) y una por parte (9:16, con «PARTE N»). En Google Flow con **Nano Banana 2 Lite**, x1, solo si muestra 0 créditos. De 3 a 5 palabras, sin logotipos. Revisa la ortografía, pide permiso para descargarlas y guárdalas en `videos_finales\reddit\miniaturas\historia_NN`.

## Especial

El contenido «especial» (por defecto domingo) sale de la analítica: vistas, «Se quedaron para mirar», porcentaje visto, me gusta por vista, comentarios y suscriptores ganados de los últimos 7 días. Compara por tasas y avisa si hay pocos datos. Propón 3 temas del formato ganador, o republica en otra red lo que mejor funcionó, y guarda las cifras en el `.json` de la semana.
