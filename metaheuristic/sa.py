"""Simulated annealing multiobjetivo por escalarización (temas 8 y 9).

Se lanzan varias cadenas de SA, cada una con un vector de pesos distinto sobre
(distancia, riesgo, recargas) normalizados. Todas comparten un archivo de no
dominados donde entra cualquier ruta factible evaluada, así que el resultado es
una aproximación a la frontera de Pareto y no una sola ruta.

Vecindario: inversión de un tramo (2-opt), intercambio de dos destinos o mover
uno de sitio (or-opt). Aceptación de Metrópolis: si la vecina es peor (delta > 0)
se acepta con probabilidad exp(-delta / T). Enfriamiento geométrico T <- alfa*T.
Cada cadena empieza en la ruta de la heurística geométrica con ese mismo peso,
de modo que la metaheurística refina lo que da el algoritmo geométrico.
"""
import math
import random

from comun.pareto import Archivo
from geo_heuristic import geo


def vecina(orden, rng):
    o = list(orden)
    n = len(o)
    mov = rng.random()
    i, j = sorted(rng.sample(range(n), 2))
    if mov < 0.5:
        o[i:j + 1] = reversed(o[i:j + 1])
    elif mov < 0.75:
        o[i], o[j] = o[j], o[i]
    else:
        x = o.pop(i)
        o.insert(j, x)
    return o


def resolver(inst, semilla=0, cadenas=8, iteraciones=15000, alfa=None, t_final=1e-3):
    rng = random.Random(semilla)
    archivo = Archivo()
    dmax, rmax = geo.escalas(inst)
    escala_d = dmax * inst.n
    escala_r = rmax * inst.n
    if alfa is None:
        alfa = 0.999
    evaluaciones = 0
    for c in range(cadenas):
        lam = c / (cadenas - 1)
        pesos = (lam, 1 - lam, 0.15)

        def coste(obj):
            return (pesos[0] * obj[0] / escala_d + pesos[1] * obj[1] / escala_r
                    + pesos[2] * obj[2] / max(1, inst.n // 4))

        actual = geo.vecino_mas_cercano(inst, lam)
        if actual is None:
            actual = list(range(1, inst.n + 1))
            rng.shuffle(actual)
        obj = inst.evaluar(actual)
        while obj is None:
            rng.shuffle(actual)
            obj = inst.evaluar(actual)
        archivo.anadir(obj, actual)
        f_act = coste(obj)
        # temperatura inicial: que un empeoramiento medio se acepte con p ~ 0.5
        muestras = []
        for _ in range(30):
            o2 = inst.evaluar(vecina(actual, rng))
            if o2 is not None:
                muestras.append(abs(coste(o2) - f_act))
        T = (sum(muestras) / len(muestras) if muestras else 0.01) / math.log(2)
        alfa_c = (t_final / T) ** (1.0 / iteraciones) if T > t_final else alfa
        for _ in range(iteraciones):
            cand = vecina(actual, rng)
            o2 = inst.evaluar(cand)
            evaluaciones += 1
            T *= alfa_c
            if o2 is None:
                continue
            archivo.anadir(o2, cand)
            delta = coste(o2) - f_act
            if delta <= 0 or rng.random() < math.exp(-delta / max(T, 1e-12)):
                actual, f_act = cand, coste(o2)
    return list(archivo.items), {"evaluaciones": evaluaciones}
