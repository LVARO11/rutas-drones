"""Punto de entrada único.

    python3 main.py                  # pruebas + instancias + experimentos + gráficas
    python3 main.py --rapido         # lo mismo con presupuestos pequeños (segundos)
    python3 main.py resolver instancias/n10.json --algoritmo exact_bb
"""
import argparse
import os
import subprocess
import sys

RAIZ = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, RAIZ)


def resolver(ruta, algoritmo, semilla):
    from comun.modelo import Instancia
    from exact_bb import bb
    from geo_heuristic import geo
    from metaheuristic import sa
    inst = Instancia.cargar(ruta)
    if algoritmo == "exact_bb":
        frente, info = bb.resolver(inst, limite_s=30.0)
    elif algoritmo == "geo_heuristic":
        frente, info = geo.resolver(inst)
    else:
        frente, info = sa.resolver(inst, semilla=semilla)
    print(f"{inst.nombre} con {algoritmo}: {len(frente)} rutas no dominadas  {info}")
    print(f"{'distancia':>10} {'riesgo':>8} {'recargas':>8}  ruta")
    for (d, r, k), ruta in sorted(frente):
        print(f"{d:10.2f} {r:8.2f} {k:8d}  {' '.join(map(str, ruta))}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("orden", nargs="?", default="todo", choices=["todo", "resolver"])
    p.add_argument("instancia", nargs="?")
    p.add_argument("--algoritmo", default="metaheuristic",
                   choices=["exact_bb", "geo_heuristic", "metaheuristic"])
    p.add_argument("--semilla", type=int, default=0)
    p.add_argument("--rapido", action="store_true")
    a = p.parse_args()
    os.chdir(RAIZ)
    if a.orden == "resolver":
        resolver(a.instancia, a.algoritmo, a.semilla)
        return
    print("== Pruebas")
    r = subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", "."])
    if r.returncode != 0:
        sys.exit("Fallan las pruebas: no sigo con los experimentos.")
    import experimentos
    import generar_instancias
    import graficas
    if not os.path.exists("instancias/n25.json"):
        print("== Generando instancias")
        generar_instancias.main()
    print("== Experimentos")
    if a.rapido:
        experimentos.ejecutar(replicas=2, limite_bb=2.0, iter_sa=1500, sufijo="_rapido")
        graficas.main(sufijo="_rapido")
    else:
        experimentos.ejecutar()
        graficas.main()


if __name__ == "__main__":
    main()
