"""Servidor local do app de Monte Carlo de cenários."""
from __future__ import annotations

import json
import re
import urllib.parse
from pathlib import Path

from relatorio import gerar

from ..comum import servidor as base
from ..comum.servidor import RESULTADOS, Servidor  # noqa: F401
from . import analise as A
from .memoria import montar

_ULTIMA: dict = {}  # última análise, para trocar de vista e exportar sem simular de novo


def _contexto(projeto):
    chave = json.dumps(projeto, sort_keys=True, ensure_ascii=False)
    if _ULTIMA.get("chave") != chave:
        c = A.analisar(projeto)
        _ULTIMA.update(chave=chave, c=c)
    return _ULTIMA["c"]


def _calcular(d):
    c = _contexto(d["projeto"])
    return {**A.para_tela(c), "vista": A.vista(c, d.get("verificacao"), int(d.get("cenario") or 0))}


def _pasta(c):
    nome = re.sub(r"[^\w\-]+", "_", str(c.p["obra"])).strip("_")[:60] or "projeto"
    p = RESULTADOS / nome
    p.mkdir(parents=True, exist_ok=True)
    return nome, p


def _exportar(d):
    """Memória (PDF, Word e HTML), amostras e resumo em CSV e configuração em JSON."""
    c = _contexto(d["projeto"])
    nome, pasta = _pasta(c)
    url = lambda a: "/resultados/" + urllib.parse.quote(f"{nome}/{a}")
    if d.get("tipo") == "memoria":
        arqs = gerar(montar(c, d.get("verificacao")), pasta)
        return {k: url(a.name) for k, a in arqs.items()}
    out = {"resumo": "resumo.csv", "configuracao": "configuracao.json"}
    (pasta / out["resumo"]).write_bytes(A.resumo_csv(c))
    (pasta / out["configuracao"]).write_bytes(A.configuracao(c))
    for velho in pasta.glob("amostras_*.csv"):
        velho.unlink()
    am = []
    for i, r in enumerate(c.resultados):
        arq = f"amostras_{i}_{re.sub(r'[^A-Za-z0-9]+', '_', _sem_acento(r.nome)).strip('_')[:40]}.csv"
        (pasta / arq).write_bytes(A.amostras_csv(c, i))
        am.append([r.nome, url(arq), min(r.n, A.CSV_MAX), r.n])
    return {**{k: url(v) for k, v in out.items()}, "amostras": am}


def _sem_acento(s):
    import unicodedata
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()


class Tratador(base.TratadorBase):
    interface = Path(__file__).with_name("interface")
    GET = {"/api/esquema": A.esquema}
    POST = {"/api/calcular": _calcular, "/api/exportar": _exportar, "/api/formula": A.variaveis_da_formula, "/api/dados": A.ajustar_dados,
            "/api/importar": A.importar_variaveis, "/api/vies": A.vies_da_estaca}


def servir(porta=8794, abrir=True):
    """Abre a interface no navegador e atende até a janela ser fechada."""
    base.servir(Tratador, porta, abrir)
