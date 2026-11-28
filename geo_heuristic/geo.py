"""Heurística geométrica: rutas factibles rápidas sobre el grafo de visibilidad.

Los tramos ya vienen del grafo de visibilidad (intersección de segmentos contra
los lados de los polígonos no-fly), así que cualquier ruta que se construya es
geométricamente factible. Aquí solo se decide el orden de visita:

1. Vecino más cercano con coste ponderado lambda*dist + (1-lambda)*riesgo
   para 11 valores de lambda (una ruta por peso).
2. Barrido angular alrededor del hub (orden por ángulo polar), en los dos sentidos.

Al final se filtran las rutas no dominadas. Coste: O(L * N^2) con L pesos.
"""
import math

from comun.pareto import no_dominados


def escalas(inst):
    dmax = max(max(f) for f in inst.D) or 1.0
    rmax = max(max(f) for f in inst.R) or 1.0
    return dmax, rmax


def vecino_mas_cercano(inst, lam, inicio=0):
    dmax, rmax = escalas(inst)
    pendientes = set(range(1, inst.n + 1))
    actual, bat, orden = inicio, inst.bateria, []
    while pendientes:
        mejor, mejor_c, mejor_bat = None, math.inf, None
        for j in pendientes:
            res = inst.paso(actual, j, bat)
            if res is None:
                continue
            d, r, k, b = res
            c = lam * d / dmax + (1 - lam) * r / rmax + 0.05 * k
            if c < mejor_c:
                mejor, mejor_c, mejor_bat = j, c, b
        if mejor is None:
            return None
        orden.append(mejor)
        pendientes.remove(mejor)
        actual, bat = mejor, mejor_bat
    return orden


def barrido_angular(inst, sentido=1):
    hx, hy = inst.hub
    angulos = [(sentido * math.atan2(p[1] - hy, p[0] - hx), i + 1)
               for i, p in enumerate(inst.destinos)]
    return [i for _, i in sorted(angulos)]


def resolver(inst, num_pesos=11, semilla=None):
    candidatas = []
    for k in range(num_pesos):
        lam = k / (num_pesos - 1)
        orden = vecino_mas_cercano(inst, lam)
        if orden:
            candidatas.append(orden)
    candidatas += [barrido_angular(inst, 1), barrido_angular(inst, -1)]
    soluciones = []
    for orden in candidatas:
        obj = inst.evaluar(orden)
        if obj is not None:
            soluciones.append((obj, orden))
    return no_dominados(soluciones), {"evaluaciones": len(candidatas)}
