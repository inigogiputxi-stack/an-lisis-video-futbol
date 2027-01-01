

"""Gestión del ciclo de vida de los partidos."""

from pitch_replay.domain.models import Match, MatchStatus


ALLOWED_TRANSITIONS: dict[MatchStatus, tuple[MatchStatus, ...]] = {
    "created": ("in_progress",),
    "in_progress": ("completed",),
    "completed": ("in_progress", "archived"),
    "archived": (),
}


def ensure_match_editable(match: Match) -> None:
    """
    Impide modificar un partido archivado.

    Las funciones que añadan, eliminen o corrijan datos del partido
    deben llamar a esta comprobación antes de realizar cambios.
    """

    if match.status == "archived":
        raise ValueError(
            "El partido está archivado y solo permite consulta."
        )


def get_allowed_transitions(
    match: Match,
) -> tuple[MatchStatus, ...]:
    """Devuelve los cambios de estado permitidos."""

    return ALLOWED_TRANSITIONS[match.status]


def change_match_status(
    match: Match,
    new_status: MatchStatus,
) -> Match:
    """Cambia el estado si la transición está permitida."""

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
