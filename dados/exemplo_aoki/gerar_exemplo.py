"""Gera os CSV do exemplo FICTÍCIO do app de Aoki (terreno, cargas e diário inventados)."""
from pathlib import Path

import numpy as np

AQUI = Path(__file__).parent
rng = np.random.default_rng(2026)


def salvar(nome, cab, linhas):
    (AQUI / nome).write_text("\n".join([";".join(cab)] + [";".join(map(str, l)) for l in linhas]) + "\n",
                             encoding="utf-8")


# furo: x, y, cota da boca, ganho de resistência com a profundidade
furos = {"SP-01": (3, 3, 100.2, 1.15), "SP-02": (27, 2, 100.0, 1.00), "SP-03": (15, 10, 100.1, 1.08),
         "SP-04": (2, 18, 99.8, 0.86), "SP-05": (28, 18, 99.9, 0.97)}
linhas = []
for f, (x, y, c, g) in furos.items():
    for z in range(1, 23):
        solo, n = (("argila arenosa", 3 + 0.9 * z) if z <= 5 else
                   ("silte arenoso", 6 + 1.0 * (z - 3)) if z <= 14 else ("silte arenoso", 17 + 2.0 * (z - 14)))
        linhas.append((f, x, y, c, z, max(2, round(n * g * rng.normal(1, 0.10))), solo))
salvar("sondagens.csv", ["furo", "x", "y", "cota_boca", "profundidade", "nspt", "solo"], linhas)

pilares, estacas, cargas, diario = [], [], [], []
k = 0
for j, y in enumerate((2, 10, 18)):
    for i, x in enumerate((3, 11, 19, 27)):
        k += 1
        borda = (j != 1) + (i in (0, 3))
        n = {0: 4, 1: 3, 2: 2}[borda]
        por_estaca = rng.normal(560, 40)
        total = n * por_estaca
        cargas.append((f"P{k}", round(total * 0.8 / 10) * 10, round(total * 0.2 / 10) * 10))
        desl = {2: [(-.6, 0), (.6, 0)], 3: [(-.6, -.35), (.6, -.35), (0, .69)],
                4: [(-.6, -.6), (.6, -.6), (-.6, .6), (.6, .6)]}[n]
        for a, (dx, dy) in enumerate(desl):
            nome = f"E{k}{'ABCD'[a]}"
            estacas.append((nome, f"P{k}", round(x + dx, 2), round(y + dy, 2)))
            diario.append((nome, 40, 38, 0.8, round(rng.lognormal(np.log(27), 0.18), 1)))
salvar("estacas.csv", ["estaca", "pilar", "x", "y"], estacas)
salvar("cargas.csv", ["pilar", "carga_permanente", "carga_variavel"], cargas)
salvar("cravacao.csv", ["estaca", "peso_martelo", "peso_estaca", "altura_queda", "nega_10_golpes"], diario)
