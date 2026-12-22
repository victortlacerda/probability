"""Servidor local do app de Aoki."""
from __future__ import annotations

import base64
import re
import urllib.parse
from pathlib import Path

from geotecnia.estaqueamento import ler_csv, validar
from relatorio import gerar

from ..comum import servidor as base
from ..comum.servidor import RESULTADOS, Servidor  # noqa: F401
from . import analise as A
from .memoria import montar


def _csv(d):
    nome = d["tabela"]
    if nome not in A.eq.COLUNAS:
        raise ValueError("Tabela desconhecida.")
    df = ler_csv(base64.b64decode(d["conteudo"]))
    df.columns = [str(c).strip().lower() for c in df.columns]
    ordem = A.eq.COLUNAS[nome] + (["comprimento"] if nome == "estacas" and "comprimento" in df else [])
    validar(df, nome)
    df = df.dropna(how="all").fillna("")
    return {"linhas": [ordem, *df[ordem].values.tolist()]}


def _memoria(d):
    c = A.analisar(d)
    nome = re.sub(r"[^\w\-]+", "_", str(c.p["obra"])).strip("_")[:60] or "projeto"
    arqs = gerar(montar(c), RESULTADOS / nome)
    return {k: "/resultados/" + urllib.parse.quote(f"{nome}/{a.name}") for k, a in arqs.items() if k in ("pdf", "docx", "html")}


class Tratador(base.TratadorBase):
    interface = Path(__file__).with_name("interface")
    POST = {"/api/calcular": lambda d: A.para_tela(A.analisar(d)), "/api/memoria": _memoria, "/api/formulas": A.formulas, "/api/csv": _csv}
    GET = {"/api/esquema": A.esquema, "/api/exemplo": A.exemplo}


def servir(porta=8793, abrir=True):
    """Abre a interface no navegador e atende até a janela ser fechada."""
    base.servir(Tratador, porta, abrir)
