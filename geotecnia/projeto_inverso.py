r"""Projeto inverso de estacas e tubulões: a geometria que atinge o β alvo (Fase 7A).

**Estaca.** Função de desempenho com a resistência média prevista :math:`\bar R(x)`, a variação do solo
:math:`V`, o viés do método :math:`M` e as cargas permanente e variável:

.. math::
   g = \bar R(x)\, V M - G - Q

:math:`\bar R` e o coeficiente de variação (CV) de :math:`V` saem das sondagens para cada comprimento ou
diâmetro :math:`x`. É isso que separa o terreno homogêneo do variável: o fator de segurança (FS) global só
enxerga :math:`\bar R`.

**Tubulão.** :math:`g = \sigma_r A_b V M - G - Q - W`, com :math:`\sigma_r = 100\bar N` kPa (Alonso, com fator de
segurança 3 embutido), :math:`\bar N` médio de duas vezes o diâmetro da base abaixo da cota de apoio, limitado a 18.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, replace

import numpy as np

from nucleo import Problema, Variavel, form

from .capacidade_estacas import SondagemCurta, capacidade
from .estaqueamento import FS_XI, xi

DISTS = ("lognormal", "normal")
FS_BASE = 3.0


@dataclass(frozen=True)
class Acoes:
    """Carga permanente G e variável Q na estaca de referência (kN), com seus CV."""
    G: float
    Q: float
    cv_g: float = 0.07
    cv_q: float = 0.29

    @property
    def S(self):
        """Solicitação média G + Q (kN)."""
        return self.G + self.Q


def problema_confiabilidade(R: float, v_solo: float, vies: float, v_metodo: float, ac: Acoes, dist: str = "lognormal", W: float = 0.0) -> Problema:
    """Monta g = R·V·M − G − Q − W. Com a distribuição normal, V e M entram juntos numa só resistência normal."""
    if dist not in DISTS:
        raise ValueError(f"Distribuição deve ser uma de {DISTS}.")
    v, fixo = {}, {}

    def var(nome, media, cv):
        if cv > 0 and media > 0:
            v[nome] = Variavel(dist, media, cv)
        else:
            fixo[nome] = media

    if dist == "normal":
        var("resistencia", vies, math.sqrt((1 + v_solo ** 2) * (1 + v_metodo ** 2) - 1))
        fixo.update(solo=1.0)
    else:
        var("solo", 1.0, v_solo)
        var("resistencia", vies, v_metodo)
    var("permanente", ac.G, ac.cv_g)
    var("variavel", ac.Q, ac.cv_q)
    if not v:
        raise ValueError("Sem nenhuma incerteza o índice de confiabilidade não está definido.")

    def g(**x):
        x = {**fixo, **x}
        return (R * x["solo"] * x["resistencia"] - x["permanente"] - x["variavel"] - W) / ac.S

    return Problema(g, v, vetorizada=True)


# ------------------------------------------------------------------ estacas
def resistencia_no_terreno(furos, op, estaca=None, comprimento=None, tres_valores=True) -> dict:
    """Resistência prevista nas sondagens para uma geometria: média, CV do solo e valor de cada furo na cota de projeto."""
    est, L = estaca or op.estaca, op.comprimento if comprimento is None else comprimento
    todos, centro = [], []
    for f in furos:
        topo = f.cota - op.cota_arrasamento
        for k in (-1, 0, 1) if tres_valores else (0,):
            r = capacidade(f, est, op.metodo, topo, topo + L, k, op.limitar_ponta).total
            todos.append(r)
            if k == 0:
                centro.append(r)
    m = float(np.mean(todos))
    return {"media": m, "cv": float(np.std(todos, ddof=1) / m) if len(todos) > 1 and m > 0 else 0.0,
            "furos": np.array(centro), "valores": np.array(todos)}


def resistencia_caracteristica(R_furos) -> float:
    """Resistência característica da NBR 6122, mín(média/ξ1; mínimo/ξ2)."""
    x1, x2 = xi(len(R_furos))
    return float(min(np.mean(R_furos) / x1, np.min(R_furos) / x2))


def avaliar_estaca(furos, op, ac: Acoes, variavel: str, x: float, dist: str = "lognormal") -> dict | None:
    """β, pf e critérios da norma para um comprimento ou diâmetro. ``None`` se alguma sondagem for curta."""
    est, L = (op.estaca, x) if variavel == "comprimento" else (replace(op.estaca, dimensao=x), op.comprimento)
    try:
        r = resistencia_no_terreno(furos, op, est, L, op.tres_valores)
    except SondagemCurta:
        return None
    if r["media"] <= 0:
        return None
    pr = problema_confiabilidade(r["media"], r["cv"], op.vies_media, op.vies_cv, ac, dist)
    f = form(pr)
    return {"x": float(x), "R": r["media"], "v_solo": r["cv"], "FS": r["media"] / ac.S, "FS_k": resistencia_caracteristica(r["furos"]) / FS_XI / ac.S,
            "beta": f.beta, "pf": f.pf, "form": f, "problema": pr, "resistencia": r}


# ------------------------------------------------------------------ tubulões
@dataclass(frozen=True)
class Tubulao:
    """Dados fixos do tubulão. Comprimentos em m."""
    prof: tuple
    nspt: tuple
    Df: float = 0.70
    peso_proprio: bool = True
    v_solo: float = 0.25
    vies: float = 1.0
    v_metodo: float = 0.30

    def n_medio(self, H: float, Db: float) -> float:
        """N_SPT médio da cota de apoio até 2 Db abaixo, sem o limite de 18."""
        z, N = np.asarray(self.prof, float), np.asarray(self.nspt, float)
        if z[-1] + 1e-6 < H + 2 * Db:
            raise SondagemCurta("A sondagem não alcança duas vezes o diâmetro da base abaixo da cota de apoio.")
        k = (z >= H - 1e-9) & (z <= H + 2 * Db + 1e-9)
        return float(N[k].mean()) if k.any() else float(np.interp(H, z, N))

    def volumes(self, H: float, Db: float):
        """Volumes do fuste e da base (m³): rodapé de 20 cm e tronco de cone a 60°."""
        a = lambda d: math.pi * d * d / 4
        hb = 0.866 * (Db - self.Df)
        if hb <= 0.2:
            vb = a(Db) * hb
        else:
            vb = 0.2 * a(Db) + (hb - 0.2) / 3 * (a(Db) + a(self.Df) + math.sqrt(a(Db) * a(self.Df)))
        return a(self.Df) * max(H - hb, 0), vb


def avaliar_tubulao(t: Tubulao, ac: Acoes, H: float, Db: float) -> dict:
    """β, pf e fator de segurança (FS) global de uma base de diâmetro Db na cota H, com distribuições lognormais."""
    Nm = t.n_medio(H, Db)
    R = 100 * min(Nm, 18) * math.pi * Db ** 2 / 4
    vf, vb = t.volumes(H, Db)
    W = 25 * (vf + vb) if t.peso_proprio else 0.0
    pr = problema_confiabilidade(R, t.v_solo, t.vies, t.v_metodo, ac, W=W)
    f = form(pr)
    return {"H": H, "Db": Db, "N": Nm, "R": R, "W": W, "Vf": vf, "Vb": vb, "FS": R / (ac.S + W), "beta": f.beta, "pf": f.pf, "form": f, "problema": pr}
