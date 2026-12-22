"""Figuras do app e da memória de cálculo (as mesmas nos dois lugares)."""
from __future__ import annotations

import io

import numpy as np
from matplotlib import rc_context
from matplotlib.figure import Figure

from ..comum.formato import num

AZUL, LARANJA, TINTA, CINZA, AZUL_CLARO = "#1566D1", "#C8650A", "#1F2937", "#9CA3AF", "#84B9F3"
# ordem fixa: cada cenário mantém a cor e o traço em todas as figuras
CORES = (AZUL, LARANJA, "#1B8A5A", "#B23A8E", "#8A7A00", "#6B4FC9", "#C43D3D")
TRACOS = ("-", "--", "-.", ":", (0, (6, 2)), (0, (3, 1, 1, 1)), (0, (1, 1)))
MAX_CENARIOS = len(CORES) - 1
RC = {"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "STIXGeneral", "DejaVu Serif"],
      "mathtext.fontset": "stix", "font.size": 10.5, "axes.spines.top": False, "axes.spines.right": False}


def _virgula(*eixos):
    for e in eixos:
        e.set_major_formatter(lambda v, _: f"{v:g}".replace(".", ","))


def _nova(h=3.5, w=6.6):
    f = Figure(figsize=(w, h), layout="constrained")
    ax = f.add_subplot()
    ax.grid(alpha=.25)
    ax.set_axisbelow(True)
    return f, ax


def _faixa(*amostras, extras=()):
    a = min([float(np.quantile(x, .001)) for x in amostras] + [.95, *extras])
    b = max([float(np.quantile(x, .99)) for x in amostras] + [1.05, *extras])
    return a - .03 * (b - a), b + .03 * (b - a)


def _curva(x, faixa):
    x = np.sort(x)
    i = np.unique(np.linspace(0, len(x) - 1, 500).astype(int))
    return np.r_[faixa[0], x[i], faixa[1]], np.r_[0, 100 * (i + 1) / len(x), 100]


def _marcos(ax, fs_min):
    ax.axvline(1, color=TINTA, lw=1.2, label="FS = 1 (falha)")
    if fs_min:
        ax.axvline(fs_min, color=TINTA, lw=1.2, ls="--", label=f"FS mínimo ({num(fs_min, 1)})")


def acumuladas(saidas):
    """Curvas acumuladas de todos os cenários: lista de (nome, ResultadoSaida)."""
    f, ax = _nova(4.4)
    fx = _faixa(*[s.amostra for _, s in saidas], extras=[s.fs_min for _, s in saidas if s.fs_min])
    for (nome, s), cor, tr in zip(saidas, CORES, TRACOS):
        ax.plot(*_curva(s.amostra, fx), color=cor, ls=tr, lw=2.4 if tr == "-" else 1.9, label=nome)
    _marcos(ax, saidas[0][1].fs_min)
    ax.set(xlabel="Fator de segurança (FS)", ylabel="Simulações com FS menor ou igual (%)", xlim=fx, ylim=(0, 101))
    _virgula(ax.xaxis)
    ax.legend(frameon=False, fontsize=9, loc="upper center", bbox_to_anchor=(.5, -.16), ncols=2)
    return f


def betas(saidas, alvo):
    """β de cada cenário contra o alvo."""
    f, ax = _nova(1.1 + .42 * len(saidas))
    b = [float(np.clip(s.beta, -10, 40)) for _, s in saidas]
    y = np.arange(len(b))[::-1]
    ax.grid(axis="y", visible=False)
    lo, hi = min(0, *b), max(alvo, 0, *b)
    ax.barh(y, b, height=.5, color=AZUL)
    ax.axvline(alvo, color=TINTA, ls="--", lw=1.2)
    ax.axvline(0, color=CINZA, lw=.8)
    ax.annotate(f"alvo: {num(alvo)}", (alvo, 1), xycoords=("data", "axes fraction"), xytext=(0, 3), textcoords="offset points", ha="center", fontsize=9.5)
    folga = .02 * (hi - lo)
    for yi, bi, (_, s) in zip(y, b, saidas):
        txt = num(s.beta) if np.isfinite(s.beta) else "sem falhas" if s.beta > 0 else "sempre falha"
        ax.text(max(bi, 0) + folga, yi, txt, va="center", fontsize=9.5, bbox={"fc": "white", "ec": "none", "pad": .6})
    ax.set(yticks=y, yticklabels=[n for n, _ in saidas], xlabel="Índice de confiabilidade (β)", xlim=(lo * 1.1, hi * 1.13), ylim=(-.6, len(b) - .4))
    _virgula(ax.xaxis)
    return f


