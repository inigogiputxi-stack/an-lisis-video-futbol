# Pitch Replay (versión en español)

Convierte un **partido en vídeo** en un replay interactivo con datos de tracking: puntos
sobre el campo, posesión, pases, estelas, mapas de calor, forma del equipo y velocidad y
distancia por jugador. Exporta vídeo MP4 e informe en Excel.

> Proyecto original: [Sujar-Henry/pitch-replay](https://github.com/Sujar-Henry/pitch-replay)
> (MIT); documentación técnica en inglés en [README.en.md](README.en.md). Esta versión añade
> la ventana en español, la carga de vídeo y enlaces, la calibración y extracción desde la
> ventana, el informe Excel/CSV, los tiempos `hh:mm:ss` y el empaquetado para Windows. Se
> han quitado los datos de ejemplo (Metrica, SkillCorner) y la demo: todo parte de tus
> partidos.

## Cómo funciona

```
 VÍDEO (archivo o enlace) ─► 1 Calibrar ─► 2 Extraer ─► CLIP de tracking ─► replay · Excel · MP4
                             (clics en      (detecta y    (posiciones de
                              el campo)      sigue)        jugadores y balón)
```

El visor y las estadísticas trabajan con un *clip*: las posiciones de jugadores y balón en
cada instante. **Cargar un vídeo no calcula nada por sí solo**: el clip lo genera el
*extractor* (bloque 2 de la ventana). Una vez hay clip, las estadísticas salen solas.

Se instala en dos partes porque el extractor pesa mucho (lleva `torch`):

| Instalador | Qué incluye |
| --- | --- |
| `PitchReplay-Setup.exe` | Ventana, visor, estadísticas, Excel, exportar vídeo, descarga de enlaces |
| `PitchReplay-Extractor-Setup.exe` | Detección y seguimiento de jugadores (necesario para el bloque 2) |

Cómo conseguirlos: [docs/windows.md](docs/windows.md). Guía del extractor:
[docs/extractor.md](docs/extractor.md).

## Usar la ventana

1. **Cargar**: pega la ruta de un vídeo (mp4, mkv, mov, avi, webm…) o un enlace (YouTube,
   web…) y pulsa *Cargar*, o usa *Archivo de vídeo…* / *Carpeta de clip…* (un clip ya
   extraído). En enlaces, elige la **calidad** (720p recomendada): menos calidad, descarga
   más rápida. La barra muestra el porcentaje.
2. **Convertir el vídeo en replay**: elige el tramo (`Desde` / `Hasta`, en `hh:mm:ss`),
   hacia dónde ataca el equipo local (si lo sabes) y con qué calcular.
   - **1) Calibrar el campo**: se abre otra ventana; marcas puntos conocidos del campo
     (líneas, áreas, círculo central) en varios momentos del tramo.
   - **2) Extraer jugadores y balón**: tarda; la barra indica la etapa y el porcentaje. Al
     terminar el clip queda cargado.
   Empieza con tramos cortos (1-2 min) para comprobar que todo va bien.
3. **Capas del replay**: control del espacio, líneas defensivas, estelas, forma del equipo,
   mapa de calor (local o visitante) y etiquetas (número de pista o velocidad en km/h).
4. **Acciones** (con un clip cargado): *Ver replay* (otra ventana), *Exportar vídeo MP4*
   (con tramo opcional) y *Estadísticas a Excel* (hojas Resumen, Jugadores y Equipos; también
   CSV con solo jugadores).

Los tiempos se escriben `hh:mm:ss`, `mm:ss` o en segundos (`1:02:03`, `02:03`, `90`). Los
proyectos se guardan en `C:\Users\<tú>\PitchReplay\projects\<vídeo>\` (calibración y clip,
separados por tramo) y los vídeos descargados en `PitchReplay\videos`.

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

- Con un clip, las estadísticas salen solas: distancia, velocidad máxima suavizada,
  sprints, posesión, pases, forma del equipo (anchura, longitud, área) y control del
  espacio. La posesión y los pases usan una heurística de cercanía al balón: **orientativos,
  no anotaciones de eventos**.
- Las medidas son por *pista* (cada jugador detectado) y **solo mientras sale en pantalla**:
  no son totales del partido ni de un jugador con nombre. No hay identidad de jugador,
  fuera de juego ni eventos.
- Con una cámara de retransmisión típica las líneas defensivas quedan casi siempre
  ocultas: la línea trasera no cabe en plano.
- El extractor funciona con **plano general continuo de la cámara principal**. Los primeros
  resultados sobre tus partidos hay que revisarlos a ojo (ver *Revisar el resultado* en
  [docs/extractor.md](docs/extractor.md)).

## Línea de comandos

`PitchReplay-cli.exe` (o `pitch-replay` si lo instalas con Python):

```sh
pitch-replay gui                                       # abrir la ventana
pitch-replay fetch "https://..." -o videos --max-height 480   # descargar (por defecto 720)
pitch-replay calibrate partido.mp4 -o cal.json --start 0:10:00 --end 0:12:00
pitch-replay extract partido.mp4 -o clip --calibration cal.json --start 0:10:00 --end 0:12:00
pitch-replay view clip --control --lines --labels speed
pitch-replay stats clip                                 # estadísticas en JSON
pitch-replay report clip -o estadisticas.xlsx           # Excel (o .csv)
pitch-replay render clip -o replay.mp4 --start 0:00:10 --end 0:00:40
pitch-replay doctor                                     # ¿está listo el extractor?
```

## Problemas frecuentes

| Síntoma | Causa y solución |
| --- | --- |
| "El extractor no está instalado" | Instala `PitchReplay-Extractor-Setup.exe` en la carpeta del programa; comprueba con `PitchReplay-Extractor-cli.exe doctor`. |
| Falla la descarga de YouTube | `yt-dlp` depende de cómo cambie YouTube. Descarga el vídeo con otra herramienta y usa *Archivo de vídeo…*. |
| La descarga tarda muchísimo | Baja la calidad (360p o 480p). Un partido completo en 1080p pesa varios GB. |
| "Primero calibra el campo…" | La calibración va ligada al `Desde/Hasta`: usa el mismo tramo en la calibración y en la extracción. |
| "calibration fps … does not match video fps" | El vídeo con el que calibraste tiene otros fotogramas por segundo que el de la extracción. |
| "Windows protegió su PC" | El `.exe` no está firmado: *Más información → Ejecutar de todos modos*. |
| *Ver replay* no abre | Pega el mensaje de error completo; se abre en un subproceso aparte. |

## Licencias y derechos

- El proyecto es MIT (ver `LICENSE`, conservado del original).
- El paquete incluye FFmpeg con licencia **GPL**, que se ejecuta como **programa aparte**:
  para uso personal no hay problema, pero si redistribuyes los instaladores debes cumplir
  su licencia (ver [docs/dependencies.md](docs/dependencies.md)).
- No se incluyen grabaciones. Los pesos del detector normalmente se descargan la primera vez que se
  usa el extractor. **Los derechos del vídeo que cargues o descargues son responsabilidad
  tuya**; descargar vídeos puede ir contra las condiciones de la web de origen.

## Desarrollo

```sh
pip install -e ".[dev]"
SDL_VIDEODRIVER=dummy python -m pytest -q --ignore=tests/extract
```

Con `pip install -e ".[dev,extract]"` se pueden ejecutar también los tests del extractor.
Tres tests de rendimiento dependen de la velocidad del equipo y pueden fallar en máquinas
lentas. Estado y pendientes: [docs/estado.md](docs/estado.md).
