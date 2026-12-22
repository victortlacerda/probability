"""Fórmula escrita pelo usuário, avaliada com segurança e em vetores.

Aceita atribuições intermediárias, uma por linha, e uma expressão final (ou ``FS = ...``)::

    q = (G + Q) / (B * L)
    FS = qu / q

Só entram operações aritméticas, comparações e as funções de :data:`FUNCOES`. Nada de atributos,
índices, importações ou chamadas a outros nomes. ``^`` é potência. Decimal com vírgula é aceito se
os argumentos das funções forem separados por ponto e vírgula.
"""
from __future__ import annotations

import ast
import re

import numpy as np

FUNCOES = {
    "sen": np.sin, "sin": np.sin, "cos": np.cos, "tan": np.tan, "tg": np.tan, "arctan": np.arctan, "atan": np.arctan,
    "arcsen": np.arcsin, "arccos": np.arccos, "rad": np.radians, "graus": np.degrees, "exp": np.exp, "ln": np.log,
    "log10": np.log10, "raiz": np.sqrt, "sqrt": np.sqrt, "abs": np.abs, "min": lambda *a: _dobra(np.minimum, a),
    "max": lambda *a: _dobra(np.maximum, a), "se": np.where,
}
CONSTANTES = {"pi": np.pi}
_BIN = {ast.Add: np.add, ast.Sub: np.subtract, ast.Mult: np.multiply, ast.Div: np.divide, ast.Pow: np.power}
_CMP = {ast.Lt: np.less, ast.LtE: np.less_equal, ast.Gt: np.greater, ast.GtE: np.greater_equal}
_ARGS = {"se": (3, 3), "min": (2, 20), "max": (2, 20)}


def _dobra(f, a):
    r = a[0]
    for x in a[1:]:
        r = f(r, x)
    return r


class Formula:
    """Fórmula compilada. ``f.variaveis`` lista as entradas; ``f(**valores)`` avalia.

    >>> f = Formula("S = G + Q\\nR / S")
    >>> f.variaveis
    ['G', 'Q', 'R']
    >>> float(f(R=300, G=100, Q=50))
    2.0
    """

    def __init__(self, texto: str):
        self.texto = texto.strip()
        if not self.texto:
            raise ValueError("Escreva a fórmula do fator de segurança (FS).")
        if len(self.texto) > 5000:
            raise ValueError("Fórmula longa demais (máximo de 5.000 caracteres).")
        fonte = self.texto
        if ";" in fonte:
            fonte = re.sub(r"(?<=\d),(?=\d)", ".", fonte).replace(";", ",")
        fonte = "\n".join(linha.strip() for linha in fonte.replace("^", "**").splitlines())
        try:
            corpo = ast.parse(fonte).body
        except (SyntaxError, ValueError, RecursionError) as e:
            linha = getattr(e, "lineno", None)
            raise ValueError("Não entendi a fórmula" + (f" na linha {linha}" if linha else "") + ". Confira parênteses e operadores.") from None
        if not corpo:
            raise ValueError("Escreva a fórmula do fator de segurança (FS).")
        self.passos, definidas, self.variaveis = [], set(), []
        for k, c in enumerate(corpo):
            if isinstance(c, ast.Assign) and len(c.targets) == 1 and isinstance(c.targets[0], ast.Name):
                nome, no = c.targets[0].id, c.value
            elif isinstance(c, ast.Expr) and k == len(corpo) - 1:
                nome, no = "FS", c.value
            else:
                raise ValueError(f"Linha {c.lineno}: use 'nome = expressão'. Só a última linha pode ser uma expressão sozinha.")
            if nome in FUNCOES or nome in CONSTANTES:
                raise ValueError(f"'{nome}' é nome reservado. Escolha outro.")
            self._conferir(no, definidas)
            if nome in self.variaveis:
                raise ValueError(f"'{nome}' é usada antes de ser calculada na linha {c.lineno}.")
            definidas.add(nome)
            self.passos.append((nome, no))
        if not self.variaveis:
            raise ValueError("A fórmula não tem nenhuma variável.")
        if len(self.variaveis) > 30:
            raise ValueError("A fórmula tem variáveis demais (máximo de 30).")

    def _conferir(self, no, definidas):
        if isinstance(no, ast.Constant) and isinstance(no.value, (int, float)) and not isinstance(no.value, bool):
            return
        if isinstance(no, ast.Name):
            if no.id in FUNCOES:
                raise ValueError(f"A função '{no.id}' precisa de parênteses.")
            if no.id not in CONSTANTES and no.id not in definidas and no.id not in self.variaveis:
                self.variaveis.append(no.id)
            return
        if isinstance(no, ast.BinOp) and type(no.op) in _BIN:
            filhos = [no.left, no.right]
        elif isinstance(no, ast.UnaryOp) and isinstance(no.op, (ast.USub, ast.UAdd)):
            filhos = [no.operand]
        elif isinstance(no, ast.Compare) and len(no.ops) == 1 and type(no.ops[0]) in _CMP:
            filhos = [no.left, no.comparators[0]]
        elif isinstance(no, ast.Call) and isinstance(no.func, ast.Name) and not no.keywords:
            if no.func.id not in FUNCOES:
                raise ValueError(f"Função desconhecida: '{no.func.id}'. Use: {', '.join(FUNCOES)}.")
            a, b = _ARGS.get(no.func.id, (1, 1))
            if not a <= len(no.args) <= b:
                raise ValueError(f"A função '{no.func.id}' recebeu {len(no.args)} argumentos. Se usou vírgula decimal, separe os argumentos com ponto e vírgula.")
            filhos = no.args
        elif isinstance(no, ast.Tuple):
            raise ValueError("Use ponto como separador decimal na fórmula, por exemplo 0.5.")
        else:
            raise ValueError("A fórmula tem um elemento não permitido. Use só operações, parênteses e as funções da lista.")
        for f in filhos:
            self._conferir(f, definidas)

    def _valor(self, no, v):
        if isinstance(no, ast.Constant):
            return float(no.value)
        if isinstance(no, ast.Name):
            return CONSTANTES[no.id] if no.id in CONSTANTES else v[no.id]
        if isinstance(no, ast.BinOp):
            return _BIN[type(no.op)](self._valor(no.left, v), self._valor(no.right, v))
        if isinstance(no, ast.UnaryOp):
            x = self._valor(no.operand, v)
            return np.negative(x) if isinstance(no.op, ast.USub) else x
        if isinstance(no, ast.Compare):
            return _CMP[type(no.ops[0])](self._valor(no.left, v), self._valor(no.comparators[0], v))
        return FUNCOES[no.func.id](*[self._valor(a, v) for a in no.args])

    def avaliar(self, **valores) -> dict:
        """Todos os valores intermediários e o resultado, na chave ``FS``."""
        v = {k: np.asarray(valores[k], float) for k in self.variaveis}
        with np.errstate(all="ignore"):
            for nome, no in self.passos:
                v[nome] = self._valor(no, v)
        v["FS"] = v[self.passos[-1][0]]
        return v

    def __call__(self, **valores):
        return self.avaliar(**valores)["FS"]
