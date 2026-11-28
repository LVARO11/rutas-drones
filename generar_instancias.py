"""Genera las instancias .json (N = 10, 15, 20, 25) con semilla fija.

Mapa de 40 x 40 km, hub en el centro, 3 estaciones de recarga, 3 o 4 polígonos
no-fly irregulares y 4 zonas sensibles (colegios, hospitales...) como círculos
con un peso de riesgo. La batería se ajusta para que haga falta recargar alguna vez.
"""
import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import geometria as g          # noqa: E402
from comun.modelo import Instancia        # noqa: E402
from geo_heuristic import geo             # noqa: E402

LADO = 40.0


def poligono(rng, cx, cy, radio, lados):
    angs = sorted(rng.uniform(0, 2 * math.pi) for _ in range(lados))
    pts = [(round(cx + radio * rng.uniform(0.7, 1.0) * math.cos(a), 3),
            round(cy + radio * rng.uniform(0.7, 1.0) * math.sin(a), 3)) for a in angs]
    if g.area_con_signo(pts) < 0:
        pts.reverse()
    return pts


def libre(p, polys, margen=0.6):
    for pol in polys:
        if g.punto_en_poligono(p, pol):
            return False
        n = len(pol)
        if min(g.dist_punto_segmento(p, pol[i], pol[(i + 1) % n]) for i in range(n)) < margen:
            return False
    return True


def generar(n, semilla):
    rng = random.Random(semilla)
    hub = (LADO / 2, LADO / 2)
    while True:
        polys = []
        num_poly = 3 if n < 20 else 4
        while len(polys) < num_poly:
            cx, cy = rng.uniform(6, LADO - 6), rng.uniform(6, LADO - 6)
            if g.distancia((cx, cy), hub) < 6:
                continue
            if any(g.distancia((cx, cy), pol[0]) < 9 for pol in polys):
                continue
            polys.append(poligono(rng, cx, cy, rng.uniform(2.5, 4.5), rng.randint(4, 7)))
        estaciones = []
        for ang in (math.pi / 6, 5 * math.pi / 6, 3 * math.pi / 2):
            for _ in range(50):
                p = (round(hub[0] + 12 * math.cos(ang) + rng.uniform(-2, 2), 3),
                     round(hub[1] + 12 * math.sin(ang) + rng.uniform(-2, 2), 3))
                if libre(p, polys):
                    estaciones.append(p)
                    break
        destinos = []
        while len(destinos) < n:
            p = (round(rng.uniform(1, LADO - 1), 3), round(rng.uniform(1, LADO - 1), 3))
            if libre(p, polys) and all(g.distancia(p, q) > 1.5 for q in destinos + estaciones + [hub]):
                destinos.append(p)
        zonas = [[round(rng.uniform(4, LADO - 4), 3), round(rng.uniform(4, LADO - 4), 3),
                  round(rng.uniform(2.5, 5.0), 2), round(rng.uniform(1.0, 3.0), 2)] for _ in range(4)]
        ang = rng.uniform(0, 2 * math.pi)
        datos = {"nombre": f"n{n:02d}", "semilla": semilla, "hub": hub, "destinos": destinos,
                 "estaciones": estaciones, "no_fly": polys, "zonas_sensibles": zonas,
                 "viento": [round(math.cos(ang), 4), round(math.sin(ang), 4)], "bateria": 1e9}
        try:
            inst = Instancia(datos)
        except ValueError:
            continue
        # batería: suficiente para ir y volver de la estación más cercana a cualquier destino
        # y del orden del 40 % de lo que consume una ruta de vecino más cercano
        orden = geo.vecino_mas_cercano(inst, 1.0)
        consumo = sum(inst.C[a][b] for a, b in zip([0] + orden, orden + [0]))
        necesaria = max(min(inst.C[s][i] + inst.C[i][s2] for s in inst.idx_estaciones
                            for s2 in inst.idx_estaciones) for i in range(1, n + 1))
        datos["bateria"] = round(max(1.15 * necesaria, 0.4 * consumo), 2)
        inst = Instancia(datos)
        orden = geo.vecino_mas_cercano(inst, 1.0)
        if orden is None or inst.evaluar(orden) is None:
            continue
        return datos


def main(carpeta="instancias", tamanos=(10, 15, 20, 25)):
    os.makedirs(carpeta, exist_ok=True)
    for k, n in enumerate(tamanos):
        datos = generar(n, 2026 + k)
        ruta = os.path.join(carpeta, f"n{n:02d}.json")
        with open(ruta, "w", encoding="utf-8") as f:
            json.dump(datos, f, indent=1)
        print(f"{ruta}: {n} destinos, {len(datos['no_fly'])} no-fly, batería {datos['bateria']} (km equivalentes)")


if __name__ == "__main__":
    main()
