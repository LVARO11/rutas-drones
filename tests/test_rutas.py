import itertools
import os
import unittest

from comun import geometria as g
from comun import pareto
from comun.modelo import Instancia
from exact_bb import bb
from geo_heuristic import geo
from metaheuristic import sa
import generar_instancias


class Geometria(unittest.TestCase):
    def test_cortes(self):
        self.assertTrue(g.se_cortan((0, 0), (2, 2), (0, 2), (2, 0)))
        self.assertFalse(g.se_cortan((0, 0), (1, 1), (2, 2), (3, 0)))
        self.assertTrue(g.se_cortan((0, 0), (2, 0), (1, 0), (3, 0)))   # colineales solapados
        self.assertTrue(g.se_cortan((0, 0), (2, 0), (2, 0), (3, 1)))   # tocan en un extremo
        self.assertFalse(g.se_cortan((0, 0), (2, 0), (0, 1), (2, 1)))  # paralelos separados
        self.assertFalse(g.se_cortan((0, 0), (1, 0), (2, 0), (3, 0)))  # colineales disjuntos

    def test_poligono(self):
        cuadrado = [(0, 0), (2, 0), (2, 2), (0, 2)]
        self.assertTrue(g.punto_en_poligono((1, 1), cuadrado))
        self.assertFalse(g.punto_en_poligono((3, 1), cuadrado))
        self.assertGreater(g.area_con_signo(cuadrado), 0)
        self.assertTrue(g.segmento_cruza_poligono((-1, 1), (3, 1), cuadrado))
        self.assertTrue(g.segmento_cruza_poligono((0, 0), (2, 2), cuadrado))   # diagonal
        self.assertFalse(g.segmento_cruza_poligono((0, 0), (2, 0), cuadrado))  # bordea un lado


class Pareto(unittest.TestCase):
    def test_dominancia(self):
        self.assertTrue(pareto.domina((1, 1), (1, 2)))
        self.assertFalse(pareto.domina((1, 2), (2, 1)))
        self.assertFalse(pareto.domina((1, 1), (1, 1)))

    def test_hipervolumen(self):
        self.assertAlmostEqual(pareto.hipervolumen([(0, 0)], (1, 1)), 1.0)
        self.assertAlmostEqual(pareto.hipervolumen([(0, 0.5), (0.5, 0)], (1, 1)), 0.75)
        self.assertAlmostEqual(pareto.hipervolumen([(0, 0, 0)], (1, 1, 1)), 1.0)
        self.assertAlmostEqual(pareto.hipervolumen([(0, 0, 0.5), (0.5, 0.5, 0)], (1, 1, 1)), 0.625)


class Algoritmos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inst = Instancia(generar_instancias.generar(7, 11))

    def frente_fuerza_bruta(self):
        sols = []
        for perm in itertools.permutations(range(1, self.inst.n + 1)):
            obj = self.inst.evaluar(perm)
            if obj is not None:
                sols.append((obj, perm))
        return sorted(o for o, _ in pareto.no_dominados(sols))

    def test_bb_igual_a_fuerza_bruta(self):
        frente, info = bb.resolver(self.inst, limite_s=120)
        self.assertTrue(info["completo"])
        esperado = self.frente_fuerza_bruta()
        obtenido = sorted(o for o, _ in frente)
        self.assertEqual(len(obtenido), len(esperado))
        for a, b in zip(obtenido, esperado):
            for x, y in zip(a, b):
                self.assertAlmostEqual(x, y, places=6)

    def test_rutas_validas(self):
        for frente, _ in (geo.resolver(self.inst), sa.resolver(self.inst, semilla=3, iteraciones=500)):
            self.assertTrue(frente)
            for obj, ruta in frente:
                self.assertEqual(sorted(ruta), list(range(1, self.inst.n + 1)))
                re = self.inst.evaluar(ruta)
                for x, y in zip(obj, re):
                    self.assertAlmostEqual(x, y, places=6)

    def test_tramos_sin_no_fly(self):
        for (a, b), camino in self.inst.camino.items():
            for p, q in zip(camino, camino[1:]):
                self.assertTrue(self.inst.visible(p, q))


if __name__ == "__main__":
    unittest.main()
