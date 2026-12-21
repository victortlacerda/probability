"""Exemplos resolvidos do curso, da prova e de artigos brasileiros.

Os dados ficam em ``casos_referencia.json``. Quando o slide tem erro de conta, o
teste compara com o valor correto, e o caso guarda o valor do slide e a explicação.
"""
import inspect
import json
from pathlib import Path

import numpy as np
import pytest

from nucleo import Variavel, analisar, n_necessario

ARQ = Path(__file__).with_name("casos_referencia.json")
CASOS = json.loads(ARQ.read_text(encoding="utf-8"))["casos"]
_NS = {"np": np, "sin": np.sin, "cos": np.cos, "tan": np.tan, "log": np.log,
       "exp": np.exp, "sqrt": np.sqrt, "radians": np.radians, "pi": np.pi,
       "arctan": np.arctan, "abs": np.abs, "minimum": np.minimum, "maximum": np.maximum}


def qu(c, phi, B, Df, gama):
    """Capacidade de carga da sapata usada no curso (seções 4.2 a 7.5)."""
    f = np.radians(phi)
    Nq = np.tan(np.pi / 4 + f / 2) ** 2 * np.exp(np.pi * np.tan(f))
    return (0.5 * gama * B * 1.8 * (Nq - 1) * np.tan(f)
            + c * (Nq - 1) / np.tan(f) + gama * Df * Nq)


_NS["qu"] = qu


def montar(caso):
    variaveis = {}
    for nome, p in caso["variaveis"].items():
        p = dict(p)
        variaveis[nome] = Variavel(p.pop("tipo"), p.pop("media"), p.pop("cv", None), **p)
    nomes = list(variaveis)
    codigo = compile(caso["g"], f"<g de {caso['id']}>", "eval")

    def g(**kw):
        return eval(codigo, {"__builtins__": {}}, {**_NS, **kw})
    g.__signature__ = inspect.Signature(
        [inspect.Parameter(n, inspect.Parameter.KEYWORD_ONLY) for n in nomes])
    cor = {(a, b): r for a, b, r in caso.get("correlacao", [])} or None
    return g, variaveis, cor


@pytest.mark.parametrize("caso", CASOS, ids=[c["id"] for c in CASOS])
def test_caso(caso):
    if not caso.get("preenchido"):
        pytest.skip(f"Dados ainda não digitados: {caso['referencia']}")
    g, variaveis, cor = montar(caso)
    esperado = caso["esperado"]
    tol = caso.get("tolerancia_relativa", 0.01)
    res = analisar(g, variaveis, metodos=list(esperado), correlacao=cor,
                   limite=caso.get("limite", 0), semente=12345,
                   opcoes={"monte_carlo": {"n": 1_000_000}, "importancia": {"n": 50_000}})
    for metodo, alvo in esperado.items():
        r = res[metodo]
        if "cv_pf" in r.detalhes:  # simulação
            erro = np.hypot(r.cv_pf * r.pf, alvo.get("cv_pf", 0.0) * alvo["pf"])
            assert abs(r.pf - alvo["pf"]) <= 3 * erro, (metodo, r.pf, alvo)
            continue
        for chave, valor in alvo.items():
            assert getattr(r, chave) == pytest.approx(valor, rel=tol), (metodo, chave)


def test_cv_da_pf_e_numero_de_simulacoes():
    """Seção 7.4 (N = 10, 100 e 1000) e prova, problema 1, itens 4 e 5."""
    for n, pf, cv in [(10, 0.30, 0.483), (100, 0.41, 0.120), (1000, 0.438, 0.036),
                      (200, 0.12, 0.191)]:
        assert np.sqrt((1 - pf) / (n * pf)) == pytest.approx(cv, rel=0.01)
        assert n_necessario(pf, cv) == pytest.approx(n, rel=0.02, abs=1)
    assert n_necessario(0.12, 0.05) == pytest.approx(2933, abs=1)