def histograma(s):
    f, ax = _nova()
    fx = _faixa(s.amostra, extras=[s.fs_min] if s.fs_min else [])
    passo = (fx[1] - fx[0]) / 50
    bordas = np.r_[np.arange(1, fx[0] - passo, -passo)[::-1], np.arange(1 + passo, fx[1] + passo, passo)]
    h, _ = np.histogram(s.amostra, bordas)
    h = 100 * h / len(s.amostra)
    falha = bordas[1:] <= 1 + 1e-9
    ax.bar(bordas[:-1][~falha], h[~falha], passo * .9, align="edge", color=AZUL_CLARO, label="FS de 1 ou mais")
    if h[falha].sum() > 0:
        ax.bar(bordas[:-1][falha], h[falha], passo * .9, align="edge", color=LARANJA, label="Falha: FS menor que 1")
    _marcos(ax, s.fs_min)
    ax.plot([s.q05, s.q95], [0, 0], "^", color=TINTA, ms=8, clip_on=False, zorder=5, label="Quantis de 5% e 95%")
    ax.set(xlabel="Fator de segurança (FS)", ylabel="Simulações (%)", xlim=fx)
    _virgula(ax.xaxis, ax.yaxis)
    ax.legend(frameon=False, fontsize=9)
    return f


def acumulada(s):
    f, ax = _nova()
    fx = _faixa(s.amostra, extras=[s.fs_min] if s.fs_min else [])
    ax.plot(*_curva(s.amostra, fx), color=AZUL, lw=2.2, label="Curva acumulada")
    _marcos(ax, s.fs_min)
    for q, v, al in ((5, s.q05, "left"), (95, s.q95, "right")):
        ax.plot(v, q, "o", color=TINTA, ms=6, zorder=5)
        ax.annotate(f"{q}%: {num(v)}", (v, q), xytext=(9, -4) if al == "left" else (-6, 6), textcoords="offset points", ha=al, fontsize=9.5)
    ax.set(xlabel="Fator de segurança (FS)", ylabel="Simulações com FS menor ou igual (%)", xlim=fx, ylim=(0, 101))
    _virgula(ax.xaxis)
    ax.legend(frameon=False, fontsize=9, loc="center right")
    return f


def tornado(s, rotulo):
    itens = s.tornado[:12]
    f, ax = _nova(1.3 + .4 * len(itens))
    ax.grid(axis="y", visible=False)
    y = np.arange(len(itens))[::-1]
    c = s.fs_medios
    for desloc, cor, nome in ((1, LARANJA, "Entrada no quantil de 10%"), (2, AZUL, "Entrada no quantil de 90%")):
        ax.barh(y, [i[desloc] - c for i in itens], left=c, height=.55, color=cor, label=nome)
    vals = [v for i in itens for v in i[1:]] + [c]
    folga = .015 * (max(vals) - min(vals) or 1)
    for yi, (_, a, b) in zip(y, itens):
        ax.text(min(a, b, c) - folga, yi, num(min(a, b)), ha="right", va="center", fontsize=9)
        ax.text(max(a, b, c) + folga, yi, num(max(a, b)), ha="left", va="center", fontsize=9)
    ax.axvline(c, color=TINTA, lw=1)
    m = .14 * (max(vals) - min(vals) or 1)
    ax.set(yticks=y, yticklabels=[rotulo(i[0]) for i in itens], xlabel=f"Fator de segurança (FS); a linha marca o valor com as médias ({num(c)})",
           xlim=(min(vals) - m, max(vals) + m))
    _virgula(ax.xaxis)
    ax.legend(frameon=False, fontsize=9, loc="lower center", bbox_to_anchor=(.5, 1), ncols=2)
    return f


def postos(s, rotulo):
    itens = sorted(s.postos.items(), key=lambda t: -abs(t[1]))[:12]
    f, ax = _nova(1 + .4 * len(itens))
    ax.grid(axis="y", visible=False)
    y = np.arange(len(itens))[::-1]
    v = np.array([i[1] for i in itens])
    ax.barh(y, v, height=.55, color=[AZUL if x >= 0 else LARANJA for x in v])
    for yi, x in zip(y, v):
        ax.text(x + (.02 if x >= 0 else -.02), yi, num(x), ha="left" if x >= 0 else "right", va="center", fontsize=9.5)
    ax.axvline(0, color=TINTA, lw=1)
    ax.set(yticks=y, yticklabels=[rotulo(i[0]) for i in itens], xlim=(-1.15, 1.15), xlabel="Correlação de postos com o fator de segurança (FS)")
    _virgula(ax.xaxis)
    return f


def convergencia(s, alvo):
    f, ax = _nova(3.2)
    c = s.convergencia
    ok = c["pf"] > 0
    n, p, v = c["n"][ok], 100 * c["pf"][ok], c["cv"][ok]
    ax.fill_between(n, np.clip(p * (1 - 1.96 * v), 0, None), p * (1 + 1.96 * v), color=AZUL, alpha=.15, lw=0, label="Intervalo de 95%")
    ax.plot(n, p, color=AZUL, lw=2, label="Probabilidade de falha (pf) acumulada")
    ax.set(xscale="log", xlabel="Número de simulações", ylabel="Probabilidade de falha (pf), em %")
    if len(p):
        ax.set_ylim(0, max(2.5 * p[-1], 1.15 * p[len(p) // 2:].max()))
    ax.xaxis.set_major_formatter(lambda x, _: num(x, 0))
    _virgula(ax.yaxis)
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    return f


def salvar(funcao, *args, formato="png") -> bytes:
    """Desenha com o estilo do relatório e devolve os bytes."""
    with rc_context(RC):
        fig = funcao(*args)
        b = io.BytesIO()
        fig.savefig(b, format=formato, dpi=200, facecolor="white")
    return b.getvalue()
