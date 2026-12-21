"""Ponto de entrada único: :func:`analisar` roda vários métodos e compara."""
from __future__ import annotations

from .form import form
from .importancia import amostragem_importancia
from .momentos import fosm, pem
from .monte_carlo import monte_carlo
from .problema import Problema, ResultadoMetodo

METODOS = {
    "fosm": fosm,
    "pem": pem,
    "form": form,
    "monte_carlo": monte_carlo,
    "importancia": amostragem_importancia,
}
_SINONIMOS = {"mc": "monte_carlo", "montecarlo": "monte_carlo", "aform": "form",
              "is": "importancia", "amostragem_importancia": "importancia",
              "rosenblueth": "pem"}


class Resultado:
    """Resultados de :func:`analisar`, um por método.

    Acesso: ``res['form']``, ``res.form``, ``res.metodos`` (dict) ou iteração.
    """

    def __init__(self, problema: Problema, metodos: dict):
        self.problema = problema
        self.metodos: dict[str, ResultadoMetodo] = metodos

    def __getitem__(self, chave) -> ResultadoMetodo:
        return self.metodos[_SINONIMOS.get(chave, chave)]

    def __getattr__(self, nome):
        m = self.__dict__.get("metodos", {})
        nome = _SINONIMOS.get(nome, nome)
        if nome in m:
            return m[nome]
        raise AttributeError(nome)

    def __iter__(self):
        return iter(self.metodos.values())

    def tabela(self) -> str:
        """Tabela de texto com β, pf, avaliações de g e tempo de cada método."""
        cab = f"{'Método':<28} {'β':>8} {'pf':>11} {'aval. g':>9} {'tempo (s)':>10}  observação"
        linhas = [cab, "-" * len(cab)]
        for r in self.metodos.values():
            obs = ""
            if "cv_pf" in r.detalhes:
                lo, hi = r.ic
                obs = f"CV(pf)={r.cv_pf:.3f}; IC95%=[{lo:.3e}, {hi:.3e}]"
            elif r.metodo == "FORM":
                obs = f"{r.iteracoes} iterações" + ("" if r.convergiu else " (NÃO convergiu)")
            elif "desvio_g" in r.detalhes:
                obs = f"μg={r.media_g:.4g}; σg={r.desvio_g:.4g}"
            if r.detalhes.get("aviso"):
                obs += f" [{r.aviso}]"
            linhas.append(f"{r.metodo:<28} {r.beta:>8.4f} {r.pf:>11.4e} "
                          f"{r.n_avaliacoes:>9d} {r.tempo:>10.3f}  {obs}")
        return "\n".join(linhas)

    def dataframe(self):
        """Mesma tabela como ``pandas.DataFrame`` (requer pandas)."""
        import pandas as pd
        return pd.DataFrame([{"metodo": r.metodo, "beta": r.beta, "pf": r.pf,
                              "avaliacoes": r.n_avaliacoes, "tempo_s": r.tempo}
                             for r in self.metodos.values()])

    def __repr__(self):
        return self.tabela()


def analisar(g, variaveis: dict, metodos=("fosm", "pem", "form", "monte_carlo"),
             correlacao=None, limite: float = 0.0, semente=None,
             opcoes: dict | None = None, vetorizada: bool | None = None) -> Resultado:
    """Analisa a confiabilidade de ``g`` por vários métodos.

    Parâmetros
    ----------
    g : callable
        Função de desempenho, ex. ``lambda R, S: R - S``. Os nomes dos argumentos
        devem ser as chaves de ``variaveis``. Falha quando ``g < limite``.
    variaveis : dict[str, Variavel]
    metodos : sequência de str
        Entre ``'fosm'``, ``'pem'``, ``'form'``, ``'monte_carlo'`` e ``'importancia'``.
    correlacao : dict ou array, opcional
        Ex.: ``{('c', 'phi'): -0.5}``.
    limite : float
        0 para margem de segurança; 1 se ``g`` for um fator de segurança (FS).
    semente : int, opcional
        Semente dos métodos de simulação (resultados reprodutíveis).
    opcoes : dict, opcional
        Argumentos extras por método, ex. ``{'monte_carlo': {'n': 10**6}}``.
    vetorizada : bool, opcional
        Ver :class:`nucleo.problema.FuncaoDesempenho`.

    Retorna
    -------
    Resultado

    Exemplos
    --------
    >>> from nucleo import Variavel, analisar
    >>> R = Variavel('normal', media=1200, cv=0.30)
    >>> S = Variavel('normal', media=600, cv=0.10)
    >>> res = analisar(lambda R, S: R - S, {'R': R, 'S': S}, metodos=['fosm', 'form'])
    >>> print(f"{res['form'].beta:.4f}")
    1.6440
    """
    opcoes = dict(opcoes or {})
    prob = Problema(g, variaveis, correlacao, limite, vetorizada)
    saida: dict[str, ResultadoMetodo] = {}
    for nome in metodos:
        chave = _SINONIMOS.get(nome.lower(), nome.lower())
        if chave not in METODOS:
            raise ValueError(f"Método desconhecido: {nome!r}. Use {list(METODOS)}.")
        kw = dict(opcoes.get(chave, {}))
        if chave in ("monte_carlo", "importancia") and "rng" not in kw:
            kw["rng"] = semente
        if chave == "importancia" and "u_centro" not in kw and "form" in saida:
            kw["u_centro"] = saida["form"].u_estrela
        saida[chave] = METODOS[chave](prob, **kw)
    return Resultado(prob, saida)
