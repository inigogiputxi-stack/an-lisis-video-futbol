# Pitch Replay para Windows (versión ligera)

Incluye: visor del replay, estadísticas, exportación a vídeo MP4 y a Excel, e importación de
datos abiertos (Metrica, SkillCorner). **No incluye** el extractor de vídeo propio
(detección y tracking sobre tus grabaciones): necesita `torch`, pesos de modelo y, en la
práctica, una GPU, y haría el instalador de varios GB. Se instala aparte con
`pip install -e ".[extract]"`.

## Conseguir el .exe

No se puede compilar un `.exe` de Windows desde Linux ni macOS, así que lo compila GitHub:

1. Sube esta carpeta a tu propio repositorio de GitHub.
2. Pestaña **Actions** → **Windows exe** → **Run workflow**.
3. Al acabar (10-20 min), descarga de **Artifacts**:
   - `PitchReplay-Setup` → el instalador (`PitchReplay-Setup.exe`).
   - `PitchReplay-portable` → un zip que se ejecuta sin instalar.

Si subes una etiqueta (`git tag v0.1.0 && git push --tags`), el instalador y el zip se
publican también en **Releases**.

Alternativa en un Windows con Python 3.12 (y, opcionalmente, Inno Setup 6):
ejecuta `packaging\build_windows.bat`.

## Usarlo

- Doble clic en **Pitch Replay**: se abre la ventana (en español).
  1. **Cargar**: escribe o pega una ruta o un enlace, o usa los botones.
     - Carpeta de clip (con `match.json`) → se puede ver, exportar y sacar a Excel.
     - Archivo de vídeo o enlace (YouTube, web) → queda cargado como vídeo. Convertirlo en
       replay con jugadores es la fase 2 (extractor); de momento no se puede ver.
     - O importa datos de tracking abiertos (Metrica, SkillCorner).
  2. Elige las capas del replay.
  3. Ver replay, exportar vídeo (con tramo opcional) o exportar estadísticas a Excel.
- Los tiempos se escriben como `hh:mm:ss` (también `mm:ss` o segundos: `1:02:03`, `02:03`, `90`).
  Lo mismo vale para `--start` y `--end` en la línea de comandos.
- Clips y vídeos descargados se guardan en `C:\Users\<tú>\PitchReplay`.
- `PitchReplay-cli.exe` es la misma aplicación con consola, para los comandos de la CLI
  (`PitchReplay-cli.exe stats carpeta`, `report`, `render`, `fetch`...).

## Avisos

- **Enlaces de YouTube**: la descarga usa `yt-dlp`, que depende de cómo YouTube cambie su
  web; puede fallar con el tiempo o exigir componentes que el `.exe` no lleva. Si falla,
  descarga el vídeo con otra herramienta y usa **Archivo de vídeo…**. Descargar vídeos puede
  ir contra las condiciones del servicio de la web; usa solo grabaciones que puedas usar.

- El `.exe` no está firmado: Windows SmartScreen mostrará "Windows protegió su PC". Pulsa
  **Más información → Ejecutar de todos modos**.
- El paquete lleva un FFmpeg con licencia GPL que se ejecuta como programa aparte. Para uso
  personal no hay problema; si lo redistribuyes, cumple su licencia
  (ver `dependencies.md`).
- Las estadísticas del Excel cubren solo a los jugadores mientras están en los datos de
  tracking; posesión y pases usan una heurística de cercanía al balón y son orientativos.
