r"""Estaqueamento como duas populações estatísticas, resistência e solicitação (Aoki), Fase 3.

Fluxo: sondagens, estacas e cargas → resistência por furo → furo mais próximo de cada
estaca (polígonos de Voronoi) → estatística de R e S → β e pf globais e por estaca →
verificação da NBR 6122. A estatística vem de :mod:`nucleo`; aqui fica só o arranjo do problema.

**Resistência.** O previsto pelo método semiempírico é multiplicado pelo viés
:math:`M = R_{medido}/R_{previsto}`, independente da variação do solo:

.. math::
   \mu_R = \mu_M\,\bar R \qquad v_R = \sqrt{(1+v_{solo}^2)(1+v_M^2) - 1}

**Solicitação.** Soma a dispersão das cargas entre estacas com a incerteza de cada carga:

.. math::
   v_S^2 = v_{pop}^2 + \frac{1}{n\,\bar S^2}\sum_i \left[(v_{QD}\,G_i)^2 + (v_{QL}\,Q_i)^2\right]
"""
from __future__ import annotations

import csv
import io
from dataclasses import dataclass, field, replace

import numpy as np
import pandas as pd
from scipy.spatial import Voronoi

from nucleo import Variavel, ajustar, beta_fs, cv_produto, intervalo_clopper_pearson, pf_fs

from .capacidade_estacas import Estaca, Sondagem, SondagemCurta, capacidade
from .cravacao import resistencia_nega

COLUNAS = {
    "sondagens": ["furo", "x", "y", "cota_boca", "profundidade", "nspt", "solo"],
    "estacas": ["estaca", "pilar", "x", "y"],
    "cargas": ["pilar", "carga_permanente", "carga_variavel"],
    "cravacao": ["estaca", "peso_martelo", "peso_estaca", "altura_queda", "nega_10_golpes"],
}
_TEXTO = {"furo", "solo", "estaca", "pilar"}

# Viés do método: razão medido/previsto (média, CV). Ver docs/fase3/app_aoki.md.
_DANTAS = ("Dantas (2018), UFPE: 68 provas de carga estática em hélice contínua no Recife. A razão "
           "publicada é previsto/medido; aqui está invertida supondo lognormal")
_G135 = ("Geotecnia n.º 135 (2015), quadro 9: 18 ensaios de carregamento dinâmico em pré-moldadas "
         "na Baixada Santista; razão calculada neste projeto")
VIES = {
    ("hélice contínua", "Aoki-Velloso"): ((1 + .39 ** 2) / .98, .39, _DANTAS),
    ("hélice contínua", "Décourt-Quaresma"): ((1 + .21 ** 2) / .92, .21, _DANTAS),
    ("pré-moldada", "Aoki-Velloso"): (1.01, .17, _G135),
    ("pré-moldada", "Teixeira"): (1.84, .19, _G135),
}
VIES_PADRAO = (1.0, 0.30, "Valor de partida sem calibração, a substituir na Fase 8")

XI_N = {1: (1.42, 1.42), 2: (1.35, 1.27), 3: (1.33, 1.23), 4: (1.31, 1.20),
        5: (1.29, 1.15), 6: (1.27, 1.13), 10: (1.27, 1.11)}
FS_SEM_PROVA, FS_COM_PROVA, FS_XI = 2.0, 1.6, 1.4

BETA_ALVO = {
    "Whitman (1984), pf de 1%": (2.33, "anual"),
    "Whitman (1984), pf de 0,1%": (3.09, "anual"),
    "EN 1990, classe de confiabilidade RC1, 1 ano": (4.2, "1 ano"),
    "EN 1990, classe de confiabilidade RC1, 50 anos": (3.3, "50 anos"),
    "EN 1990, classe de confiabilidade RC2, 1 ano": (4.7, "1 ano"),
    "EN 1990, classe de confiabilidade RC2, 50 anos": (3.8, "50 anos"),
    "EN 1990, classe de confiabilidade RC3, 1 ano": (5.2, "1 ano"),
    "EN 1990, classe de confiabilidade RC3, 50 anos": (4.3, "50 anos"),
}


