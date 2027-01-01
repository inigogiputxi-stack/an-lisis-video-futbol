# Arquitectura propuesta de PitchReplay IA

## Objetivo

Convertir PitchReplay en una aplicación Windows de análisis táctico asistido por IA, con revisión humana posterior, proyectos locales por partido y generación de informes PDF configurables. El análisis colectivo es la salida principal; el detalle individual es opcional.

## Principios de diseño

1. **Primero el partido, después el análisis.** El vídeo, el acta, las plantillas, los eventos, las correcciones y los informes pertenecen a un único proyecto de partido.
2. **La IA propone; el analista confirma.** Cada detección automática conserva su origen, confianza y estado de revisión. Una estimación nunca se presenta como dato confirmado.
3. **Identidad futbolística separada del tracking.** Un `track_id` identifica una trayectoria detectada en vídeo; un jugador del acta identifica a una persona. La asociación entre ambos puede cambiar y debe poder corregirse.
4. **Tiempo doble.** Los eventos guardan minuto oficial y segundo exacto del vídeo para saltar desde el acta al momento correspondiente.
5. **Datos reutilizables y formatos versionados.** El proyecto debe poder abrirse en futuras versiones sin perder actas, correcciones ni análisis anteriores.
6. **Procesamiento local y tolerante a fallos.** El vídeo y los datos del partido permanecen en el PC. Las etapas largas guardan resultados intermedios y se pueden reanudar.
7. **Cámara táctica continua.** El motor común trabaja sobre coordenadas de campo; adaptadores de entrada normalizan vídeo de Insta360, Veo u otras cámaras compatibles. No se presupone que el usuario disponga de archivos panorámicos originales.

## Estructura de un proyecto de partido

```text
PitchReplay/Partidos/<temporada>/<fecha>_<local>_<visitante>/
  match.json                 # acta, plantillas, alineaciones, eventos y valoraciones
  media/                     # referencia o copia del vídeo original y derivados
  analysis/
    detections/              # detecciones y confianza
    tracking/                # trayectorias y coordenadas de campo
    identity/                # asociaciones track_id ↔ jugador y correcciones
    events/                  # eventos propuestos, confirmados y descartados
    metrics/                 # métricas agregadas y mapas de calor
  reports/                   # PDF general e informes individuales exportados
  cache/                     # resultados intermedios regenerables
```

La aplicación debe poder trabajar con el vídeo en su ubicación original y guardar una referencia estable; copiarlo dentro del proyecto será una opción, no una obligación.

## Capas de software

### 1. Dominio del partido

Modelos independientes de la interfaz:
- Partido: competición, jornada, fecha, hora, campo, local, visitante, árbitro y asistentes.
- Equipos: nombre, color, entrenador, plantilla, titulares, suplentes y sistema táctico.
- Jugadores: nombre, dorsal e identificador interno estable de persona. El identificador técnico no se muestra como sustituto del nombre/dorsal.
- Alineación: sistema predeterminado que genera once posiciones visuales; el usuario asigna los jugadores a esos puestos. No se exige introducir posiciones individuales.
- Eventos: goles (jugada, penalti, falta directa, ABP, propia puerta), sustituciones, amarillas, segundas amarillas, rojas, cambios de sistema y cambios de posición.
- Valoraciones: análisis de IA y valoración subjetiva, siempre en apartados separados.

### 2. Ingesta y normalización de vídeo

Un adaptador por fuente/cámara normaliza el vídeo y sus metadatos (FPS, resolución, orientación, marcas temporales y, cuando exista, metadato de cámara). El motor analítico recibe una secuencia temporal normalizada. Las particularidades de Insta360 o Veo no deben contaminar el resto del análisis.

### 3. Visión artificial y tracking

Pipeline desacoplado por etapas:
1. Lectura, muestreo y detección de segmentos no analizables.
2. Detección de campo y estimación de cámara/homografía.
3. Detección de jugadores, árbitros, porteros y balón.
4. Seguimiento temporal de objetos.
5. Proyección a coordenadas del terreno de juego.
6. Clasificación de equipo y rol.
7. Asociación revisable de trayectorias a jugadores del acta.

Las etapas ya existentes de detección, tracking, calibración, homografía y proyección son una base reutilizable, pero su rendimiento debe validarse con grabaciones tácticas reales antes de prometer precisión.

### 4. Identidad, alineación y sustituciones

No se debe confundir `track_id` con jugador real. Un jugador puede tener más de una trayectoria por oclusiones; una trayectoria puede estar mal asociada y necesitar corrección. La identidad del jugador se mantiene a través del encuentro mientras participa. Al registrar una sustitución, termina la participación del jugador que sale y empieza la del que entra. Los minutos y mapas individuales se calculan solo dentro de su intervalo real de participación.

Los dorsales, la alineación inicial, los colores y las sustituciones son pistas para la IA, no una prueba infalible de identidad.

### 5. Eventos y revisión

Cada evento tendrá como mínimo:
- tipo y equipo;
- jugador principal y, cuando proceda, jugador relacionado;
- minuto oficial y tiempo exacto de vídeo;
- origen (IA o manual), confianza y estado (pendiente, confirmado, corregido o descartado);
- notas y evidencia asociada.

La revisión será una lista cronológica sencilla con acceso al vídeo en el instante del evento. El usuario podrá confirmar, corregir, añadir o descartar. No se exigirá revisar cada dato para consultar el resto del análisis.

