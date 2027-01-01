
"""Gestión del ciclo de vida de los partidos."""

from pitch_replay.domain.models import Match, MatchStatus


ALLOWED_TRANSITIONS: dict[MatchStatus, tuple[MatchStatus, ...]] = {
    "created": ("in_progress",),
    "in_progress": ("completed",),
    "completed": ("in_progress", "archived"),
    "archived": (),
}


def get_allowed_transitions(
    match: Match,
) -> tuple[MatchStatus, ...]:
    """Devuelve los cambios de estado permitidos para un partido."""

    return ALLOWED_TRANSITIONS[match.status]


def change_match_status(
    match: Match,
    new_status: MatchStatus,
) -> Match:
    """
    Cambia el estado de un partido si la transición está permitida.

    Un partido completado puede reabrirse para realizar correcciones.
    Un partido archivado queda cerrado para consulta.
    """

    if new_status not in ALLOWED_TRANSITIONS:
        raise ValueError("El nuevo estado del partido no es válido.")

    if new_status == match.status:
        return match

    allowed = get_allowed_transitions(match)

    if new_status not in allowed:
        raise ValueError(
            f"No se puede cambiar el estado de "
            f"{match.status} a {new_status}."
        )

    match.status = new_status

    return match