def vies_sugerido(tipo: str, metodo: str, creditar: bool = False):
    """Viés (média, CV, fonte). Médias acima de 1 só valem com ``creditar=True``: são bancos regionais."""
    m, v, fonte = VIES.get((tipo, metodo), VIES_PADRAO)
    if m > 1 and not creditar:
        return 1.0, v, fonte + ". Média limitada a 1,00"
    return round(m, 2), v, fonte


# ------------------------------------------------------------------ leitura
def _numero(v):
    if isinstance(v, str):
        v = v.strip()
        if "," in v:
            v = v.replace(".", "").replace(",", ".")
    return float(v)


def _nspt(v):
    """Aceita 30 ou '30/15' (golpes/penetração em cm), convertido para 30 cm."""
    if isinstance(v, str) and "/" in v:
        g, p = (_numero(a) for a in v.split("/", 1))
        if p <= 0:
            raise ValueError("penetração nula")
        return g * 30 / p
    return _numero(v)


def ler_csv(conteudo) -> pd.DataFrame:
    """Lê CSV em UTF-8 ou Windows-1252, separado por ``;`` ou ``,``. Tudo volta como texto."""
    if isinstance(conteudo, bytes):
        try:
            conteudo = conteudo.decode("utf-8-sig")
        except UnicodeDecodeError:
            conteudo = conteudo.decode("cp1252")
    sep = ";" if ";" in conteudo.split("\n", 1)[0] else ","
    return pd.read_csv(io.StringIO(conteudo), sep=sep, dtype=str, quoting=csv.QUOTE_MINIMAL,
                       skip_blank_lines=True)


def validar(df: pd.DataFrame, tabela: str) -> pd.DataFrame:
    """Confere colunas e converte números; o erro diz a linha e a coluna."""
    df = df.rename(columns=lambda c: str(c).strip().lower()).dropna(how="all").reset_index(drop=True)
    falta = [c for c in COLUNAS[tabela] if c not in df.columns]
    if falta:
        raise ValueError(f"Tabela de {tabela}: faltam as colunas {', '.join(falta)}.")
    if df.empty:
        raise ValueError(f"Tabela de {tabela}: sem linhas.")
    cols = COLUNAS[tabela] + (["comprimento"] if tabela == "estacas" and "comprimento" in df else [])
    df = df[cols].copy()
    for c in cols:
        saida = []
        for i, v in enumerate(df[c]):
            try:
                if pd.isna(v) or str(v).strip() == "":
                    raise ValueError
                r = str(v).strip() if c in _TEXTO else (_nspt(v) if c == "nspt" else _numero(v))
                if c not in _TEXTO and not np.isfinite(r):
                    raise ValueError
                saida.append(r)
            except ValueError:
                raise ValueError(f"Tabela de {tabela}, linha {i + 2}, coluna {c}: "
                                 f"valor inválido ({v}).") from None
        df[c] = saida
    chave = {"estacas": "estaca", "cargas": "pilar", "cravacao": "estaca"}.get(tabela)
    if chave and df[chave].duplicated().any():
        raise ValueError(f"Tabela de {tabela}: {chave} repetido: "
                         f"{', '.join(df[chave][df[chave].duplicated()].unique())}.")
    return df


def montar_sondagens(df: pd.DataFrame) -> list[Sondagem]:
    """Agrupa a tabela por furo."""
    furos = []
    for nome, g in df.groupby("furo", sort=False):
        if any(g[c].nunique() > 1 for c in ("x", "y", "cota_boca")):
            raise ValueError(f"Furo {nome}: x, y ou cota_boca mudam entre linhas.")
        furos.append(Sondagem(nome, g.x.iloc[0], g.y.iloc[0], g.cota_boca.iloc[0],
                              g.profundidade.to_numpy(), g.nspt.to_numpy(), g.solo.tolist()))
    return furos


