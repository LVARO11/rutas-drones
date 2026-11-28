"""Primitivas geométricas 2D (tema 7 y apartado de geometría de las ideas clave del tema 5).

El giro se calcula con el producto vectorial (componente z de p0p1 x p0p2):
> 0 giro antihorario, < 0 horario, = 0 colineales.
"""
EPS = 1e-9


def giro(p0, p1, p2):
    return (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0])


def en_segmento(p, q, r):
    """True si r (colineal con pq) cae dentro de la caja de pq."""
    return (min(p[0], q[0]) - EPS <= r[0] <= max(p[0], q[0]) + EPS and
            min(p[1], q[1]) - EPS <= r[1] <= max(p[1], q[1]) + EPS)


def se_cortan(a, b, c, d):
    """Intersección de los segmentos ab y cd, incluidos los casos límite."""
    d1, d2 = giro(c, d, a), giro(c, d, b)
    d3, d4 = giro(a, b, c), giro(a, b, d)
    if ((d1 > EPS and d2 < -EPS) or (d1 < -EPS and d2 > EPS)) and \
       ((d3 > EPS and d4 < -EPS) or (d3 < -EPS and d4 > EPS)):
        return True
    if abs(d1) <= EPS and en_segmento(c, d, a):
        return True
    if abs(d2) <= EPS and en_segmento(c, d, b):
        return True
    if abs(d3) <= EPS and en_segmento(a, b, c):
        return True
    if abs(d4) <= EPS and en_segmento(a, b, d):
        return True
    return False


def se_cortan_propio(a, b, c, d):
    """Corte en el interior de ambos segmentos (tocar un extremo no cuenta)."""
    d1, d2 = giro(c, d, a), giro(c, d, b)
    d3, d4 = giro(a, b, c), giro(a, b, d)
    return (d1 * d2 < -EPS) and (d3 * d4 < -EPS)


def punto_en_poligono(q, poligono):
    """Rayo horizontal hacia la derecha y paridad de cortes."""
    dentro = False
    n = len(poligono)
    for i in range(n):
        a, b = poligono[i], poligono[(i + 1) % n]
        if (a[1] > q[1]) != (b[1] > q[1]):
            x = a[0] + (q[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1])
            if x > q[0]:
                dentro = not dentro
    return dentro


def area_con_signo(poligono):
    """Fórmula del área de Gauss (cordones de zapato). Positiva si es antihoraria."""
    s = 0.0
    n = len(poligono)
    for i in range(n):
        x1, y1 = poligono[i]
        x2, y2 = poligono[(i + 1) % n]
        s += x1 * y2 - x2 * y1
    return s / 2.0


def segmento_cruza_poligono(a, b, poligono):
    """True si el tramo ab entra en la zona prohibida.

    Se considera que cruza si corta un lado en su interior o si su punto medio
    queda dentro (caso de una diagonal entre dos vértices del polígono).
    Bordear el polígono por un lado o tocar un vértice está permitido.
    """
    n = len(poligono)
    for i in range(n):
        if se_cortan_propio(a, b, poligono[i], poligono[(i + 1) % n]):
            return True
    m = ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)
    if any(dist_punto_segmento(m, poligono[i], poligono[(i + 1) % n]) < 1e-7 for i in range(n)):
        return False          # el punto medio está en el borde: va pegado a un lado
    return punto_en_poligono(m, poligono)


def distancia(a, b):
    return ((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2) ** 0.5


def dist_punto_segmento(q, a, b):
    vx, vy = b[0] - a[0], b[1] - a[1]
    wx, wy = q[0] - a[0], q[1] - a[1]
    l2 = vx * vx + vy * vy
    if l2 == 0:
        return distancia(q, a)
    t = max(0.0, min(1.0, (wx * vx + wy * vy) / l2))
    return distancia(q, (a[0] + t * vx, a[1] + t * vy))
