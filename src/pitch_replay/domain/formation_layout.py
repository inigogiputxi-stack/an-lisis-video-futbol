
"""Sistemas tácticos y distribución de jugadores en el campo."""

from pitch_replay.domain.models import LineupPosition


# Coordenadas normalizadas:
# x = posición horizontal (izquierda a derecha).
# y = posición vertical (portería propia a portería rival).
#
# El orden de los jugadores es:
# portero, defensas, centrocampistas y delanteros.

FORMATION_PRESETS: dict[str, tuple[tuple[float, float], ...]] = {
    "4-3-3": (
        (0.50, 0.92),
        (0.15, 0.75),
        (0.38, 0.77),
        (0.62, 0.77),
        (0.85, 0.75),
        (0.30, 0.52),
        (0.50, 0.57),
        (0.70, 0.52),
        (0.18, 0.25),
        (0.50, 0.20),
        (0.82, 0.25),
    ),
    "4-4-2": (
        (0.50, 0.92),
        (0.15, 0.75),
        (0.38, 0.77),
        (0.62, 0.77),
        (0.85, 0.75),
        (0.15, 0.50),
        (0.38, 0.53),
        (0.62, 0.53),
        (0.85, 0.50),
        (0.35, 0.23),
        (0.65, 0.23),
    ),
    "4-2-3-1": (
        (0.50, 0.92),
        (0.15, 0.75),
        (0.38, 0.77),
        (0.62, 0.77),
        (0.85, 0.75),
        (0.38, 0.60),
        (0.62, 0.60),
        (0.18, 0.38),
        (0.50, 0.35),
        (0.82, 0.38),
        (0.50, 0.17),
    ),
    "3-5-2": (
        (0.50, 0.92),
        (0.25, 0.75),
        (0.50, 0.78),
        (0.75, 0.75),
        (0.10, 0.52),
        (0.32, 0.55),
        (0.50, 0.48),
        (0.68, 0.55),
        (0.90, 0.52),
        (0.35, 0.22),
        (0.65, 0.22),
    ),
}


def get_formation_positions(
    formation: str,
) -> tuple[tuple[float, float], ...]:
    """Devuelve las coordenadas del sistema táctico solicitado."""

    normalized_formation = formation.strip()

    if normalized_formation not in FORMATION_PRESETS:
        available = ", ".join(FORMATION_PRESETS)

        raise ValueError(
            f"Sistema táctico no disponible: {formation}. "
            f"Sistemas disponibles: {available}."
        )

    return FORMATION_PRESETS[normalized_formation]


def create_starters_for_formation(
    formation: str,
    player_ids: list[str],
) -> list[LineupPosition]:
    """
    Distribuye once jugadores en las posiciones del sistema táctico.

    El orden de player_ids determina la posición:
    primero el portero, después las líneas desde atrás hacia delante.
    """

    positions = get_formation_positions(formation)

    if len(player_ids) != 11:
        raise ValueError(
            "El sistema táctico necesita exactamente 11 titulares."
        )

    if any(not player_id for player_id in player_ids):
        raise ValueError(
            "Todos los titulares necesitan un identificador."
        )

    if len(player_ids) != len(set(player_ids)):
        raise ValueError(
            "No puede haber jugadores repetidos en la alineación."
        )

    return [
        LineupPosition(
            player_id=player_id,
            x=x,
            y=y,
        )
        for player_id, (x, y) in zip(player_ids, positions)
    ]