def cargas_por_estaca(estacas: pd.DataFrame, cargas: pd.DataFrame) -> pd.DataFrame:
    """Divide a carga do pilar igualmente pelas suas estacas (carga centrada, bloco rígido)."""
    sem = sorted(set(estacas.pilar) - set(cargas.pilar))
    if sem:
        raise ValueError(f"Pilares sem carga: {', '.join(sem)}.")
    sobra = sorted(set(cargas.pilar) - set(estacas.pilar))
    if sobra:
        raise ValueError(f"Pilares com carga e sem estaca: {', '.join(sobra)}.")
    if (cargas[["carga_permanente", "carga_variavel"]] < 0).any().any() or \
            (cargas.carga_permanente + cargas.carga_variavel <= 0).any():
        raise ValueError("As cargas devem ser de compressão, com total positivo em cada pilar.")
    d = estacas.merge(cargas, on="pilar", how="left")
    n = d.groupby("pilar").estaca.transform("count")
    d["G"], d["Q"] = d.carga_permanente / n, d.carga_variavel / n
    d["S"] = d.G + d.Q
    return d.drop(columns=["carga_permanente", "carga_variavel"])


def furo_mais_proximo(xy, furos: list[Sondagem]):
    """Índice do furo mais próximo e distância (m): equivale aos polígonos de Voronoi."""
    P = np.array([[f.x, f.y] for f in furos])
    d = np.linalg.norm(np.asarray(xy, float)[:, None, :] - P[None], axis=2)
    i = d.argmin(axis=1)
    return i, d[np.arange(len(i)), i]


def poligonos_voronoi(furos: list[Sondagem], limites) -> list[np.ndarray]:
    """Polígono de influência de cada furo, recortado em (xmin, xmax, ymin, ymax)."""
    x0, x1, y0, y1 = limites
    P = np.array([[f.x, f.y] for f in furos], float)
    esp = [P, P * [-1, 1] + [2 * x0, 0], P * [-1, 1] + [2 * x1, 0],
           P * [1, -1] + [0, 2 * y0], P * [1, -1] + [0, 2 * y1]]
    v = Voronoi(np.vstack(esp))
    return [v.vertices[v.regions[v.point_region[i]]] for i in range(len(P))]


# ------------------------------------------------------------------ análise
@dataclass(frozen=True)
class Opcoes:
    """Escolhas da análise. ``comprimento`` em m; cotas em m."""
    estaca: Estaca
    metodo: str = "Aoki-Velloso"
    comprimento: float = 12.0
    cota_arrasamento: float = 0.0
    tres_valores: bool = True
    vies_media: float = 1.0
    vies_cv: float = 0.30
    cv_qd: float = 0.07
    cv_ql: float = 0.29
    limitar_ponta: bool | None = None

    def __post_init__(self):
        if self.vies_media <= 0 or min(self.vies_cv, self.cv_qd, self.cv_ql) < 0:
            raise ValueError("A média do viés deve ser positiva e os coeficientes de variação, não negativos.")


@dataclass
class Resultado:
    """Resultado da análise. ``fs`` já inclui o viés; ``fs_previsto`` não."""
    estacas: pd.DataFrame
    amostra_R: np.ndarray          # todas as estacas (previsto, sem viés)
    amostra_unica: np.ndarray      # sem repetir o mesmo furo e comprimento
    valores: list                  # valores de R previstos de cada estaca
    R_furos: dict                  # furo -> R previsto na cota de apoio
    mu_R: float
    mu_S: float
    v_solo: float
    v_R: float
    v_pop: float
    v_S: float
    opcoes: Opcoes
    avisos: list = field(default_factory=list)

    @property
    def fs(self):
        """Fator de segurança (FS) médio, μR/μS, com o viés do método."""
        return self.mu_R / self.mu_S

    @property
    def fs_previsto(self):
        """Fator de segurança (FS) médio sem o viés, como nos artigos e na norma."""
        return self.fs / self.opcoes.vies_media

    def beta(self, dist="lognormal"):
        """Índice de confiabilidade (β) global."""
        return float(beta_fs(self.fs, self.v_R, self.v_S, dist))

    def pf(self, dist="lognormal"):
        """Probabilidade de falha (pf) global: a de uma estaca sorteada ao acaso."""
        return float(pf_fs(self.fs, self.v_R, self.v_S, dist))


def _cv(x):
    return float(np.std(x, ddof=1) / np.mean(x)) if len(x) > 1 else 0.0


