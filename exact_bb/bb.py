"""Ramificación y poda multiobjetivo (tema 4 + dominancia de Pareto, temas 5 y 9).

Árbol de expansión: el nivel k fija el k-ésimo destino visitado. Estado de un nodo:
(último punto, batería restante, distancia, riesgo, recargas, visitados).
Recorrido en profundidad con pila (LIFO); los hijos se apilan de peor a mejor
según un coste ponderado para que el más prometedor salga antes.

Poda: en cada nodo se calcula un vector de cotas inferiores
    LB = (dist + sum(min_entrada_d), riesgo + sum(min_entrada_r), recargas)
sobre los destinos que faltan y la vuelta al hub. Si alguna ruta del archivo
domina (o iguala) a LB, ninguna ruta de esa rama puede entrar en el frente.

El archivo se inicializa con las rutas de la heurística geométrica: cuanto mejor
es esa cota inicial, antes se poda.

Ojo: el resultado es exacto respecto a la política de recarga fija del modelo
("recargar solo cuando no llega"), no respecto a cualquier política posible.
"""
import time

from comun.pareto import Archivo
from geo_heuristic import geo


def cotas_entrada(inst):
    """Mínimo coste de entrar en cada punto j, desde un destino, el hub o una estación."""
    origenes = list(range(inst.n + 1)) + inst.idx_estaciones
    md, mr = [0.0] * (inst.n + 1), [0.0] * (inst.n + 1)
    for j in range(inst.n + 1):
        md[j] = min(inst.D[i][j] for i in origenes if i != j)
        mr[j] = min(inst.R[i][j] for i in origenes if i != j)
    return md, mr


def resolver(inst, limite_s=60.0, semilla=None):
    t0 = time.perf_counter()
    archivo = Archivo()
    semillas, _ = geo.resolver(inst)
    for obj, ruta in semillas:
        archivo.anadir(obj, ruta)
    md, mr = cotas_entrada(inst)
    dmax, rmax = geo.escalas(inst)
    nodos = podas = 0
    completo = True
    todos = frozenset(range(1, inst.n + 1))
    pila = [(0, inst.bateria, 0.0, 0.0, 0, (), sum(md[1:]) + md[0], sum(mr[1:]) + mr[0])]
    while pila:
        nodos += 1
        if nodos % 2000 == 0 and time.perf_counter() - t0 > limite_s:
            completo = False
            break
        actual, bat, d, r, rec, ruta, rest_d, rest_r = pila.pop()
        if archivo.dominado((d + rest_d, r + rest_r, rec)):
            podas += 1
            continue
        pendientes = todos.difference(ruta)
        if not pendientes:
            res = inst.paso(actual, 0, bat)
            if res is not None:
                dd, rr, kk, _ = res
                archivo.anadir((d + dd, r + rr, rec + kk), ruta)
            continue
        hijos = []
        for j in pendientes:
            res = inst.paso(actual, j, bat)
            if res is None:
                continue
            dd, rr, kk, b2 = res
            nd, nr, nrest_d, nrest_r = d + dd, r + rr, rest_d - md[j], rest_r - mr[j]
            lb = (nd + nrest_d, nr + nrest_r, rec + kk)
            if archivo.dominado(lb):
                podas += 1
                continue
            clave = dd / dmax + rr / rmax + 0.05 * kk
            hijos.append((clave, (j, b2, nd, nr, rec + kk, ruta + (j,), nrest_d, nrest_r)))
        hijos.sort(key=lambda h: -h[0])
        pila.extend(h for _, h in hijos)
    info = {"nodos": nodos, "podas": podas, "completo": completo,
            "tiempo": time.perf_counter() - t0}
    return list(archivo.items), info
