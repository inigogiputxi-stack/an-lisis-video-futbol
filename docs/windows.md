# Pitch Replay para Windows

Se instala en dos partes (el extractor pesa mucho porque lleva `torch`):

| Archivo | Qué hace |
| --- | --- |
| `PitchReplay-Setup.exe` | Ventana, visor, estadísticas, Excel, exportar vídeo, descarga de enlaces |
| `PitchReplay-Extractor-Setup.exe` | Detecta y sigue a los jugadores en tu vídeo (bloque 2 de la ventana) |

## Conseguir los .exe

No se puede compilar un `.exe` de Windows desde Linux ni macOS, así que lo compila GitHub:

1. Sube esta carpeta a tu propio repositorio de GitHub. **Incluye la carpeta oculta
   `.github`** (el workflow): si la subes desde la web, créala con *Add file → Create new
   file* escribiendo `.github/workflows/windows-exe.yml`.
2. Pestaña **Actions** → **Windows exe** → **Run workflow**. Hay una casilla para compilar
   también el extractor (tarda bastante más; desmárcala si solo quieres la parte ligera).
3. Al acabar, descarga de **Artifacts** (vienen dentro de un zip):
   - `PitchReplay-Setup`, `PitchReplay-portable` (sin instalar) y
   - `PitchReplay-Extractor-Setup`.

Si subes una etiqueta (`git tag v0.1.0 && git push --tags`), el instalador ligero y el zip
se publican también en **Releases**.

Alternativa en un Windows con Python 3.12 (y, opcionalmente, Inno Setup 6):
`packaging\build_windows.bat` compila la parte ligera.

## Instalar

1. Ejecuta `PitchReplay-Setup.exe`. Si sale "Windows protegió su PC", pulsa **Más
   información → Ejecutar de todos modos** (los `.exe` no están firmados).
2. Ejecuta `PitchReplay-Extractor-Setup.exe` y **acepta la carpeta que propone**: es la
   subcarpeta `extractor` dentro de la del programa, donde la ventana la busca. Si instalaste
   el programa en otra carpeta, elige `<esa carpeta>\extractor`.
3. Comprueba el extractor: en la carpeta `extractor` ejecuta
   `PitchReplay-Extractor-cli.exe doctor` desde una consola. Debe terminar con
   "Extractor listo.". En la ventana, el bloque 2 mostrará "Extractor: instalado".

## Usarlo

Guía completa en el [README](../README.md) y en [extractor.md](extractor.md). Clips y
proyectos se guardan en `C:\Users\<tú>\PitchReplay`. `PitchReplay-cli.exe` es la misma
aplicación con consola, para los comandos de la CLI.

## Avisos

- **Enlaces de YouTube**: la descarga usa `yt-dlp`, que depende de cómo YouTube cambie su
  web; puede fallar con el tiempo. Si falla, descarga el vídeo con otra herramienta y usa
  **Archivo de vídeo…**. Descargar vídeos puede ir contra las condiciones de la web.
- El paquete lleva un FFmpeg con licencia GPL que se ejecuta como programa aparte. Para uso
  personal no hay problema; si redistribuyes, cumple su licencia (ver `dependencies.md`).
- Las estadísticas cubren solo a los jugadores mientras están en los datos de tracking;
  posesión y pases usan una heurística de cercanía al balón y son orientativos.
