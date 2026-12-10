# /semana: videos de toda la semana con Claude Code

Skill de **chaconcito03** para Claude Code (Windows) que prepara y programa una semana de contenido:

- **Videos animados de Stickman** generados en Google Flow y editados en tu equipo.
- **Historias de Reddit** de ficción narradas sobre parkour (shorts y video largo), creadas 100 % en tu equipo.
- **Excel de publicación** con días, horas y redes (YouTube, Facebook, TikTok, Instagram).

## Requisitos

- Windows 10 u 11 con `winget`
- Python 3.10 o superior (`winget install --id Python.Python.3.12 -e`)
- Claude Code (por ejemplo, la pestaña Code de la app de escritorio de Claude)
- Una cuenta de Google con acceso a Flow y la imagen de tu personaje
- Unos 3 GB libres

## Instalar

En PowerShell:

```powershell
python -c "import urllib.request as u; exec(u.urlopen('https://raw.githubusercontent.com/juanpablochaconcito/semana-videos/main/instalar.py').read().decode('utf-8'))"
```

El instalador pregunta la carpeta de tus videos, las redes y si instala lo que falte (ffmpeg, paquetes de Python, voces y modelo de transcripción, unos 900 MB). Después **abre el Excel para que definas tu horario de publicación**; sin confirmarlo no se planifica ninguna semana. Después abre una sesión **nueva** de Claude Code y escribe `/semana`: te guía para conectar Flow y tus cuentas.

## Videos que debes poner tú

No vienen en el repositorio por su peso y por derechos de autor.

| Qué | Carpeta (dentro de la que elegiste) |
|---|---|
| 2 o 3 shorts verticales con el estilo Stickman que quieres | `referencias\stickman` |
| 2 o 3 videos de historias de Reddit con el estilo que quieres | `referencias\reddit` |
| Fondos con licencia CC BY: mínimo 1 vertical y 1 horizontal | `referencias\fondos` |

En `referencias\fondos\LICENCIAS.md` quedan enlaces de fondos CC BY 4.0 ya comprobados, con el texto de crédito de cada uno. Comprueba la licencia antes de publicar.

## Cómo se organiza

```text
tu-carpeta\
  calendario_publicacion.xlsx   horas, redes y orden
  referencias\                  tus videos de ejemplo y fondos
  videos_finales\
    stickman\shorts, largos
    reddit\shorts, largos, miniaturas
  por_subir\                    lo que haya que subir a mano
  trabajo\                      archivos de producción
```

## Qué hace y qué no

- Nunca pide ni escribe contraseñas: inicias sesión tú.
- Pide permiso antes de gastar créditos, descargar y programar publicaciones. No compra créditos.
- El navegador integrado no puede elegir archivos de tu disco: en algunas pantallas tendrás que arrastrarlos.
- TikTok e Instagram están en el calendario, pero sus pantallas de programación aún no se han probado.
- Los créditos CC BY de fondos y voces son obligatorios en cada publicación, y las reglas de cada plataforma sobre contenido sintético siguen siendo tu responsabilidad.

## Actualizar

Repite el comando de instalación: guarda copia de la versión anterior y no toca tus videos ni tu Excel.
