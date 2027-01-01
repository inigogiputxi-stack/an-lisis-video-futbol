# Estado del proyecto y pendientes

Último estado conocido (para retomar el trabajo si se corta la conversación).

## Hecho y comprobado
- Ventana en español: cargar vídeo/enlace/clip, calidad de descarga con porcentaje, tiempos
  `hh:mm:ss`, bloque de calibrar/extraer, capas, vídeo MP4 con tramo y Excel.
- Datos de ejemplo (Metrica, SkillCorner, demo) eliminados.
- Compilación ligera en Windows (GitHub Actions) comprobada por el usuario hasta la ventana.
- Tests: la suite ligera pasa (los 3 de velocidad dependen del equipo).

## Hecho pero SIN probar en un equipo real
- Calibrar y extraer desde la ventana (solo probado con vídeo sintético y con mocks).
- Empaquetado del extractor (`packaging/pitch-replay-extractor.spec`, workflow `extractor`):
  no se ha ejecutado nunca; es probable que el primer build pida módulos ocultos o metadatos.
- Descarga de enlaces de YouTube (solo probada contra un servidor local).

## Próximos pasos, en orden
1. Subir los cambios a GitHub y lanzar *Windows exe* con el extractor marcado.
2. Si el job `extractor` falla: pegar el log; ajustar `hiddenimports`/`copy_metadata` del spec.
3. Instalar ambos, ejecutar `PitchReplay-Extractor-cli.exe doctor` (debe acabar en "listo").
4. Probar con un tramo de 1-2 min de un partido real: calibrar → extraer → ver replay.
5. Medir la velocidad sin GPU; decidir si hace falta una versión CUDA o calibración automática.
