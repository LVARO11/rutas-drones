"""Gráficas a partir de resultados/mediciones.csv y resultados/frentes.json."""
import csv
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt   # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun.modelo import Instancia  # noqa: E402

COLORES = {"exact_bb": "#4C6A8A", "geo_heuristic": "#B07D48", "metaheuristic": "#5E8C6A"}
NOMBRES = {"exact_bb": "B&B", "geo_heuristic": "Geométrica", "metaheuristic": "SA"}
plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": 0.3})


def leer(salida, sufijo=""):
    with open(os.path.join(salida, f"mediciones{sufijo}.csv"), encoding="utf-8") as f:
        filas = list(csv.DictReader(f, delimiter=";"))
    with open(os.path.join(salida, f"frentes{sufijo}.json"), encoding="utf-8") as f:
        frentes = json.load(f)
    return filas, frentes


def serie(filas, alg, campo):
    fs = sorted((int(f["N"]), float(f[campo])) for f in filas if f["algoritmo"] == alg)
    return [n for n, _ in fs], [v for _, v in fs]


def figura_resumen(filas, ruta):
    fig, ax = plt.subplots(1, 3, figsize=(10.5, 3.1))
    for alg in COLORES:
        n, t = serie(filas, alg, "tiempo_medio_s")
        ax[0].plot(n, t, "o-", color=COLORES[alg], label=NOMBRES[alg])
        _, hv = serie(filas, alg, "hv3d_medio")
        _, sd = serie(filas, alg, "hv3d_desv")
        desplaz = {"exact_bb": -1, "geo_heuristic": 0, "metaheuristic": 1}[alg]
        ax[1].bar([x + desplaz * 1.2 for x in n], hv, width=1.2, yerr=sd, capsize=2,
                  color=COLORES[alg], label=NOMBRES[alg])
        _, dv = serie(filas, alg, "diversidad_media")
        ax[2].plot(n, dv, "s-", color=COLORES[alg], label=NOMBRES[alg])
    ax[0].set_yscale("log"); ax[0].set_title("Tiempo medio (5 réplicas)"); ax[0].set_xlabel("N"); ax[0].set_ylabel("s (escala log)"); ax[0].set_xticks([10, 15, 20, 25])
    ax[1].set_title("Hipervolumen dominado (3 obj.)"); ax[1].set_xlabel("N"); ax[1].set_xticks([10, 15, 20, 25])
    ax[2].set_title("Diversidad del frente"); ax[2].set_xlabel("N"); ax[2].set_ylabel("dist. media normalizada"); ax[2].set_xticks([10, 15, 20, 25])
    ax[0].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(ruta, dpi=200); plt.close(fig)


def figura_frentes(frentes, instancias, ruta):
    fig, ax = plt.subplots(1, len(instancias), figsize=(10.5, 3.2))
    marcas = {2: "o", 3: "^", 4: "s", 5: "D"}
    for k, nombre in enumerate(instancias):
        for alg in COLORES:
            pts = []
            for clave, sols in frentes.items():
                ins, a, _ = clave.split("|")
                if ins == nombre and a == alg:
                    pts += [tuple(s[:3]) for s in sols]
            for rec in sorted(set(p[2] for p in pts)):
                sub = [p for p in pts if p[2] == rec]
                ax[k].scatter([p[0] for p in sub], [p[1] for p in sub], s=14, alpha=0.65,
                              marker=marcas.get(int(rec), "x"), color=COLORES[alg],
                              label=f"{NOMBRES[alg]}, {int(rec)} rec." if k == 0 else None)
        ax[k].set_title(f"Instancia {nombre}"); ax[k].set_xlabel("distancia (km)")
    ax[0].set_ylabel("riesgo acumulado")
    ax[0].legend(fontsize=6.5, ncol=1)
    fig.tight_layout(); fig.savefig(ruta, dpi=200); plt.close(fig)


def figura_mapa(inst, ruta_obj, ruta):
    fig, ax = plt.subplots(figsize=(4.6, 4.6))
    import math
    for zx, zy, r, peso in inst.zonas_sensibles:
        ax.add_patch(plt.Circle((zx, zy), r, color="#C9A27E", alpha=0.25 * peso / 3 + 0.1, lw=0))
    for pol in inst.no_fly:
        ax.add_patch(plt.Polygon(pol, color="#8C8C8C", alpha=0.55))
    xs, ys, paradas = [], [], []
    bat = inst.bateria
    for a, b in zip((0,) + tuple(ruta_obj), tuple(ruta_obj) + (0,)):
        _, _, kk, bat_nueva = inst.paso(a, b, bat)
        if kk:  # misma elección de estación que hace paso()
            s = next(s for s in inst.desvios[(a, b)] if inst.C[a][s] <= bat + 1e-9 and
                     inst.bateria - inst.C[s][b] >= inst.reserva[b] - 1e-9)
            tramo = inst.camino[(a, s)] + inst.camino[(s, b)][1:]
            paradas.append(inst.camino[(a, s)][-1])
        else:
            tramo = inst.camino[(a, b)]
        bat = bat_nueva
        xs += [p[0] for p in tramo]; ys += [p[1] for p in tramo]
    ax.plot(xs, ys, "-", color="#4C6A8A", lw=1.1)
    if paradas:
        ax.scatter(*zip(*paradas), s=110, facecolors="none", edgecolors="#5E8C6A", lw=1.2, zorder=4,
                   label="parada de recarga")
    ax.scatter(*zip(*inst.destinos), s=14, color="#333333", zorder=3, label="destinos")
    ax.scatter(*zip(*inst.estaciones), s=40, marker="P", color="#5E8C6A", zorder=3, label="recarga")
    ax.scatter([inst.hub[0]], [inst.hub[1]], s=60, marker="*", color="#A0463C", zorder=4, label="hub")
    ax.set_xlim(0, 40); ax.set_ylim(0, 40); ax.set_aspect("equal")
    ax.legend(fontsize=7, loc="lower right")
    ax.set_title(f"{inst.nombre}: ruta de menor distancia del frente exacto", fontsize=10)
    fig.tight_layout(); fig.savefig(ruta, dpi=200); plt.close(fig)


def main(salida="resultados", sufijo="", carpeta_inst="instancias"):
    filas, frentes = leer(salida, sufijo)
    figura_resumen(filas, os.path.join(salida, f"fig_tiempo_hv_diversidad{sufijo}.png"))
    nombres = sorted({f["instancia"] for f in filas})
    figura_frentes(frentes, [nombres[0], nombres[-1]], os.path.join(salida, f"fig_frentes{sufijo}.png"))
    inst = Instancia.cargar(os.path.join(carpeta_inst, nombres[0] + ".json"))
    sols = frentes[f"{nombres[0]}|exact_bb|0"]
    mejor = min(sols, key=lambda s: s[0])
    figura_mapa(inst, mejor[3], os.path.join(salida, f"fig_mapa_{nombres[0]}{sufijo}.png"))
    print("Gráficas guardadas en", salida)


if __name__ == "__main__":
    main()
