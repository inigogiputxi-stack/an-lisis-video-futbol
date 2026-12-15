"""Tiempos en hh:mm:ss, mm:ss o segundos (con coma o punto decimal)."""


def parse_time(text: str) -> float:
    """'1:02:03' -> 3723.0, '02:03' -> 123.0, '90' -> 90.0, '90,5' -> 90.5."""
    value = str(text).strip().replace(",", ".")
    if not value:
        raise ValueError("tiempo vacío")
    parts = value.split(":")
    if len(parts) > 3:
        raise ValueError(f"tiempo no válido: {text!r} (usa hh:mm:ss)")
    try:
        numbers = [float(p) for p in parts]
    except ValueError:
        raise ValueError(f"tiempo no válido: {text!r} (usa hh:mm:ss)") from None
    # inf/nan pasan a propósito: la validación de la ventana temporal (frame_range)
    # ya los rechaza con su propio mensaje.
    if any(n < 0 for n in numbers):
        raise ValueError(f"tiempo no válido: {text!r}")
    if len(numbers) > 1 and any(n >= 60 for n in numbers[1:]):
        raise ValueError(f"minutos y segundos deben ser menores de 60: {text!r}")
    seconds = 0.0
    for n in numbers:
        seconds = seconds * 60 + n
    return seconds


def format_time(seconds: float) -> str:
    """3723.4 -> '01:02:03' (redondea al segundo)."""
    total = int(round(max(0.0, seconds)))
    return f"{total // 3600:02d}:{total % 3600 // 60:02d}:{total % 60:02d}"
