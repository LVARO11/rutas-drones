"""Dominancia, filtrado de no dominados, hipervolumen y diversidad (temas 5 y 9)."""
import itertools


def domina(a, b):
    """a domina a b (minimización): no peor en todo y mejor en algo."""
    return all(x <= y for x, y in zip(a, b)) and any(x < y for x, y in zip(a, b))


def no_dominados(soluciones):
    """soluciones: lista de (objetivos, ruta). Devuelve el frente sin duplicados."""
    frente = []
    for obj, ruta in soluciones:
        if any(domina(o, obj) or tuple(o) == tuple(obj) for o, _ in frente):
            continue
        frente = [(o, r) for o, r in frente if not domina(obj, o)]
        frente.append((tuple(obj), tuple(ruta)))
    return frente


class Archivo:
    """Archivo de soluciones no dominadas que se actualiza de una en una."""

    def __init__(self):
        self.items = []

    def dominado(self, obj):
        return any(domina(o, obj) or tuple(o) == tuple(obj) for o, _ in self.items)

    def anadir(self, obj, ruta):
        if self.dominado(obj):
            return False
        self.items = [(o, r) for o, r in self.items if not domina(obj, o)]
        self.items.append((tuple(obj), tuple(ruta)))
        return True


def normalizar(puntos, minimos, maximos):
    out = []
    for p in puntos:
        out.append(tuple((x - lo) / (hi - lo) if hi > lo else 0.0
                         for x, lo, hi in zip(p, minimos, maximos)))
    return out


def hv2d(puntos, ref):
    pts = sorted(p for p in puntos if p[0] < ref[0] and p[1] < ref[1])
    hv, mejor_y = 0.0, ref[1]
    for x, y in pts:
        if y < mejor_y:
            hv += (ref[0] - x) * (mejor_y - y)
            mejor_y = y
    return hv


def hipervolumen(puntos, ref):
    """Hipervolumen exacto en 2D o 3D (3D por cortes en el tercer objetivo)."""
    if not puntos:
        return 0.0
    if len(ref) == 2:
        return hv2d([p[:2] for p in puntos], ref)
    niveles = sorted(set(p[2] for p in puntos if p[2] < ref[2]))
    hv = 0.0
    for k, z in enumerate(niveles):
        z_sig = niveles[k + 1] if k + 1 < len(niveles) else ref[2]
        capa = [p[:2] for p in puntos if p[2] <= z]
        hv += hv2d(capa, ref[:2]) * (z_sig - z)
    return hv


def diversidad(puntos):
    """Distancia euclídea media entre pares de soluciones del frente (normalizado)."""
    if len(puntos) < 2:
        return 0.0
    pares = list(itertools.combinations(puntos, 2))
    return sum(sum((a - b) ** 2 for a, b in zip(p, q)) ** 0.5 for p, q in pares) / len(pares)