### 6. Métricas y visualización

**Colectivo (principal):** mapa de calor del equipo para partido completo, partes e intervalos de 15 minutos; posición media; ocupación, amplitud, profundidad, altura del bloque y evolución táctica, siempre indicando límites de visibilidad/calidad.

**Individual (opcional):** selector por jugador con mapas, minutos, distancias, velocidad estimada y eventos/estadísticas disponibles. Los intervalos respetan sustituciones y tiempo real de participación.

**Eventos:** cronología de goles, tarjetas y sustituciones, con salto al vídeo. Los eventos tácticos y estadísticos se incorporan conforme estén validados.

### 7. Informes

El informe general PDF será configurable por apartados y periodos. Incluirá como base la ficha del partido, cronología, análisis colectivo y valoración táctica de IA. El usuario podrá añadir/quitar secciones, periodos y anexos.

La valoración subjetiva del analista se guardará por separado y podrá incluirse en el PDF. Los informes individuales serán opcionales y exportables por jugador y por periodo.

El PDF es una exportación; el proyecto local conserva los datos editables.

### 8. Interfaz Windows

Navegación propuesta por partido:
- Resumen
- Acta
- Vídeo
- Revisión de eventos
- Equipo
- Jugadores
- Informes

La configuración previa debe ser rápida: cargar/seleccionar plantillas, elegir sistema, asignar titulares a las posiciones dibujadas y seleccionar suplentes. El rival admite el mismo nivel de detalle.

## Reutilización del código existente

### Base aprovechable
- `extract/video.py`: lectura de vídeo y metadatos.
- `extract/shots.py`: segmentación inicial.
- `extract/detect.py`, `track.py`, `ball.py`, `teams.py`: detección, seguimiento, balón y equipos.
- `extract/calibration.py`, `homography.py`, `pitch_model.py`, `auto_pitch.py`: calibración y coordenadas de campo.
- `extract/pipeline.py`: orquestación y caché de etapas.
- `tracking.py`: formato de tracking versionado y persistencia Parquet.
- `stats.py`: cálculos iniciales de cinemática, mapas de calor, forma y control del espacio.
- `report.py`: exportación tabular existente.

### No se debe dar por resuelto todavía
- Identificación fiable de personas/dorsales.
- Continuidad de identidad a lo largo de todo el partido y tras oclusiones.
- Detección validada de pases, posesiones, recuperaciones, pérdidas y ocasiones.
- Análisis táctico semántico fiable.
- Revisión humana integrada.
- Acta, plantillas, sustituciones y eventos ligados al vídeo.
- PDF general configurable e informes individuales.
- Compatibilidad demostrada con archivos originales de Insta360 y Veo.

Las métricas actuales de posesión y pase se describen en el README como heurísticas orientativas; no deben presentarse como anotaciones definitivas.

## Orden de implementación

### Fase 0 — Base de datos del partido y contrato de proyecto
- Crear modelos versionados para acta, equipos, jugadores, alineaciones, eventos y valoraciones.
- Guardar/cargar un proyecto de partido sin depender de la IA.
- Validar minutos, dorsales, equipos, sustituciones y referencias a jugadores.

### Fase 1 — Acta y configuración previa
- Interfaz de acta completa para ambos equipos.
- Plantillas reutilizables.
- Sistemas tácticos predeterminados y asignación visual de titulares.
- Suplentes, cuerpo técnico y oficiales.

### Fase 2 — Vídeo y revisión temporal
- Vincular vídeo con acta.
- Cronología manual editable y salto al segundo exacto.
- Goles, tarjetas, sustituciones y tipos de gol acordados.

### Fase 3 — Motor de análisis y asociación de identidad
- Integrar pipeline existente con proyecto de partido.
- Asociar trayectorias a jugadores con revisión/corrección.
- Gestionar intervalos de participación y sustituciones.

### Fase 4 — Métricas colectivas e individuales
- Mapas de calor de equipo por partido, partes y bloques de 15 minutos.
- Fichas individuales opcionales con los mismos filtros temporales.
- Marcar explícitamente cobertura, visibilidad y calidad de cada métrica.

### Fase 5 — Eventos automáticos y revisión
- Propuestas automáticas de eventos con evidencia y confianza.
- Lista de revisión simple: confirmar, corregir, descartar o añadir.
- Mantener separados los datos automáticos y las correcciones humanas.

### Fase 6 — Informes y valoración táctica
- PDF general configurable.
- Informe individual opcional.
- Valoración IA con evidencias y límites.
- Valoración subjetiva editable del analista.

### Fase 7 — Adaptadores de cámara y validación
- Pruebas con muestras reales de las cámaras que se vayan a utilizar.
- Ajustes específicos de Insta360/Veo sin duplicar el motor común.
- Pruebas de rendimiento, recuperación de procesos y empaquetado Windows.

## Estado de validación de la revisión actual

Se ha inspeccionado el ZIP fuente entregado y la estructura del pipeline, tracking, estadísticas, informe y documentación. En este entorno no se ha podido recoger la suite general de pruebas: faltan dependencias (`skia` y `kloppy`, entre otras). Este fallo de entorno no demuestra que el código esté roto, pero tampoco permite afirmar que esté validado. La ejecución completa debe repetirse en un entorno con las dependencias del proyecto instaladas.
