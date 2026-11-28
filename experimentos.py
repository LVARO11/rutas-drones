"""Experimentos: 3 algoritmos x 4 instancias x 5 réplicas.

Para cada (algoritmo, instancia):
- tiempo medio y desviación de 5 réplicas (perf_counter, sin tracemalloc),
- memoria pico de una réplica aparte con tracemalloc (para no inflar el tiempo),
- frente obtenido en cada réplica (se guarda en resultados/frentes.json).
Después se calculan hipervolumen (3D y 2D) y diversidad con una normalización
común por instancia (ideal y nadir de la unión de todos los frentes).
"""
import csv
import json
import os
import statistics
import sys
import time
import tracemalloc

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from comun import pareto                 # noqa: E402
from comun.modelo import Instancia       # noqa: E402
from exact_bb import bb                  # noqa: E402
from geo_heuristic import geo            # noqa: E402
from metaheuristic import sa             # noqa: E402

ALGORITMOS = {
    "exact_bb": lambda inst, s, cfg: bb.resolver(inst, limite_s=cfg["limite_bb"]),
    "geo_heuristic": lambda inst, s, cfg: geo.resolver(inst),
    "metaheuristic": lambda inst, s, cfg: sa.resolver(inst, semilla=s, iteraciones=cfg["iter_sa"]),
}
REF = 1.1


def ejecutar(carpeta_inst="instancias", salida="resultados", replicas=5, limite_bb=30.0,
             iter_sa=15000, sufijo=""):
    os.makedirs(salida, exist_ok=True)
    cfg = {"limite_bb": limite_bb, "iter_sa": iter_sa}
    archivos = sorted(f for f in os.listdir(carpeta_inst) if f.endswith(".json"))
    filas, frentes = [], {}
    for fichero in archivos:
        t0 = time.perf_counter()
        inst = Instancia.cargar(os.path.join(carpeta_inst, fichero))
        t_prec = time.perf_counter() - t0
        print(f"{inst.nombre}: N={inst.n}, grafo de visibilidad {inst.vertices_visibilidad} vértices "
              f"y {inst.aristas_visibilidad} aristas, precálculo {t_prec:.2f} s", flush=True)
        for alg, fn in ALGORITMOS.items():
            tiempos, info_rep = [], []
            for r in range(replicas):
                t0 = time.perf_counter()
                frente, info = fn(inst, r, cfg)
                tiempos.append(time.perf_counter() - t0)
                info_rep.append(info)
                frentes[f"{inst.nombre}|{alg}|{r}"] = [list(o) + [list(ruta)] for o, ruta in frente]
            tracemalloc.start()
            fn(inst, 0, cfg)
            _, pico = tracemalloc.get_traced_memory()
            tracemalloc.stop()
            fila = {"instancia": inst.nombre, "N": inst.n, "algoritmo": alg,
                    "tiempo_medio_s": statistics.mean(tiempos),
                    "tiempo_desv_s": statistics.stdev(tiempos) if replicas > 1 else 0.0,
                    "memoria_pico_kib": pico / 1024,
                    "completo": all(i.get("completo", True) for i in info_rep),
                    "nodos_bb": info_rep[0].get("nodos", ""), "podas_bb": info_rep[0].get("podas", "")}
            filas.append(fila)
            print(f"  {alg:14s} t={fila['tiempo_medio_s']:.3f}±{fila['tiempo_desv_s']:.3f} s  "
                  f"mem={fila['memoria_pico_kib']:.0f} KiB  completo={fila['completo']}", flush=True)
    calidad(filas, frentes, replicas)
    with open(os.path.join(salida, f"frentes{sufijo}.json"), "w", encoding="utf-8") as f:
        json.dump(frentes, f)
    with open(os.path.join(salida, f"mediciones{sufijo}.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()), delimiter=";")
        w.writeheader()
        for fila in filas:
            w.writerow({k: (f"{v:.6f}" if isinstance(v, float) else v) for k, v in fila.items()})
    return filas


def calidad(filas, frentes, replicas):
    """Hipervolumen y diversidad con normalización común por instancia."""
    por_inst = {}
    for clave, sols in frentes.items():
        nombre = clave.split("|")[0]
        por_inst.setdefault(nombre, []).extend(tuple(s[:3]) for s in sols)
    for fila in filas:
        todos = por_inst[fila["instancia"]]
        mins = [min(p[k] for p in todos) for k in range(3)]
        maxs = [max(p[k] for p in todos) for k in range(3)]
        referencia = pareto.no_dominados([(p, ()) for p in todos])
        ref_norm = pareto.normalizar([o for o, _ in referencia], mins, maxs)
        hv_ref = pareto.hipervolumen(ref_norm, (REF,) * 3)
        ref_set = set(tuple(round(x, 6) for x in o) for o, _ in referencia)
        hv3, hv2, div, tam, cob = [], [], [], [], []
        for r in range(replicas):
            pts = [tuple(s[:3]) for s in frentes[f"{fila['instancia']}|{fila['algoritmo']}|{r}"]]
            norm = pareto.normalizar(pts, mins, maxs)
            hv3.append(pareto.hipervolumen(norm, (REF,) * 3))
            hv2.append(pareto.hipervolumen(pareto.normalizar(
                [p for p, _ in pareto.no_dominados([((p[0], p[1]), ()) for p in pts])],
                mins[:2], maxs[:2]), (REF,) * 2))
            div.append(pareto.diversidad(norm))
            tam.append(len(pts))
            propios = set(tuple(round(x, 6) for x in p) for p in pts)
            cob.append(len(propios & ref_set) / len(ref_set))
        fila.update({
            "hv3d_medio": statistics.mean(hv3), "hv3d_desv": statistics.stdev(hv3) if replicas > 1 else 0.0,
            "hv3d_relativo": statistics.mean(hv3) / hv_ref if hv_ref else 0.0,
            "hv2d_medio": statistics.mean(hv2), "diversidad_media": statistics.mean(div),
            "tam_frente_medio": statistics.mean(tam), "cobertura_ref": statistics.mean(cob),
            "tam_frente_ref": len(ref_set)})


def recalcular_calidad(salida="resultados", replicas=5, sufijo=""):
    """Rehace las columnas de calidad a partir de frentes.json sin repetir las ejecuciones."""
    ruta_csv = os.path.join(salida, f"mediciones{sufijo}.csv")
    with open(os.path.join(salida, f"frentes{sufijo}.json")) as f:
        frentes = json.load(f)
    with open(ruta_csv, newline="") as f:
        filas = list(csv.DictReader(f, delimiter=";"))
    for fila in filas:
        for k in ("N", "nodos_bb", "podas_bb"):
            fila[k] = int(fila[k]) if fila[k] else ""
        for k in ("tiempo_medio_s", "tiempo_desv_s", "memoria_pico_kib"):
            fila[k] = float(fila[k])
    calidad(filas, frentes, replicas)
    with open(ruta_csv, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(filas[0].keys()), delimiter=";")
        w.writeheader()
        for fila in filas:
            w.writerow({k: (f"{v:.6f}" if isinstance(v, float) else v) for k, v in fila.items()})


if __name__ == "__main__":
    if "--solo-calidad" in sys.argv:
        recalcular_calidad()
    else:
        ejecutar()
