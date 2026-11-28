# DAA · Actividad 2 · Rutas multiobjetivo de drones

Álvaro Santiago Amador. Diseño Avanzado de Algoritmos, Grado en Informática (UNIPRO).

Un dron sale del hub, visita N destinos una sola vez y vuelve. Hay polígonos no-fly que no puede cruzar, zonas sensibles que suman riesgo y estaciones donde puede recargar. Se minimizan a la vez la distancia, el riesgo acumulado y el número de recargas, así que el resultado de cada algoritmo es un frente de Pareto, no una ruta.

| Carpeta | Enfoque | Qué hace |
|---|---|---|
| `geo_heuristic/` | geométrico | grafo de visibilidad + vecino más cercano con 11 pesos y barrido angular |
| `exact_bb/` | ramificación y poda | profundidad (pila LIFO), cotas inferiores por objetivo y poda por dominancia |
| `metaheuristic/` | simulated annealing | 8 cadenas con pesos distintos, vecindario 2-opt / swap / or-opt y archivo de no dominados |
| `comun/` | compartido | geometría (tests de intersección), modelo de la instancia y utilidades de Pareto |

## Requisitos

- Python 3.8 o posterior.
- `matplotlib` solo para las gráficas: `pip install -r requirements.txt`.

## Ejecución (un solo comando)

```bash
make run          # o bien: python3 main.py
```

Por este orden: pruebas (`tests/`), instancias (si no existen), experimentos y gráficas. Tarda unos 10 minutos, casi todo por la ramificación y poda, que tiene un límite de 30 s por ejecución.

Otros objetivos:

```bash
make test         # solo las pruebas
make rapido       # todo con presupuestos pequeños, en menos de un minuto (ficheros *_rapido)
make instancias   # regenera instancias/n10.json ... n25.json
python3 main.py resolver instancias/n10.json --algoritmo exact_bb     # una instancia y un algoritmo
python3 main.py resolver mi_mapa.json --algoritmo metaheuristic --semilla 3
```

## Formato de instancia (.json)

```json
{
  "nombre": "n10", "semilla": 2026,
  "hub": [20.0, 20.0],
  "destinos": [[x, y], ...],
  "estaciones": [[x, y], ...],
  "no_fly": [[[x, y], [x, y], ...], ...],
  "zonas_sensibles": [[cx, cy, radio, peso], ...],
  "viento": [ux, uy],
  "bateria": 54.69
}
```

Coordenadas en km. El riesgo de un tramo es la integral a lo largo del tramo de la suma de campos gaussianos `peso · exp(-d²/radio²)`. El consumo es la longitud por `1 − 0,25 · (dirección · viento)`, de modo que ir contra el viento cuesta más y el grafo es dirigido.

## Dataset

`instancias/` contiene las cuatro instancias del experimento (N = 10, 15, 20, 25), generadas con `generar_instancias.py` y semilla 2026 + k. Mapa de 40 × 40 km, hub en el centro, 3 estaciones, 3 polígonos no-fly para N < 20 y 4 para N ≥ 20, y 4 zonas sensibles.

## Resultados

En `resultados/`:

- `mediciones.csv` (separador `;`): tiempo medio y desviación de 5 réplicas, memoria pico, nodos y podas del B&B, hipervolumen 3D y 2D, diversidad, tamaño del frente y cobertura del frente de referencia.
- `frentes.json`: todas las rutas no dominadas de cada réplica.
- `fig_tiempo_hv_diversidad.png`, `fig_frentes.png`, `fig_mapa_n10.png`.

`python3 experimentos.py --solo-calidad` rehace las columnas de calidad a partir de `frentes.json` sin repetir las ejecuciones.

## Una limitación que conviene saber

La política de recarga es fija: el dron recarga solo cuando no le llega la batería para el siguiente tramo con reserva. Por eso el frente del B&B es exacto respecto a esa política, no respecto a cualquier forma de recargar. Está explicado en la memoria.
