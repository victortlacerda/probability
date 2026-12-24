"""Ligação da superfície de resposta com as automações do Slide e do PLAXIS (Fase 10).

O repositório dados-sim-estab-taludes tem uma fila (SQLite) e um painel, ``CONTROLE.bat``, que roda Slide e PLAXIS
em segundo plano. Aqui cada ponto do planejamento vira um caso dessa fila:

1. :func:`caso_homogeneo` monta o talude no formato da fila;
2. :meth:`FilaTaludes.enviar` grava ``experimentos/<nome>.json`` e pede ao painel para inserir e rodar;
3. :meth:`FilaTaludes.resultados` lê os fatores de segurança (FS) na mesma ordem dos casos.

Os casos ficam na camada R do banco sintético, ao lado das outras.
"""
from __future__ import annotations

import hashlib
import json
import math
import re
import time
from pathlib import Path

import numpy as np

from .bishop import fs_bishop

PROGRAMAS = {"slide2": "Slide", "plaxis2d": "PLAXIS 2D"}
METODOS_SLIDE = {"spencer": "Spencer", "gle/morgenstern-price": "Morgenstern-Price", "bishop simplified": "Bishop simplificado",
                 "janbu corrected": "Janbu corrigido", "janbu simplified": "Janbu simplificado", "ordinary/fellenius": "Fellenius"}
VARIAVEIS = ("c", "phi", "gama", "hw")


def caso_homogeneo(H, beta, c, phi, gama, hw=None, delta_sat=2.0, E=30000.0, nu=0.3) -> dict:
    """Talude homogêneo no formato da fila. ``hw``: altura do nível d'água na crista acima do pé (m).

    ``slide_gsat`` faz o Slide usar o peso saturado abaixo do nível d'água, como o PLAXIS.
    """
    H, c, phi, gama = float(H), float(c), float(phi), float(gama)
    if not (H > 0 and 0 < beta < 90 and c > 0 and 0 < phi < 90 and gama > 0):
        raise ValueError("Talude inválido: confira altura, inclinação, coesão, ângulo de atrito e peso específico.")
    p = {"H": H, "beta": float(beta), "camadas": [{"material": "solo", "topo": None}],
         "materiais": {"solo": {"nome": "solo", "gamma": round(gama, 4), "gamma_sat": round(gama + delta_sat, 4),
                                "c": round(c, 4), "phi": round(phi, 4), "E": E, "nu": nu}}, "na": None, "slide_gsat": True}
    if hw is not None:
        if not 0 <= hw <= H * (1 + 1e-9):
            raise ValueError("O nível d'água precisa ficar entre o pé e a crista.")
        h = round(min(float(hw), H), 4)
        p["na"] = {"hw": h, "hw_rel": round(h / H, 6)}
    return p


def id_caso(params: dict) -> str:
    """Identificador do caso, igual ao da fila (``geo.casos.id_caso``)."""
    return hashlib.sha1(json.dumps(params, sort_keys=True, separators=(",", ":")).encode()).hexdigest()[:16]


def fs_do_caso(p: dict) -> float:
    """Fator de segurança (FS) do mesmo caso pelo Bishop próprio (:mod:`geotecnia.bishop`)."""
    m = p["materiais"]["solo"]
    return fs_bishop(p["H"], p["beta"], m["c"], m["phi"], m["gamma"], m["gamma_sat"], p["na"]["hw"] if p["na"] else None)


def fs_da_linha(linha: dict, metodo: str = "spencer") -> float:
    """FS de uma linha de resultado; ``nan`` se o cálculo falhou ou não achou superfície."""
    fs = linha.get("fs")
    if isinstance(fs, dict):
        fs = fs.get(metodo)
    return float(fs) if fs is not None and math.isfinite(fs) and fs > 0 else math.nan


def _nome(nome):
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,60}", nome):
        raise ValueError("O nome do estudo só pode ter letras sem acento, números, hífen e sublinhado.")
    return nome


class FilaTaludes:
    """Fala com o painel do lote (``CONTROLE.bat`` aberto) pela pasta do repositório dados-sim-estab-taludes."""

    def __init__(self, pasta):
        self.pasta = Path(pasta)
        if not (self.pasta / "controle.py").is_file():
            raise ValueError(f"Não achei o painel do lote (controle.py) em {self.pasta}.")
        if not (self.pasta / "geo" / "experimentos.py").is_file():
            raise ValueError("O lote ainda não aceita experimentos. Copie os arquivos de integracao/dados-sim-estab-taludes.")

    def comando(self, linha: str, espera: float = 120.0) -> str:
        """Manda uma ordem ao painel e devolve a resposta."""
        nome = f"rsm_{time.time_ns()}.txt"
        pasta = self.pasta / "comandos"
        pasta.mkdir(exist_ok=True)
        tmp = pasta / (nome + ".tmp")
        tmp.write_text(linha, encoding="utf-8")
        tmp.replace(pasta / nome)
        resp, fim = pasta / f"resposta_{nome}", time.time() + espera
        while time.time() < fim:
            if resp.is_file():
                txt = resp.read_text(encoding="utf-8", errors="replace").strip()
                if "\n" in txt:
                    return txt.split("\n", 1)[1]
            time.sleep(0.5)
        (pasta / nome).unlink(missing_ok=True)
        raise ValueError("O painel do lote não respondeu. Abra o CONTROLE.bat e deixe a janela aberta.")

    def enviar(self, nome: str, casos: list, execucoes: dict, prioridade: int = 40, rodar: bool = True) -> None:
        """Põe os casos na fila. ``execucoes``: ex. ``{"slide2": ["circular"], "plaxis2d": ["psi0"]}``."""
        gravar_experimento(self.pasta / "experimentos", nome, casos, execucoes, prioridade)
        r = self.comando(f"experimento inserir {nome}")
        if "código 0" not in r:
            raise ValueError(f"O painel não aceitou o experimento: {r}")
        if rodar:
            for sw in execucoes:
                self.comando(f"worker {sw}")

    def resultados(self, nome: str) -> dict:
        """Situação atual do experimento: ``contagem`` e ``linhas``."""
        r = self.comando(f"experimento exportar {_nome(nome)}")
        if "código 0" not in r:
            raise ValueError(f"O painel não exportou o experimento: {r}")
        return json.loads((self.pasta / "experimentos" / f"{nome}_resultados.json").read_text(encoding="utf-8"))


def gravar_experimento(pasta, nome: str, casos: list, execucoes: dict, prioridade: int = 40) -> Path:
    """Grava ``<nome>.json`` com os casos a rodar."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    arq = pasta / f"{_nome(nome)}.json"
    arq.write_text(json.dumps({"prioridade": prioridade, "casos": [{"params": p, "execucoes": execucoes} for p in casos]}), encoding="utf-8")
    return arq


def fs_dos_casos(resultado: dict, casos: list, software: str, variante: str, metodo: str = "spencer") -> np.ndarray:
    """Fatores de segurança (FS) na ordem de ``casos``; ``nan`` onde falta ou falhou."""
    por_id = {(l["id"], l["software"], l["variante"]): l for l in resultado["linhas"]}
    vazio = {"fs": None}
    return np.array([fs_da_linha(por_id.get((id_caso(p), software, variante), vazio), metodo) for p in casos])
