"""Modelo del problema: grafo dirigido ponderado con pesos vectoriales.

Puntos de la instancia: índice 0 = hub, 1..N = destinos, N+1..N+S = estaciones.
Para cada par ordenado (i, j) se precalcula el camino más corto que no entra en
ninguna zona no-fly (grafo de visibilidad + Dijkstra) y su vector de pesos
w(i, j) = <distancia, riesgo, consumo de batería>.
El consumo depende del sentido (viento), por eso el grafo es dirigido.
"""
import heapq
import json
import math

from comun import geometria as g

PASO_MUESTREO = 0.25   # km entre muestras al integrar el riesgo de un tramo
K_VIENTO = 0.25        # peso del viento en el consumo
HOLGURA = 0.05         # separación de los vértices auxiliares respecto al polígono


class Instancia:
    def __init__(self, datos):
        self.nombre = datos["nombre"]
        self.hub = tuple(datos["hub"])
        self.destinos = [tuple(p) for p in datos["destinos"]]
        self.estaciones = [tuple(p) for p in datos["estaciones"]]
        self.no_fly = [[tuple(v) for v in pol] for pol in datos["no_fly"]]
        self.zonas_sensibles = datos["zonas_sensibles"]      # [x, y, radio, peso]
        self.viento = tuple(datos["viento"])
        self.bateria = float(datos["bateria"])
        self.puntos = [self.hub] + self.destinos + self.estaciones
        self.n = len(self.destinos)
        self.idx_estaciones = list(range(self.n + 1, len(self.puntos)))
        self._precalcular()

    @staticmethod
    def cargar(ruta):
        with open(ruta, encoding="utf-8") as f:
            return Instancia(json.load(f))

    # ---------- geometría del mapa ----------
    def visible(self, a, b):
        return not any(g.segmento_cruza_poligono(a, b, pol) for pol in self.no_fly)

    def _vertices_auxiliares(self):
        """Vértices de los polígonos desplazados un poco hacia fuera."""
        aux = []
        for pol in self.no_fly:
            cx = sum(v[0] for v in pol) / len(pol)
            cy = sum(v[1] for v in pol) / len(pol)
            for v in pol:
                dx, dy = v[0] - cx, v[1] - cy
                d = math.hypot(dx, dy) or 1.0
                aux.append((v[0] + HOLGURA * dx / d, v[1] + HOLGURA * dy / d))
        return aux

    def riesgo_tramo(self, a, b):
        """Integral aproximada del campo de riesgo a lo largo del tramo ab."""
        largo = g.distancia(a, b)
        pasos = max(1, int(largo / PASO_MUESTREO))
        total = 0.0
        for k in range(pasos):
            t = (k + 0.5) / pasos
            x, y = a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])
            for zx, zy, r, peso in self.zonas_sensibles:
                d2 = (x - zx) ** 2 + (y - zy) ** 2
                total += peso * math.exp(-d2 / (r * r))
        return total * largo / pasos

    def consumo_tramo(self, a, b):
        largo = g.distancia(a, b)
        if largo == 0:
            return 0.0
        ux, uy = (b[0] - a[0]) / largo, (b[1] - a[1]) / largo
        # viento en contra (producto escalar negativo) -> más consumo
        factor = 1.0 - K_VIENTO * (ux * self.viento[0] + uy * self.viento[1])
        return largo * factor

    def _precalcular(self):
        nodos = self.puntos + self._vertices_auxiliares()
        V = len(nodos)
        ady = [[] for _ in range(V)]
        for i in range(V):
            for j in range(i + 1, V):
                if self.visible(nodos[i], nodos[j]):
                    d = g.distancia(nodos[i], nodos[j])
                    ady[i].append((j, d))
                    ady[j].append((i, d))
        self.aristas_visibilidad = sum(len(a) for a in ady) // 2
        self.vertices_visibilidad = V
        cache_r, cache_c = {}, {}

        def r_(i, j):
            k = (min(i, j), max(i, j))
            if k not in cache_r:
                cache_r[k] = self.riesgo_tramo(nodos[i], nodos[j])
            return cache_r[k]

        def c_(i, j):
            if (i, j) not in cache_c:
                cache_c[(i, j)] = self.consumo_tramo(nodos[i], nodos[j])
            return cache_c[(i, j)]

        P = len(self.puntos)
        self.D = [[0.0] * P for _ in range(P)]
        self.R = [[0.0] * P for _ in range(P)]
        self.C = [[0.0] * P for _ in range(P)]
        self.camino = {}
        for s in range(P):
            dist = [math.inf] * V
            prev = [-1] * V
            dist[s] = 0.0
            cola = [(0.0, s)]
            while cola:
                d, u = heapq.heappop(cola)
                if d > dist[u]:
                    continue
                for v, w in ady[u]:
                    if d + w < dist[v]:
                        dist[v], prev[v] = d + w, u
                        heapq.heappush(cola, (d + w, v))
            for t in range(P):
                if t == s:
                    continue
                if dist[t] == math.inf:
                    raise ValueError(f"{self.nombre}: punto {t} inalcanzable desde {s}")
                ruta = [t]
                while ruta[-1] != s:
                    ruta.append(prev[ruta[-1]])
                ruta.reverse()
                self.D[s][t] = dist[t]
                self.R[s][t] = sum(r_(ruta[k], ruta[k + 1]) for k in range(len(ruta) - 1))
                self.C[s][t] = sum(c_(ruta[k], ruta[k + 1]) for k in range(len(ruta) - 1))
                self.camino[(s, t)] = [nodos[k] for k in ruta]
        # reserva: batería mínima al llegar a un destino para poder ir luego a una estación
        self.reserva = [0.0] + [min(self.C[j][s] for s in self.idx_estaciones)
                                for j in range(1, self.n + 1)] + [0.0] * len(self.idx_estaciones)
        # estaciones ordenadas por desvío para cada par (a, b)
        self.desvios = {}
        for a in range(self.n + 1):
            for b in range(self.n + 1):
                if a != b:
                    self.desvios[(a, b)] = sorted(
                        self.idx_estaciones, key=lambda s: self.D[a][s] + self.D[s][b])

    # ---------- evaluación de rutas ----------
    def paso(self, a, b, bat):
        """Tramo a -> b con batería bat. Política fija: recargar solo si no llega.

        Se exige llegar a b con la reserva necesaria para alcanzar después una
        estación; así el dron nunca queda atrapado en un destino.
        Devuelve (distancia, riesgo, recargas, batería al llegar) o None si no es factible.
        """
        if bat - self.C[a][b] >= self.reserva[b] - 1e-9:
            return self.D[a][b], self.R[a][b], 0, bat - self.C[a][b]
        for s in self.desvios[(a, b)]:
            if self.C[a][s] <= bat + 1e-9 and \
                    self.bateria - self.C[s][b] >= self.reserva[b] - 1e-9:
                return (self.D[a][s] + self.D[s][b], self.R[a][s] + self.R[s][b], 1,
                        self.bateria - self.C[s][b])
        return None

    def evaluar(self, orden):
        """orden = permutación de 1..N. Devuelve (distancia, riesgo, recargas) o None."""
        bat = self.bateria
        d = r = 0.0
        rec = 0
        actual = 0
        for nxt in list(orden) + [0]:
            res = self.paso(actual, nxt, bat)
            if res is None:
                return None
            dd, rr, kk, bat = res
            d, r, rec, actual = d + dd, r + rr, rec + kk, nxt
        return (d, r, rec)
