"""Servidor local do comparador de métodos."""
from __future__ import annotations

import json
import re
import urllib.parse
from pathlib import Path

from relatorio import gerar

from ..comum import servidor as base
from ..comum.servidor import RESULTADOS, Servidor  # noqa: F401
from . import analise as A
from .figuras import animacao
from .memoria import montar

_ULTIMA: dict = {}  # última análise, para trocar de vista e exportar sem calcular de novo


def _contexto(projeto):
    chave = json.dumps(projeto, sort_keys=True, ensure_ascii=False)
    if _ULTIMA.get("chave") != chave:
        c = A.analisar(projeto)
        _ULTIMA.update(chave=chave, c=c)
    return _ULTIMA["c"]


def _calcular(d):
    return A.para_tela(_contexto(d["projeto"]))


def _plano(d):
    return A.plano(_contexto(d["projeto"]), d.get("a"), d.get("b"))


def _exportar(d):
    """Memória (PDF, Word e HTML), animação (GIF) ou resultados (CSV) e configuração (JSON)."""
    c = _contexto(d["projeto"])
    nome = re.sub(r"[^\w\-]+", "_", str(c.p["obra"])).strip("_")[:60] or "projeto"
    pasta = RESULTADOS / nome
    pasta.mkdir(parents=True, exist_ok=True)
    url = lambda a: "/resultados/" + urllib.parse.quote(f"{nome}/{a}")
    if d.get("tipo") == "memoria":
        return {k: url(a.name) for k, a in gerar(montar(c), pasta).items()}
    if d.get("tipo") == "animacao":
        pl = A.plano(c, d.get("a"), d.get("b"))
        if pl is None:
            raise ValueError("Não há animação: o ponto de projeto não foi encontrado ou há só uma variável aleatória.")
        (pasta / "animacao.gif").write_bytes(animacao(pl))
        return {"gif": url("animacao.gif")}
    (pasta / "comparacao.csv").write_bytes(A.resultados_csv(c))
    (pasta / "configuracao.json").write_bytes(A.configuracao(c))
    return {"csv": url("comparacao.csv"), "configuracao": url("configuracao.json")}


class Tratador(base.TratadorBase):
    interface = Path(__file__).with_name("interface")
    GET = {"/api/esquema": A.esquema}
    POST = {"/api/calcular": _calcular, "/api/plano": _plano, "/api/exportar": _exportar, "/api/formula": A.variaveis_da_formula, "/api/importar": A.importar_variaveis}


def servir(porta=8795, abrir=True):
    """Abre a interface no navegador e atende até a janela ser fechada."""
    base.servir(Tratador, porta, abrir)
