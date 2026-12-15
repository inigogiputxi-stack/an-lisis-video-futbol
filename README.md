# Pitch Replay (versión en español)

Convierte **datos de tracking** de un partido de fútbol en un replay interactivo: puntos
sobre el campo, posesión, pases, estelas, mapas de calor, forma del equipo, y velocidad y
distancia por jugador. También exporta vídeo MP4 y un informe en Excel.

> Proyecto original: [Sujar-Henry/pitch-replay](https://github.com/Sujar-Henry/pitch-replay)
> (MIT), documentación técnica en inglés en [README.en.md](README.en.md) y `docs/`.
> Esta versión añade la ventana en español, el informe Excel/CSV, la carga de vídeo y
> enlaces, los tiempos `hh:mm:ss` y el empaquetado para Windows.

## Cómo funciona

```
 VÍDEO del partido ──► [extractor: fase 2] ──► DATOS DE TRACKING (clip) ──► replay · vídeo · Excel
 (archivo o enlace)     aún no integrado          carpeta con match.json
                                                  + frames.parquet
```

**Lo más importante: el botón Cargar NO saca datos de un vídeo.** El visor trabaja con un
*clip* (posiciones de jugadores y balón en cada instante). Un vídeo, por sí solo, no tiene
esas posiciones: hay que calcularlas con el extractor (detección de jugadores + seguimiento
+ calibración del campo), que llegará en la **fase 2** ([docs/fase2.md](docs/fase2.md)).

| Qué metes | Qué hace | Qué puedes hacer después |
| --- | --- | --- |
| **Carpeta de clip** (`match.json` + `frames.parquet`) → Cargar | Abre el clip | Ver replay, exportar vídeo, estadísticas a Excel |
| **Datos abiertos** (panel "O importa datos…") → **Importar** | Descarga tracking real de Metrica o SkillCorner, solo el tramo elegido | Lo mismo que arriba |
| **Archivo de vídeo** (mp4, mkv, mov, avi, webm…) → Cargar | Lo deja registrado | De momento nada: falta el extractor (fase 2) |
| **Enlace** (YouTube u otra web) → Cargar | Descarga el vídeo en `C:\Users\<tú>\PitchReplay\videos` | De momento nada: falta el extractor (fase 2) |

Los campos *Fuente*, *ID del partido*, *Inicio* y *Fin* son **solo** del panel de datos
abiertos: no afectan a un vídeo ni a un enlace, y se usan con **Importar**, no con Cargar.
Un partido completo de YouTube pesa varios GB y tarda en bajarse.

## Usar la ventana

1. **Cargar**: pega una ruta o un enlace y pulsa *Cargar*, o usa *Carpeta de clip…* /
   *Archivo de vídeo…*. Con un clip cargado verás `Equipo local vs Visitante · hh:mm:ss`.
2. **Capas del replay**: control del espacio, líneas defensivas, estelas, forma del equipo,
   mapa de calor (local o visitante) y etiquetas (número de pista o velocidad en km/h).
3. **Acciones** (se activan al cargar un clip):
   - **Ver replay**: se abre en otra ventana.
   - **Exportar vídeo MP4**: resolución a elegir y, si quieres, un tramo *Desde / Hasta*.
   - **Estadísticas a Excel**: hojas Resumen, Jugadores (distancia, velocidad en km/h,
     sprints) y Equipos (anchura, longitud, área, línea defensiva, control del espacio);
     también guarda CSV (solo jugadores).

Los tiempos se escriben `hh:mm:ss`, `mm:ss` o en segundos (`1:02:03`, `02:03`, `90`).

### Controles del visor

| Tecla | Acción |
| --- | --- |
| Espacio | Pausa / continuar |
| ← / → | Retroceder / avanzar 5 s |
| ↑ / ↓ | Más rápido / más lento (0,25× a 8×) |
| 1 / 2 / 3 / 4 | Velocidad 0,5× / 1× / 2× / 4× |
| R | Reiniciar |
| L | Etiquetas: número de pista / velocidad / ninguna |
| C · D · T · S | Control del espacio · líneas defensivas · estelas · forma del equipo |
| H | Mapa de calor: apagado / local / visitante |
| I | Mostrar u ocultar el panel de datos |
| Clic izquierdo | Seleccionar un jugador (clic en el campo vacío: deseleccionar) |
| Esc | Salir |

Los círculos huecos y pálidos son posiciones no observadas en ese instante.

## Qué mide y qué no

- Posesión: gana el jugador observado más cercano al balón. Pases: cambios de posesión
  dentro del mismo equipo. **Son orientativos, no anotaciones de eventos.**
- Distancia, velocidad máxima suavizada y sprints por jugador; forma del equipo (anchura,
  longitud, área); control del espacio (cada celda de 1 m va al jugador más cercano).
- Las medidas cubren a cada jugador **mientras sale en pantalla**: no son totales del
  partido ni de un jugador con nombre. No hay identidad de jugador, fuera de juego ni
  eventos.
- Con una cámara de retransmisión típica las líneas defensivas quedan casi siempre
  ocultas: la línea trasera no cabe en plano.

## Línea de comandos

`PitchReplay-cli.exe` (o `pitch-replay` si lo instalas con Python):

```sh
pitch-replay gui                                    # abrir la ventana
pitch-replay import metrica --match-id 1 --start 0:00:00 --end 0:01:00 -o clips/m1
pitch-replay view clips/m1 --control --lines --labels speed
pitch-replay stats clips/m1                          # estadísticas en JSON
pitch-replay report clips/m1 -o estadisticas.xlsx    # Excel (o .csv)
pitch-replay render clips/m1 -o replay.mp4 --start 0:00:10 --end 0:00:40
pitch-replay fetch "https://..." -o videos           # descargar un vídeo
pitch-replay demo --offline --no-view -o clips/demo  # clip sintético de prueba
```

`calibrate` y `extract` (fase 2) requieren instalar el extractor
(`pip install -e ".[extract]"`, con torch) y no vienen en el `.exe` ligero.

## Instalar en Windows

Guía completa en [docs/windows.md](docs/windows.md): GitHub compila el instalador
(*Actions → Windows exe → Run workflow*) y lo descargas de *Artifacts*.

## Problemas frecuentes

| Síntoma | Causa y solución |
| --- | --- |
| `'charmap' codec can't encode character…` al cargar un enlace | Título del vídeo con emoji (🔴). Corregido en esta versión. Si ya se había descargado, está en `PitchReplay\videos`: usa *Archivo de vídeo…*. |
| Falla la descarga de YouTube | `yt-dlp` depende de cómo cambie YouTube y puede necesitar componentes que el `.exe` no lleva. Descarga el vídeo con otra herramienta y usa *Archivo de vídeo…*. |
| "Windows protegió su PC" | El `.exe` no está firmado: *Más información → Ejecutar de todos modos*. |
| Importar datos abiertos falla | Necesita internet. Revisa el ID del partido y que *Fin* sea posterior a *Inicio*. |
| *Ver replay* no abre | Pega el mensaje de error completo; se abre en un subproceso aparte. |

## Licencias y derechos

- El proyecto es MIT (ver `LICENSE`, que se conserva del original).
- El paquete incluye FFmpeg con licencia **GPL**, que se ejecuta como **programa aparte**:
  para uso personal no hay problema, pero si redistribuyes el instalador debes cumplir su
  licencia (ver [docs/dependencies.md](docs/dependencies.md)). Ninguna dependencia de
  Python importada es GPL/AGPL.
- No se incluyen pesos de modelos ni grabaciones. **Los derechos del vídeo que cargues o
  descargues son responsabilidad tuya**; descargar vídeos puede ir contra las condiciones
  de la web de origen.

## Desarrollo

```sh
pip install -e ".[dev]"
SDL_VIDEODRIVER=dummy python -m pytest -q --ignore=tests/extract
```

Tres tests de rendimiento (tiempo por fotograma y cálculo de estadísticas) dependen de la
velocidad del equipo y pueden fallar en máquinas lentas.
