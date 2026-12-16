# Extractor: de tu vídeo a datos de tracking

El extractor detecta a los jugadores y al balón en tu vídeo, los sigue y los proyecta al
campo usando una calibración que haces tú con clics. El resultado es un *clip* (carpeta con
`match.json` y `frames.parquet`) que el visor y las estadísticas leen.

## Requisitos

- Windows con los dos instaladores (ver [windows.md](windows.md)) y `PitchReplay-Extractor-cli.exe doctor`
  en verde. Sin tarjeta NVIDIA funciona con el procesador, pero **mucho más lento**.
- Internet la primera vez: normalmente el detector (RF-DETR) descarga sus pesos al usarse por primera vez.
  Sin internet puedes indicar unos propios con `--detector-weights`.
- Un vídeo con **plano general continuo de la cámara principal**. Con primeros planos, repeticiones
  o muchos cortes, esas partes se descartan.

## Primer uso: tramo corto

1. Carga el vídeo (si es de un enlace, 720p basta para empezar).
2. Elige un tramo de **1-2 minutos** (`Desde` / `Hasta`). Sube la duración solo cuando veas que el
   resultado es bueno.
3. **1) Calibrar el campo** → se abre otra ventana (ver abajo). Al guardar y cerrar, la ventana
   principal dice "Calibración guardada".
4. **2) Extraer jugadores y balón**. La barra muestra la etapa (detección, seguimiento,
   proyección, etc.). Al terminar, el clip queda cargado: *Ver replay*.

La calibración y el clip se guardan por tramo en
`C:\Users\<tú>\PitchReplay\projects\<vídeo>\`. Cambiar `Desde/Hasta` exige calibrar de nuevo.

## Calibrar bien (lo que más pesa en la calidad)

- Haz clic en un punto del diagrama (línea, esquina de área, círculo central…) y después en
  el mismo punto de la imagen. Usa puntos **repartidos** por el campo visible; hacen falta
  al menos cuatro, y con cinco o más el programa estima el error.
- **Arriba/lejos es y negativa; abajo/cerca es y positiva.** Izquierda y derecha son las del
  diagrama, no las del equipo local.
- Calibra en varios momentos del tramo (la tira de fotogramas clave muestra el estado de cada
  uno). Los fotogramas con error superior a 3 m se rechazan.
- Un fallo coherente de etiquetado puede ajustarse bien geométricamente: comprueba que las
  líneas dibujadas coinciden con las del vídeo en varios puntos.
- Controles de la ventana: rueda = zoom, botón central = desplazar, lupa en el cursor.

## Revisar el resultado

Mira el replay y compáralo con el vídeo. Para verlos lado a lado (necesita el extractor
instalado): `pitch-replay render clip -o lado.mp4 --side-by-side --video partido.mp4 --start … --end …`.
Desconfía de: jugadores que "saltan", equipos mal asignados, balón ausente en tramos largos y
estadísticas de jugadores que salen poco en cámara.

## Limitaciones conocidas

Solo plano general continuo de cámara principal; sin identidad de jugador, fuera de juego ni
eventos; medidas únicamente mientras el jugador sale en pantalla; con cámara de retransmisión
la línea defensiva trasera suele no verse; calibración inexacta con pocos puntos.

## Problemas

| Mensaje | Qué hacer |
| --- | --- |
| "El extractor no está instalado" | Instala el extractor en `<carpeta del programa>\extractor` y ejecuta `doctor`. |
| `doctor` dice FALTA … | El paquete está incompleto: pega la salida completa (así se corrige el empaquetado). |
| "calibration fps … does not match video fps" | Calibra y extrae con el mismo vídeo y el mismo tramo. |
| Muy lento | Sin GPU es lo esperado: prueba tramos más cortos o un vídeo de menor resolución. |
| Falla al descargar pesos | Sin internet o bloqueo del cortafuegos; indica pesos propios con `--detector-weights`. |

## Desde la línea de comandos

```sh
pitch-replay calibrate partido.mp4 -o cal.json --start 0:10:00 --end 0:12:00 --every 4
pitch-replay extract partido.mp4 -o clip --calibration cal.json --start 0:10:00 --end 0:12:00 \
    --home-attacks right --device auto
```

`--pitch-weights` permite calibrar sin clics con un modelo propio de puntos del campo (no
incluido). Con Python: `pip install -e ".[dev,extract]"`.
