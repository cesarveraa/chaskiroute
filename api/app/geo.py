from math import asin, cos, radians, sin, sqrt

Punto = tuple[float, float]


def distancia_m(a: Punto, b: Punto) -> float:
    """Distancia en línea recta entre dos puntos (lat, lng), en metros."""
    lat1, lng1, lat2, lng2 = map(radians, (*a, *b))
    h = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lng2 - lng1) / 2) ** 2
    return 2 * 6_371_000 * asin(sqrt(h))