def _montar(d, valores, unica, R_furos, op, avisos):
    d = d.copy()
    d["R_previsto"] = [float(np.mean(v)) for v in valores]
    if (d.R_previsto <= 0).any():
        raise ValueError("Resistência prevista nula em alguma estaca; confira o N_SPT.")
    todos = np.concatenate(valores)
    muS = float(d.S.mean())
    v_pop = _cv(d.S.to_numpy())
    sig2 = (op.cv_qd * d.G) ** 2 + (op.cv_ql * d.Q) ** 2
    v_S = float(np.sqrt(v_pop ** 2 + sig2.mean() / muS ** 2))
    v_solo = _cv(todos)
    v_R = cv_produto(v_solo, op.vies_cv)
    if v_R == 0 and v_S == 0:
        raise ValueError("Resistência e solicitação sem nenhuma dispersão: a pf não está definida.")
    d["v_R"] = [cv_produto(_cv(v), op.vies_cv) for v in valores]
    d["v_S"] = np.sqrt(sig2) / d.S
    d["FS_previsto"] = d.R_previsto / d.S
    d["FS"] = d.FS_previsto * op.vies_media
    with np.errstate(divide="ignore"):
        for dist in ("lognormal", "normal"):
            d[f"beta_{dist}"] = beta_fs(d.FS, d.v_R, d.v_S, dist)
            d[f"pf_{dist}"] = pf_fs(d.FS, d.v_R, d.v_S, dist)
    return Resultado(d, todos, np.asarray(unica), valores, R_furos, op.vies_media * float(todos.mean()),
                     muS, v_solo, v_R, v_pop, v_S, op, avisos)


def analisar_projeto(furos, estacas, cargas, op: Opcoes) -> Resultado:
    """Análise com a resistência prevista pelas sondagens."""
    d = cargas_por_estaca(estacas, cargas)
    idx, dist = furo_mais_proximo(d[["x", "y"]], furos)
    d["furo"], d["distancia"] = [furos[i].nome for i in idx], dist
    if "comprimento" not in d:
        d["comprimento"] = op.comprimento
    cache, avisos = {}, []

    def valores(i, L):
        if (i, L) not in cache:
            f = furos[i]
            topo = f.cota - op.cota_arrasamento
            r = [capacidade(f, op.estaca, op.metodo, topo, topo + L, k, op.limitar_ponta)
                 for k in ((-1, 0, 1) if op.tres_valores else (0,))]
            for a in r:
                avisos.extend(x for x in a.avisos if x not in avisos)
            cache[i, L] = np.array([a.total for a in r])
        return cache[i, L]

    vals = [valores(i, L) for i, L in zip(idx, d.comprimento)]
    unica = np.concatenate(list(cache.values()))
    # ξ1 e ξ2 usam um valor por furo, no comprimento representativo (mediana)
    L = float(np.median(d.comprimento))
    R_furos = {}
    for f in furos:
        topo = f.cota - op.cota_arrasamento
        try:
            R_furos[f.nome] = capacidade(f, op.estaca, op.metodo, topo, topo + L, 0, op.limitar_ponta).total
        except SondagemCurta as e:
            avisos.append(f"{e} O furo ficou fora da resistência característica.")
    return _montar(d, vals, unica, R_furos, op, avisos)


def analisar_cravacao(estacas, cargas, cravacao, op: Opcoes, formula="Brix",
                      equivalente_estatica=True) -> Resultado:
    """Análise da obra executada, com a resistência de cada estaca vinda da nega."""
    d = cargas_por_estaca(estacas, cargas)
    falta = sorted(set(d.estaca) - set(cravacao.estaca))
    if falta:
        raise ValueError(f"Estacas sem diário de cravação: {', '.join(falta)}.")
    c = cravacao.set_index("estaca").loc[d.estaca]
    R = np.array([resistencia_nega(formula, *linha, equivalente_estatica)
                  for linha in c[COLUNAS["cravacao"][1:]].to_numpy()])
    return _montar(d, [np.array([r]) for r in R], R, {}, op, [])


