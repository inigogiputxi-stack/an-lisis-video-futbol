# Fase 2: extractor de vídeo (convertir un partido en tracking)

## Estado de partida
Fase 1 hecha: visor, estadísticas, Excel/CSV, exportación MP4, ventana en español, carga de
carpeta/vídeo/enlace, tiempos `hh:mm:ss` y `.exe` compilado por GitHub Actions
(`docs/windows.md`). El código del extractor ya existe en `src/pitch_replay/extract/`
(detección RF-DETR, ByteTrack, calibración asistida, colores de equipo, balón) y se usa
hoy solo desde la CLI: `calibrate` y `extract` (ver `docs/extract.md`).

## Lo que hay que decidir antes de empezar
1. **Tu PC**: sistema, RAM y si tiene GPU NVIDIA (modelo). Sin GPU la extracción va lenta.
2. **Un vídeo de prueba real**, 30-60 s, plano general de la cámara principal, y su
   resolución y fps. Lo ideal es adjuntarlo a la conversación; si pesa demasiado,
   descríbelo.
3. **Cómo instalar el extractor** (el `.exe` ligero no debe cargar con torch):
   - A) Segundo instalador con torch para CPU (cientos de MB). Más simple y fiable.
   - B) Segundo instalador con CUDA (varios GB). Probablemente supera el límite de 2 GiB
     por archivo de GitHub Releases; habría que alojarlo en otro sitio.
   - C) Botón "Instalar extractor" que crea un entorno Python y descarga todo con pip
     (necesita Python e internet y varios GB de descarga).
   Recomendación: empezar por A y medir la velocidad antes de pensar en B.

## Alcance propuesto (en este orden)
1. Botón "Convertir vídeo en replay" en la ventana, activo cuando hay un vídeo cargado:
   tramo `hh:mm:ss`, calibración, extracción con barra de progreso, y el resultado se
   carga como clip.
2. Calibración: la ventana de calibración manual (`calibrate`) ya existe; mejorar el
   guiado en español antes de tocar nada automático.
3. Empaquetado del extractor según la opción elegida.
4. Solo después: modo con pesos propios de líneas del campo (`--pitch-weights`) para
   calibrar sin clics.

## Qué se puede probar en la conversación y qué no
- Se puede: tests con vídeo sintético, la integración de la ventana, el empaquetado en
  Linux y la lógica de progreso/errores.
- No se puede: detección y tracking con partidos reales, tiempos con GPU y la descarga de
  pesos (el entorno de la conversación no tiene GPU ni acceso a esos servidores). Eso lo
  pruebas tú y pegas el log completo del error si falla.

## Limitaciones que seguirán (de la propia documentación del repo)
Solo plano general continuo de cámara principal; sin identidad de jugador, offside ni
eventos; medidas solo mientras el jugador sale en pantalla; la calibración puede ser
inexacta con pocos puntos.

## Cómo abrir la conversación
Conversación nueva, adjunta `pitch-replay-es.zip` y el vídeo de prueba, y pega:

> Continuamos el proyecto pitch-replay, fase 2. Adjunto el repo. La fase 1 (visor ligero,
> Excel, ventana en español, .exe por GitHub Actions) ya funciona en mi PC. Quiero el
> extractor de vídeo (calibrar, detectar, trackear) integrado en la ventana, instalado
> aparte para que el .exe ligero siga siendo pequeño. Lee primero docs/fase2.md y
> docs/windows.md. Mi PC: [sistema, RAM, GPU]. Vídeo de prueba: [adjunto / descripción].
> Dime qué puedes probar tú y qué tengo que probar yo, y empieza por lo más arriesgado.

Trabaja por pasos: pide una cosa, pruébala y pega el resultado antes de pedir la siguiente.
