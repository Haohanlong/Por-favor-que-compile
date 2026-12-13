"""Una escala común para el registro, la simulación y las predicciones."""
MAX = 10
MID = MAX // 2
LEVELS = tuple(range(MAX + 1))
RATINGS = ("quality", "fatigue", "stress", "activity")
MAX_CORRECTION = 2.0


def rating(value):
    """Trunca al intervalo y redondea al punto entero más próximo."""
    return int(min(MAX, max(0, float(value)) + 0.5))


def from_old(value):
    """Equivalencia exacta de la escala histórica. Sin redondear las medias unidades."""
    if value is None:
        return None
    scaled = round(float(value) * MAX / 4, 6)
    return int(scaled) if scaled.is_integer() else scaled
