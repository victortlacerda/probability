r"""Monte Carlo de cenários para qualquer fórmula de fator de segurança (Fase 4).

O motor recebe uma função que devolve um ou mais fatores de segurança (FS), as entradas (número fixo ou
:class:`~nucleo.distribuicoes.Variavel`), as correlações e os cenários. Todos os cenários usam as **mesmas**
normais padrão sorteadas, então a diferença entre eles vem só do cenário.

Para cada cenário e cada verificação:

1. começa com ``n_inicial`` simulações e aumenta até :math:`CV(\hat p_f) \le` ``cv_alvo``;
2. se isso exigir mais que ``n_max`` simulações, troca para amostragem por importância centrada no ponto de projeto
   do FORM (um centro por modo de falha, no conjunto);
3. guarda a distribuição do FS, a probabilidade de FS < 1 (pf) e a de FS menor que o mínimo da norma;
4. mede a sensibilidade: tornado entre os quantis de 10% e 90% e correlação de postos de Spearman.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import stats

from .distribuicoes import Variavel
from .form import form
from .importancia import amostragem_importancia
from .monte_carlo import beta_de_pf, intervalo_clopper_pearson
from .problema import Problema

BLOCO = 10_000
GUARDAR_X = 100_000
ACOES = ("fixar", "media", "vezes", "cv")
CONJUNTO = "Conjunto (qualquer verificação)"


@dataclass
class Cenario:
    """Nome e lista de mudanças ``(entrada, ação, valor)`` sobre o caso base.

    Ações: ``fixar`` (valor certo), ``media`` (nova média, mesmo CV), ``vezes`` (multiplica a média, mesmo CV) e
    ``cv`` (novo coeficiente de variação). Nas entradas fixas, ``media`` e ``vezes`` mudam o valor.
    """
    nome: str
    mudancas: list = field(default_factory=list)

    def aplicar(self, entradas: dict) -> dict:
        """Entradas do cenário."""
        out = dict(entradas)
        for nome, acao, valor in self.mudancas:
            if nome not in out:
                raise ValueError(f"Cenário '{self.nome}': a entrada '{nome}' não existe neste modelo.")
            if acao not in ACOES:
                raise ValueError(f"Cenário '{self.nome}': ação desconhecida ('{acao}').")
            v, valor = out[nome], float(valor)
            if acao == "fixar":
                out[nome] = valor
            elif isinstance(v, Variavel):
                m, cv = v.media, v.cv
                m, cv = {"media": (valor, cv), "vezes": (m * valor, cv), "cv": (m, valor)}[acao]
                out[nome] = Variavel(v.tipo, m, cv, nome=nome) if cv > 0 else m
            elif acao == "cv":
                raise ValueError(f"Cenário '{self.nome}': '{nome}' é valor fixo e não tem coeficiente de variação (CV).")
            else:
                out[nome] = valor if acao == "media" else v * valor
        return out


@dataclass
class ResultadoSaida:
    """Resultado de uma verificação (um FS) em um cenário."""
    nome: str
    fs_min: float | None
    fs_medios: float          # FS com todas as entradas na média
    amostra: np.ndarray       # FS de cada simulação
    media: float
    desvio: float
    q05: float
    q95: float
    pf: float
    cv_pf: float
    ic: tuple
    metodo: str               # 'Monte Carlo' ou 'Amostragem por importância'
    n: int                    # simulações do método que deu a pf
    falhas: int               # falhas no Monte Carlo
    p_norma: float | None     # P(FS < FS mínimo)
    tornado: list             # (entrada, FS no quantil de 10%, FS no quantil de 90%), da maior para a menor variação
    postos: dict              # correlação de Spearman entre cada entrada e o FS
    convergencia: dict
    avisos: list

    @property
    def beta(self) -> float:
        r"""Índice de confiabilidade :math:`\beta = -\Phi^{-1}(p_f)`."""
        return beta_de_pf(self.pf)

    @property
    def convergiu(self) -> bool:
        return self.metodo != "Monte Carlo" or np.isfinite(self.cv_pf)


@dataclass
class ResultadoCenario:
    """Resultados de um cenário, uma :class:`ResultadoSaida` por verificação."""
    nome: str
    entradas: dict
    saidas: dict
    X: dict                   # primeiras amostras das entradas aleatórias do cenário
    z: dict                   # normais padrão correlacionadas da 1ª simulação
    n: int
    cortes: dict              # fração de valores levados ao limite físico, por entrada


class Motor:
    """Monte Carlo de cenários.

    Parâmetros
    ----------
    funcao : callable
        Recebe as entradas por nome (vetores ou números) e devolve ``{verificação: FS}``.
    entradas : dict
        ``{nome: número ou Variavel}``.
    saidas : dict
        ``{verificação: FS mínimo da norma ou None}``, com as chaves devolvidas por ``funcao``.
    correlacao : dict, opcional
        ``{('c', 'phi'): -0.5}``. Pares com entrada fixa são ignorados.
    limites : dict, opcional
        ``{nome: (mínimo, máximo)}`` físicos. Amostras fora são levadas ao limite e contadas em ``cortes``.

    Exemplos
    --------
    >>> m = Motor(lambda R, S: {'FS': R / S}, {'R': Variavel('lognormal', 1200, 0.3), 'S': 600.0}, {'FS': 2.0})
    >>> base, forte = m.simular([Cenario('Solo melhor', [('R', 'vezes', 1.5)])])
    >>> bool(forte.saidas['FS'].pf < base.saidas['FS'].pf)
    True
    """

    def __init__(self, funcao, entradas: dict, saidas: dict, correlacao: dict | None = None, limites: dict | None = None,
                 semente: int = 2026, n_inicial: int = 10_000, n_max: int = 500_000, cv_alvo: float = 0.10):
        if not n_max >= n_inicial >= 1000:
            raise ValueError("Use pelo menos 1.000 simulações iniciais e um máximo maior ou igual a elas.")
        if not 0 < cv_alvo < 1:
            raise ValueError("O coeficiente de variação (CV) alvo da probabilidade de falha deve ficar entre 0 e 1.")
        self.funcao, self.entradas, self.fs_min = funcao, dict(entradas), dict(saidas)
        self.correlacao, self.limites = dict(correlacao or {}), dict(limites or {})
        self.semente, self.n_inicial, self.n_max, self.cv_alvo = int(semente), int(n_inicial), int(n_max), float(cv_alvo)
        self._blocos: list = []

    # ------------------------------------------------------------ apoio
    def avaliar(self, entradas: dict) -> dict:
        """FS de cada verificação para um conjunto de valores, com o conjunto quando há mais de uma."""
        d = self.funcao(**entradas)
        out = {k: np.asarray(d[k], float) for k in self.fs_min}
        if len(out) > 1:
            out[CONJUNTO] = np.minimum.reduce(np.broadcast_arrays(*out.values()))
        return out

    def _normais(self, n, d):
        """Primeiras n linhas da mesma sequência de normais, para qualquer cenário."""
        while len(self._blocos) * BLOCO < n:
            self._blocos.append(np.random.default_rng([self.semente, len(self._blocos)]).standard_normal((BLOCO, d)))
        return np.concatenate(self._blocos[: -(-n // BLOCO)])[:n]

    def _medias(self, entradas):
        return {k: v.media if isinstance(v, Variavel) else float(v) for k, v in entradas.items()}

    def simular(self, cenarios=(), nome_base: str = "Caso base") -> list[ResultadoCenario]:
        """Roda o caso base e os cenários. O primeiro item da lista é o caso base."""
        lista = [Cenario(nome_base), *cenarios]
        casos = [(c, c.aplicar(self.entradas)) for c in lista]
        # uma coluna por entrada aleatória em qualquer cenário: a mesma entrada usa sempre os mesmos sorteios
        colunas = [k for k in self.entradas if any(isinstance(e[k], Variavel) for _, e in casos)]
        if not colunas:
            raise ValueError("Defina pelo menos uma variável aleatória. Com todas fixas, o fator de segurança (FS) é um só.")
        self._blocos = []
        return [self._cenario(c, e, colunas, casos) for c, e in casos]

    def _cenario(self, cen, entradas, colunas, casos):
        fixas = {k: float(v) for k, v in entradas.items() if not isinstance(v, Variavel)}
        ativas = [k for k in colunas if k not in fixas]
        # coluna fixada neste cenário mantém a distribuição de outro caso só para preservar os sorteios das correlacionadas
        dist = {k: entradas[k] if k in ativas else next(e[k] for _, e in casos if isinstance(e[k], Variavel)) for k in colunas}
        cor = {p: r for p, r in self.correlacao.items() if p[0] in colunas and p[1] in colunas and r}

        def completar(col):
            v = {k: x for k, x in col.items() if k in ativas}
            for k in ativas:
                lo, hi = self.limites.get(k, (None, None))
                if lo is not None or hi is not None:
                    v[k] = np.clip(v[k], lo, hi)
            return {**fixas, **v}

        def fs(col):
            r = self.avaliar(completar(col))
            n = len(next(iter(col.values())))
            r = {k: np.broadcast_to(x, (n,)) for k, x in r.items()}
            for k, x in r.items():
                ruim = ~np.isfinite(x)
                if ruim.any():
                    i = int(np.argmax(ruim))
                    val = "; ".join(f"{a} = {float(np.broadcast_to(b, (n,))[i]):.4g}" for a, b in completar(col).items())
                    raise ValueError(f"Cenário '{cen.nome}': {k} não pôde ser calculado em {int(ruim.sum())} de {n} simulações "
                                     f"(divisão por zero ou raiz de número negativo). Primeiro caso: {val}.")
            return r

        nomes_s = list(self.fs_min) + ([CONJUNTO] if len(self.fs_min) > 1 else [])
        probs = {s: Problema(lambda _s=s, **kw: fs(kw)[_s], dist, cor, limite=1.0, vetorizada=True) for s in nomes_s}
        nataf = probs[nomes_s[0]].nataf
        F = {s: [] for s in nomes_s}
        X, feito, alvo, cortes = [], 0, self.n_inicial, dict.fromkeys(ativas, 0)
        while True:
            U = self._normais(alvo, len(colunas))[feito:]
            x = nataf.u_para_x(U)
            col = {k: x[:, i] for i, k in enumerate(colunas)}
            for k in ativas:
                lo, hi = self.limites.get(k, (None, None))
                cortes[k] += int(np.sum((x[:, colunas.index(k)] < (-np.inf if lo is None else lo)) | (x[:, colunas.index(k)] > (np.inf if hi is None else hi))))
            for s, v in fs(col).items():
                F[s].append(np.array(v))
            if feito < GUARDAR_X:
                c = completar(col)
                X.append(np.column_stack([np.broadcast_to(c[k], (len(x),)) for k in ativas])[: GUARDAR_X - feito] if ativas else np.empty((len(x), 0)))
            feito = alvo
            falhas = {s: int(sum(np.sum(b < 1) for b in F[s])) for s in nomes_s}
            # simulações necessárias, com 10% de folga; as que passam do máximo vão para a amostragem por importância
            pede = {s: 1.1 * (feito - f) / (self.cv_alvo ** 2 * f) if f else np.inf for s, f in falhas.items()}
            faltam = [q for s, q in pede.items() if q <= self.n_max * 1.1 and falhas[s] and self._cv(falhas[s], feito) > self.cv_alvo]
            if feito >= self.n_max or not faltam:
                break
            alvo = int(min(self.n_max, max(2 * feito, max(faltam))))
        X = np.concatenate(X)
        Xd = {k: X[:, i] for i, k in enumerate(ativas)}
        medias = self._medias(entradas)
        fs_med = {k: float(v) for k, v in self.avaliar(medias).items()}
        torn = self._tornado(entradas, ativas, medias)
        centros, saidas = {}, {}
        for s in nomes_s:
            f = np.concatenate(F[s])
            saidas[s] = self._resumir(s, f, falhas[s], fs_med[s], torn[s], Xd, probs, nataf, centros, len(colunas))
        if len(self.fs_min) > 1:
            ruim = np.zeros(feito, bool)
            for s, m in self.fs_min.items():
                if m is not None:
                    ruim |= saidas[s].amostra < m
            saidas[CONJUNTO].p_norma = float(ruim.mean()) if any(m is not None for m in self.fs_min.values()) else None
        z1 = self._normais(1, len(colunas)) @ nataf.L.T
        return ResultadoCenario(cen.nome, entradas, saidas, Xd, {k: float(z1[0, i]) for i, k in enumerate(colunas) if k in ativas},
                                feito, {k: v / feito for k, v in cortes.items()})

    @staticmethod
    def _cv(falhas, n):
        return float(np.sqrt((n - falhas) / (n * falhas))) if falhas else np.inf

    def _tornado(self, entradas, ativas, medias):
        out = {}
        for k in ativas:
            lo, hi = self.limites.get(k, (None, None))
            v = [float(q) if lo is None and hi is None else float(np.clip(q, lo, hi)) for q in entradas[k].ppf([.1, .9])]
            a, b = (self.avaliar({**medias, k: q}) for q in v)
            for s in a:
                out.setdefault(s, []).append((k, float(a[s]), float(b[s])))
        nomes = list(self.fs_min) + ([CONJUNTO] if len(self.fs_min) > 1 else [])
        return {s: sorted(out.get(s, []), key=lambda t: -abs(t[2] - t[1])) for s in nomes}

    def _centro(self, prob, f, d):
        """Ponto de projeto pelo FORM; se não convergir da origem, recomeça da pior simulação."""
        n = min(len(f), len(self._blocos) * BLOCO)
        for u0 in (None, self._normais(n, d)[int(np.argmin(f[:n]))]):
            try:
                r = form(prob, u0=u0)
            except (RuntimeError, FloatingPointError, ValueError):
                continue
            if r.convergiu and r.beta > 0:
                return r.u_estrela
        return None

    def _resumir(self, s, f, falhas, fs_med, tornado, X, probs, nataf, centros, d):
        n, avisos = len(f), []
        pf, cv, ic, metodo, n_pf = falhas / n, self._cv(falhas, n), intervalo_clopper_pearson(falhas, n), "Monte Carlo", n
        # sem simulação que chegue: amostragem por importância
        if cv > self.cv_alvo * 1.02 and np.ptp(f) > 0:  # com FS constante não há o que simular
            if s == CONJUNTO:
                for m in self.fs_min:
                    if m not in centros:
                        centros[m] = self._centro(probs[m], f, d)
                achados = [c for c in centros.values() if c is not None]
                c = np.array(achados) if achados else None
            else:
                c = centros[s] = self._centro(probs[s], f, d)
            if c is not None:
                k = 10_000
                while True:
                    r = amostragem_importancia(probs[s], n=k, u_centro=c, rng=self.semente)
                    if r.cv_pf <= self.cv_alvo / 2 or k >= 160_000:
                        break
                    k *= 4
                if r.pf > 0 and r.cv_pf <= self.cv_alvo:
                    lo, hi = intervalo_clopper_pearson(falhas, n, 0.999)
                    if lo <= r.ic[1] and hi >= r.ic[0]:
                        pf, cv, ic, metodo, n_pf = r.pf, r.cv_pf, r.ic, r.metodo, r.n_simulacoes
                    else:
                        avisos.append("A amostragem por importância não bateu com a simulação direta e foi descartada.")
            if metodo == "Monte Carlo":
                avisos.append(("Nenhuma falha simulada" if not falhas else "Poucas falhas simuladas") + f" em {n} simulações. A probabilidade de falha (pf) "
                              "é incerta: use o limite superior do intervalo de confiança.")
        pontos = np.unique(np.geomspace(100, n, 120).astype(int))
        ac = np.cumsum(f < 1)[pontos - 1] / pontos
        with np.errstate(divide="ignore", invalid="ignore"):
            hcv = np.where(ac > 0, np.sqrt((1 - ac) / (pontos * ac)), np.inf)
        k = min(20_000, n)
        postos = {}
        for nome, x in X.items():
            r = stats.spearmanr(x[:k], f[:k]).statistic if np.ptp(x[:k]) > 0 and np.ptp(f[:k]) > 0 else 0.0
            postos[nome] = float(r)
        m = self.fs_min.get(s)
        q = np.quantile(f, [.05, .95])
        return ResultadoSaida(s, m, fs_med, f, float(f.mean()), float(f.std(ddof=1)), float(q[0]), float(q[1]), float(pf), float(cv), ic, metodo,
                              n_pf, falhas, float(np.mean(f < m)) if m is not None else None, tornado, postos, {"n": pontos, "pf": ac, "cv": hcv}, avisos)
