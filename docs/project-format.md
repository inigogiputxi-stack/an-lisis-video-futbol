# PitchReplay - Formato común de proyectos

Versión del formato: 1.0

## 1. Objetivo

Este documento define la estructura común de los proyectos
de PitchReplay.

Debe ser compatible con:

- Aplicación Windows.
- PWA para iPad.
- Almacenamiento local.
- Sincronización futura mediante servidor.
- Importación y exportación de proyectos.

## 2. Estructura principal

Cada proyecto tendrá los siguientes campos:

| Campo | Tipo | Descripción |
|---|---|---|
| id | string | Identificador único |
| schemaVersion | number | Versión del formato |
| name | string | Nombre del proyecto |
| team | string | Equipo propio |
| opponent | string | Equipo rival |
| date | string | Fecha del partido |
| competition | string | Competición |
| notes | string | Observaciones |
| createdAt | string | Fecha de creación |
| updatedAt | string | Última modificación |
| match | object | Información del partido |
| players | array | Jugadores |
| video | object | Información del vídeo |
| analysis | object | Datos del análisis |
| sync | object | Estado de sincronización |

## 3. Ejemplo de proyecto

{
  "id": "identificador-unico",
  "schemaVersion": 1,
  "name": "Análisis partido jornada 1",
  "team": "Equipo local",
  "opponent": "Equipo visitante",
  "date": "2026-09-01",
  "competition": "Liga",
  "notes": "",
  "createdAt": "2026-09-01T10:00:00.000Z",
  "updatedAt": "2026-09-01T10:00:00.000Z",

  "match": {
    "venue": "",
    "homeTeam": "",
    "awayTeam": "",
    "duration": 90,
    "periods": 2
  },

  "players": [],

  "video": {
    "filename": "",
    "duration": 0,
    "width": 0,
    "height": 0,
    "storageReference": ""
  },

  "analysis": {
    "events": [],
    "positions": [],
    "tracking": [],
    "annotations": [],
    "calibration": null
  },

  "sync": {
    "status": "local",
    "lastSyncedAt": null,
    "revision": 1
  }
}

## 4. Jugadores

Cada jugador podrá almacenar:

- id
- dorsal
- nombre
- posición
- equipo
- observaciones

## 5. Eventos

Los eventos del partido deberán permitir almacenar:

- id
- minuto
- segundo
- tipo de evento
- jugador
- equipo
- coordenada X
- coordenada Y
- observaciones

Tipos iniciales:

- goal
- own_goal
- yellow_card
- red_card
- substitution
- shot
- foul
- other

## 6. Posiciones

Cada posición podrá almacenar:

- playerId
- period
- minute
- second
- x
- y
- role

Las coordenadas deberán poder expresarse
en un sistema normalizado de campo.

## 7. Sincronización

Estados posibles:

- local
- pending
- synced
- conflict

La sincronización futura deberá permitir:

- Crear proyectos en cualquier dispositivo.
- Recuperar proyectos desde otro dispositivo.
- Detectar modificaciones.
- Evitar sobrescribir cambios sin control.
- Mantener identificadores únicos.

## 8. Vídeos y archivos

Los vídeos no se incorporarán directamente
al JSON del proyecto.

Se almacenarán como archivos independientes.

El proyecto conservará referencias a esos archivos
mediante storageReference.

## 9. Compatibilidad

Los proyectos antiguos deberán poder importarse.

Si se modifica la estructura en el futuro,
se incrementará schemaVersion y se preparará
un proceso de migración.

## 10. Regla de desarrollo

Windows, iPad y servidor deberán respetar
este formato común.
