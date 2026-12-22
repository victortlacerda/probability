r"""Comparador de métodos de confiabilidade (Fase 5, capítulos 4 e 5).

Resolve o mesmo problema pelo método de primeira ordem pela média (FOSM), pelas estimativas pontuais de
Rosenblueth (PEM), pelo método avançado de primeira ordem (FORM) e por Monte Carlo, e mede o erro e o custo de cada um.

**Referência.** É a simulação de Monte Carlo. Quando a falha é rara demais para a contagem direta, a referência passa
a ser a amostragem por importância, conferida contra a contagem direta.

**De onde vem o erro do FOSM.** A diferença para a referência é separada em três parcelas, com a ajuda de um FORM
auxiliar em que todas as variáveis são trocadas por normais de mesma média e mesmo desvio:

.. math::
   \beta_{FOSM} - \beta_{ref} = \underbrace{(\beta_{FOSM} - \beta_{FORM}^{normal})}_{\text{linearizar na média}}
   + \underbrace{(\beta_{FORM}^{normal} - \beta_{FORM})}_{\text{ignorar a distribuição}}
   + \underbrace{(\beta_{FORM} - \beta_{ref})}_{\text{curvatura da superfície de falha}}

**Fatores parciais (capítulo 9).** Com o ponto de projeto :math:`\mathbf{x}^*`, o fator de cada variável é
:math:`\gamma_i = x_i^*/x_{n,i}`, e :math:`g(\gamma_1 x_{n,1}, \dots, \gamma_n x_{n,n}) = 0`.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
from scipy import stats

from .distribuicoes import Variavel
from .form import form
from .importancia import amostragem_importancia
from .momentos import fosm, pem
from .monte_carlo import beta_de_pf, intervalo_clopper_pearson, monte_carlo, n_necessario
from .problema import Problema, ResultadoMetodo

MAX_PEM = 12
_ERROS = (RuntimeError, FloatingPointError, ValueError, ZeroDivisionError, np.linalg.LinAlgError)


@dataclass
class Linha:
    """Um método na tabela comparativa."""
    chave: str                      # fosm, pem, form ou monte_carlo
    metodo: str
    beta: float | None
    pf: float | None
    n_avaliacoes: int
    erro_beta: float | None = None  # β do método − β de referência
    erro_pf: float | None = None    # (pf do método − pf de referência) / pf de referência
    no_intervalo: bool | None = None
    suficiente: bool | None = None  # |erro_beta| dentro da tolerância
    aviso: str = ""


@dataclass
class Comparacao:
    """Resultado de :func:`comparar`."""
    problema: Problema
    linhas: list
    fosm: ResultadoMetodo
    pem: ResultadoMetodo | None
    form: ResultadoMetodo | None
    monte_carlo: ResultadoMetodo
    referencia: ResultadoMetodo
    ic_beta: tuple                  # intervalo de 95% do β de referência
    parcelas: dict | None           # origem do erro do FOSM
    tolerancia: float
    avisos: list = field(default_factory=list)

    def __getitem__(self, chave) -> Linha:
        return next(x for x in self.linhas if x.chave == chave)

    @property
    def referencia_confiavel(self) -> bool:
        return self.referencia.pf > 0 and self.referencia.cv_pf <= .1

    def tabela(self) -> str:
        """Tabela de texto."""
        cab = f"{'Método':<30}{'β':>9}{'pf':>12}{'aval. g':>10}{'erro β':>9}{'erro pf':>10}"
        f = lambda v, e: "–" if v is None or not np.isfinite(v) else format(v, e)
        out = [cab, "-" * len(cab)]
        for x in self.linhas:
            out.append(f"{x.metodo:<30}{f(x.beta, '.4f'):>9}{f(x.pf, '.3e'):>12}{x.n_avaliacoes:>10}{f(x.erro_beta, '+.3f'):>9}{f(x.erro_pf, '+.1%'):>10}")
        return "\n".join(out)


# ------------------------------------------------------------------ FORM com segunda tentativa
def _form_seguro(problema, algoritmo, u0=None):
    """FORM pelo algoritmo pedido; se não convergir, usa a versão com busca linear. Devolve (resultado ou None, avisos, avaliações gastas)."""
    ev0, avisos = problema.g.n_avaliacoes, []
    for k, m in enumerate([algoritmo] + (["ihlrf"] if algoritmo == "hlrf" else [])):
        try:
            with np.errstate(all="ignore"):
                r = form(problema, u0=u0, metodo=m, max_iter=50 if m == "hlrf" else 100)
        except _ERROS:
            continue
        if r.convergiu and np.isfinite(r.beta):
            if k:
                avisos.append("O algoritmo de Hasofer-Lind-Rackwitz-Fiessler (HL-RF) clássico não convergiu. O resultado é o da versão melhorada (iHL-RF), com busca linear.")
            return r, avisos, problema.g.n_avaliacoes - ev0
    return None, avisos, problema.g.n_avaliacoes - ev0


def _ponto_mais_proximo(problema, beta, semente, n=20_000):
    """Procura falha a uma distância um pouco menor que β. Se achar, o ponto de projeto não é o mais próximo."""
    v = np.random.default_rng([semente, 5]).standard_normal((n, problema.d))
    u = .97 * beta * v / np.linalg.norm(v, axis=1, keepdims=True)
    with np.errstate(all="ignore"):
        g = problema.G_u(u)
    g = np.where(np.isfinite(g), g, np.inf)
    i = int(np.argmin(g))
    return u[i] if g[i] < 0 else None


def _com_normais(problema):
    """O mesmo problema com todas as variáveis normais, de mesma média e mesmo desvio."""
    v = {k: Variavel("normal", x.media, desvio=x.desvio) for k, x in problema.variaveis.items()}
    return Problema(problema.g.g, v, problema.R, problema.limite, problema.g.vetorizada)


def _simular(problema, centros, semente, cv_alvo, n_inicial, n_max):
    """Monte Carlo direto e, se ele não bastar, amostragem por importância."""
    avisos = []
    mc = monte_carlo(problema, n=n_inicial, rng=semente)
    if not np.isfinite(mc.media_g):
        raise ValueError("A função de desempenho não pôde ser calculada em parte das simulações (divisão por zero, raiz ou logaritmo de número negativo). "
                         "Troque a distribuição normal pela lognormal ou reduza a dispersão.")
    if mc.cv_pf > cv_alvo and mc.n_falhas and 1.1 * n_necessario(mc.pf, cv_alvo) <= n_max:
        mc = monte_carlo(problema, n=int(1.1 * n_necessario(mc.pf, cv_alvo)), rng=semente)
    if mc.cv_pf <= 1.1 * cv_alvo or not len(centros):
        if mc.cv_pf > 1.1 * cv_alvo:
            avisos.append("A simulação de Monte Carlo teve poucas falhas e não há ponto de projeto para a amostragem por importância. A referência é incerta.")
        return mc, mc, avisos
    n, k = 0, 20_000
    while True:
        im = amostragem_importancia(problema, n=k, u_centro=np.array(centros), rng=semente)
        n += k
        if im.cv_pf <= cv_alvo or k >= 320_000:
            break
        k *= 4
    im.n_avaliacoes = n
    lo, hi = intervalo_clopper_pearson(mc.n_falhas, mc.n_simulacoes, .999)
    if im.pf > 0 and im.cv_pf <= .1 and lo <= im.ic[1] and hi >= im.ic[0]:
        return mc, im, avisos
    avisos.append("A amostragem por importância não confirmou a contagem direta e foi descartada. A referência é incerta.")
    return mc, mc, avisos


def comparar(problema: Problema, tolerancia: float = 0.10, algoritmo: str = "hlrf", semente: int = 2026, cv_alvo: float = 0.02,
             n_inicial: int = 200_000, n_max: int = 2_000_000, modos=()) -> Comparacao:
    """Resolve o problema pelos quatro métodos e mede erro e custo.

    Parâmetros
    ----------
    problema : Problema
    tolerancia : float
        Diferença aceita no índice de confiabilidade (β) para chamar o método de suficiente.
    algoritmo : {'hlrf', 'ihlrf'}
        Algoritmo do FORM. O ``hlrf`` passa para o ``ihlrf`` se não convergir.
    semente : int
    cv_alvo : float
        Coeficiente de variação (CV) da pf de referência.
    n_inicial, n_max : int
        Simulações de Monte Carlo. Se ``n_max`` não bastar, a referência é a amostragem por importância.
    modos : list[Problema]
        Modos de falha isolados, quando ``problema`` é o conjunto deles. Cada ponto de projeto vira um centro
        da amostragem por importância.

    Exemplos
    --------
    >>> p = Problema(lambda R, S: R - S, {'R': Variavel('lognormal', 500, 0.30), 'S': Variavel('lognormal', 350, 0.25)})
    >>> c = comparar(p)
    >>> [round(c[k].beta, 3) for k in ('fosm', 'form')]
    [0.864, 0.898]
    """
    if algoritmo not in ("hlrf", "ihlrf"):
        raise ValueError("algoritmo deve ser 'hlrf' ou 'ihlrf'.")
    avisos = []
    with np.errstate(all="ignore"):
        f = fosm(problema)
        if not np.isfinite(f.beta):
            raise ValueError("O método de primeira ordem pela média (FOSM) não pôde ser calculado: a função de desempenho não varia ou não existe no ponto das médias.")
        p, aviso_pem = None, ""
        if problema.d <= MAX_PEM:
            p = pem(problema)
            if not np.isfinite(p.beta):
                p, aviso_pem = None, "A função de desempenho não existe em algum dos pontos μ ± σ."
            elif np.any(p.pesos < 0):
                aviso_pem = "Há pesos negativos por causa das correlações. Use com cautela."
        else:
            aviso_pem = f"São {problema.d} variáveis: seriam {2 ** problema.d} avaliações."
        r, av, n_form = _form_seguro(problema, algoritmo)
        avisos += av
        centros = []
        if r is not None and r.beta > 0:
            for _ in range(3):
                u0 = _ponto_mais_proximo(problema, r.beta, semente)
                if u0 is None:
                    break
                r2, av, n2 = _form_seguro(problema, "ihlrf", u0)
                n_form += n2
                if r2 is None or not 0 < r2.beta < r.beta - 1e-6:
                    avisos.append("Há falha mais perto da origem que o ponto de projeto encontrado. O índice de confiabilidade (β) do método avançado de primeira ordem (FORM) está alto demais.")
                    centros.append(u0)
                    break
                r = r2
                avisos.append("Partindo das médias, o algoritmo parou num ponto que não era o mais próximo da origem. A busca foi refeita a partir de outro ponto.")
            centros.append(r.u_estrela)
        for m in modos:
            x = _form_seguro(m, "ihlrf")[0]
            if x is not None and x.beta > 0:
                centros.append(x.u_estrela)
        mc, ref, av = _simular(problema, centros, semente, cv_alvo, n_inicial, n_max)
        avisos += av

        parcelas = None
        if r is not None and np.isfinite(ref.beta):
            try:
                rn = r if all(v.tipo == "normal" for v in problema.variaveis.values()) else _form_seguro(_com_normais(problema), "ihlrf")[0]
                if rn is not None:
                    parcelas = {"linearizacao": f.beta - rn.beta, "distribuicao": rn.beta - r.beta, "curvatura": r.beta - ref.beta, "beta_form_normal": rn.beta}
            except _ERROS:
                pass

    def linha(chave, nome, res, n=None, aviso=""):
        if res is None:
            return Linha(chave, nome, None, None, n or 0, aviso=aviso)
        x = Linha(chave, nome, res.beta, res.pf, res.n_avaliacoes if n is None else n, aviso=aviso)
        if chave != "monte_carlo" and ref.pf > 0:
            x.erro_beta, x.erro_pf = res.beta - ref.beta, res.pf / ref.pf - 1
            x.no_intervalo = bool(ref.ic[0] <= res.pf <= ref.ic[1])
            x.suficiente = bool(abs(x.erro_beta) <= tolerancia)
        return x
    linhas = [linha("fosm", "FOSM", f), linha("pem", "PEM (Rosenblueth)", p, aviso=aviso_pem),
              linha("form", "FORM", r, n_form, "" if r is not None else "O algoritmo não convergiu."),
              linha("monte_carlo", "Monte Carlo" if ref is mc else "Amostragem por importância", ref)]
    ic = tuple(sorted(beta_de_pf(q) for q in ref.ic))
    return Comparacao(problema, linhas, f, p, r, mc, ref, ic, parcelas, tolerancia, list(dict.fromkeys(avisos)))


# ------------------------------------------------------------------ invariância (capítulo 5.1)
@dataclass
class Forma:
    """β de cada método para um modo de escrever a mesma falha. ``None`` quando não dá para calcular."""
    nome: str
    fosm: float | None
    pem: float | None
    form: float | None
    iteracoes: int | None


def comparar_formas(variaveis: dict, formas: dict, correlacao=None) -> list[Forma]:
    """Resolve a mesma falha escrita de vários modos.

    ``formas`` é ``{nome: g}``, com falha em ``g < 0`` em todas. O FOSM e o PEM mudam com a escrita; o FORM não,
    porque só enxerga a superfície de falha.

    >>> v = {'R': Variavel('lognormal', 500, 0.30), 'S': Variavel('lognormal', 350, 0.25)}
    >>> f = comparar_formas(v, {'R - S': lambda R, S: R - S, 'R/S - 1': lambda R, S: R / S - 1})
    >>> [(round(x.fosm, 3), round(x.form, 3)) for x in f]
    [(0.864, 0.898), (0.768, 0.898)]
    """
    out = []
    for nome, g in formas.items():
        p = Problema(g, variaveis, correlacao)

        def beta(metodo):
            try:
                with np.errstate(all="ignore"):
                    b = metodo(p).beta
                return float(b) if np.isfinite(b) else None
            except _ERROS:
                return None
        r = _form_seguro(p, "ihlrf")[0]
        out.append(Forma(nome, beta(fosm), beta(pem) if p.d <= MAX_PEM else None, None if r is None else r.beta, None if r is None else r.iteracoes))
    return out


def pf_exata_R_S(R: Variavel, S: Variavel, n: int = 40_001) -> float:
    r"""Probabilidade exata de R < S, com R e S independentes: :math:`\int F_R(s)\,f_S(s)\,ds`, integrada em z."""
    z = np.linspace(-9, 9, n)
    return float(np.trapezoid(R.cdf(S.x_de_z(z)) * stats.norm.pdf(z), z)) if hasattr(np, "trapezoid") else float(np.trapz(R.cdf(S.x_de_z(z)) * stats.norm.pdf(z), z))


# ------------------------------------------------------------------ superfície de falha em duas variáveis
def superficie_2d(problema: Problema, i: int = 0, j: int = 1, u_fixo=None, alcance: float = 4.0, n: int = 161) -> dict:
    """Malha de G no plano (u_i, u_j) do espaço normal padrão, com as outras coordenadas em ``u_fixo``.

    Retorna ``x``, ``y`` (eixos) e ``G`` (n × n). Com mais de duas variáveis, passe o ponto de projeto em ``u_fixo``:
    o corte contém o ponto de projeto, que continua sendo o mais próximo da origem dentro dele.
    """
    e = np.linspace(-alcance, alcance, n)
    A, B = np.meshgrid(e, e)
    U = np.tile(np.zeros(problema.d) if u_fixo is None else np.asarray(u_fixo, float), (n * n, 1))
    U[:, i], U[:, j] = A.ravel(), B.ravel()
    with np.errstate(all="ignore"):
        return {"x": e, "y": e, "G": problema.G_u(U).reshape(n, n)}


# ------------------------------------------------------------------ fatores parciais (capítulo 9)
@dataclass
class FatorParcial:
    """Fator parcial de uma variável, tirado do ponto de projeto."""
    nome: str
    papel: str              # 'resistência' se aumentar a variável afasta da falha; 'solicitação' no caso contrário
    nominal: float
    projeto: float          # valor no ponto de projeto
    fator: float            # valor de projeto / nominal, ou a razão das tangentes em ângulos
    divisor: float          # nominal / valor de projeto, formato do Eurocódigo para resistências
    tangente: bool = False


def fatores_parciais(problema: Problema, resultado: ResultadoMetodo, nominais: dict | None = None, angulos=()) -> list[FatorParcial]:
    r"""Converte o ponto de projeto do FORM em fatores parciais :math:`\gamma_i = x_i^*/x_{n,i}`.

    Parâmetros
    ----------
    nominais : dict, opcional
        Valores nominais ou característicos. Padrão: a média de cada variável.
    angulos : iterável
        Variáveis em graus cujo fator se aplica à tangente, como o ângulo de atrito.
    """
    nominais, x = dict(nominais or {}), resultado.x_estrela
    # papel pela derivada de g em x, e não por α: com correlação, α depende da ordem das variáveis
    x0 = np.array([x[k] for k in problema.nomes])
    h = 1e-4 * problema.nataf.desvios
    P = np.repeat(x0[None, :], 2 * problema.d, axis=0)
    for i in range(problema.d):
        P[2 * i, i] += h[i]
        P[2 * i + 1, i] -= h[i]
    g = problema.g(P)
    out = []
    for i, k in enumerate(problema.nomes):
        n = float(nominais.get(k, problema.variaveis[k].media))
        if n == 0:
            raise ValueError(f"O valor nominal de {k} não pode ser zero.")
        ang = k in set(angulos)
        f = float(np.tan(np.radians(x[k])) / np.tan(np.radians(n))) if ang else x[k] / n
        out.append(FatorParcial(k, "resistência" if g[2 * i] >= g[2 * i + 1] else "solicitação", n, x[k], f, 1 / f if f else np.inf, ang))
    return out