def varrer_comprimentos(furos, estacas, cargas, op: Opcoes, comprimentos) -> pd.DataFrame:
    """β e pf com todas as estacas no mesmo comprimento. Para onde alguma sondagem acaba."""
    est = estacas.drop(columns="comprimento", errors="ignore")
    linhas = []
    for L in comprimentos:
        try:
            r = analisar_projeto(furos, est, cargas, replace(op, comprimento=float(L)))
        except (SondagemCurta, ValueError):
            continue
        linhas.append({"comprimento": float(L), "FS": r.fs, "FS_previsto": r.fs_previsto, "v_R": r.v_R,
                       **{f"{k}_{t}": getattr(r, k)(t) for k in ("beta", "pf")
                          for t in ("lognormal", "normal")}})
    return pd.DataFrame(linhas)


def ajuste_resistencia(res: Resultado, bootstrap: int = 200, semente: int = 1):
    """Ajusta normal e lognormal aos valores não repetidos. ``None`` com menos de 5 valores."""
    x = res.amostra_unica
    if len(x) < 5 or np.ptp(x) == 0:
        return None
    return {r.tipo: r for r in ajustar(x, ["normal", "lognormal"], bootstrap=bootstrap, semente=semente)}


def monte_carlo_estaqueamento(res: Resultado, n: int = 1_000_000, semente: int = 1) -> dict:
    r"""Monte Carlo físico: sorteia estaca, resistência do furo dela, viés e cargas.

    Não usa a distribuição global ajustada: em cada simulação a resistência é um valor da
    amostra da própria estaca vezes o viés lognormal, e as cargas permanente e variável são
    lognormais independentes. Por isso confere a hipótese das duas populações, e não só a conta.
    """
    rng = np.random.default_rng(semente)
    d, op = res.estacas, res.opcoes
    k = np.array([len(v) for v in res.valores])
    V = np.array([np.pad(v, (0, k.max() - len(v))) for v in res.valores])

    def fator(media, cv):
        return Variavel("lognormal", media, cv).amostrar(n, rng) if cv > 0 else media

    i = rng.integers(len(d), size=n)
    R = V[i, (rng.random(n) * k[i]).astype(int)] * fator(op.vies_media, op.vies_cv)
    S = d.G.to_numpy()[i] * fator(1.0, op.cv_qd) + d.Q.to_numpy()[i] * fator(1.0, op.cv_ql)
    fs = R / S
    nf = int(np.sum(fs < 1))
    return {"n": n, "falhas": nf, "pf": nf / n, "ic": intervalo_clopper_pearson(nf, n), "fs": fs}


# ------------------------------------------------------------------ norma
def xi(n: int):
    """ξ1 e ξ2 da NBR 6122 para n perfis de ensaio. De 7 a 9 usa os valores de 6."""
    if n < 1:
        raise ValueError("É preciso pelo menos um perfil de ensaio.")
    return XI_N[max(k for k in XI_N if k <= n)]


def verificar_nbr6122(res: Resultado) -> dict:
    """Verificação da NBR 6122 estaca a estaca, com o valor previsto (sem viés).

    1. Fator de segurança global por estaca: 2,0, ou 1,6 com provas de carga na fase de projeto.
    2. Resistência característica :math:`R_k = \\min(R_{med}/\\xi_1, R_{min}/\\xi_2)` e carga
       admissível :math:`R_k/1{,}4` (só na análise por sondagens).
    """
    d = res.estacas
    saida = {"fs_min": float(d.FS_previsto.min()),
             "estaca_critica": str(d.estaca[d.FS_previsto.idxmin()]),
             "sem_prova": {"exigido": FS_SEM_PROVA, "nao_atendem": int((d.FS_previsto < FS_SEM_PROVA - 1e-9).sum())},
             "com_prova": {"exigido": FS_COM_PROVA, "nao_atendem": int((d.FS_previsto < FS_COM_PROVA - 1e-9).sum())}}
    for c in ("sem_prova", "com_prova"):
        saida[c]["atende"] = saida[c]["nao_atendem"] == 0
    if res.R_furos:
        r = np.array(list(res.R_furos.values()))
        x1, x2 = xi(len(r))
        Rk = min(r.mean() / x1, r.min() / x2)
        Padm = Rk / FS_XI
        nao = int((d.S > Padm * (1 + 1e-9)).sum())
        saida["caracteristica"] = {"n": len(r), "xi1": x1, "xi2": x2, "Rk": float(Rk), "Padm": float(Padm),
                                   "S_max": float(d.S.max()), "nao_atendem": nao, "atende": nao == 0}
    return saida
