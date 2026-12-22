"""Figuras do app e da memória de cálculo (as mesmas nos dois lugares)."""
from __future__ import annotations

import io

import numpy as np
from matplotlib import rc_context
from matplotlib.colors import LinearSegmentedColormap
from matplotlib.figure import Figure
from scipy.stats import norm

from geotecnia.estaqueamento import poligonos_voronoi
from nucleo import Variavel, pf_fs

from ..comum.formato import num

AZUL, LARANJA, TINTA, CINZA = "#1566D1", "#C8650A", "#1F2937", "#9CA3AF"
CVS = (0.10, 0.20, 0.30, 0.40, 0.50)
RAMPA = ("#84b9f3", "#519ced", "#257de0", "#1757ac", "#0b3570")
MAPA_PF = LinearSegmentedColormap.from_list("pf", ["#cce3fd", "#84b9f3", "#257de0", "#0b3570"])
PF_MIN = 1e-8
RC = {"font.family": "serif", "font.serif": ["Times New Roman", "Liberation Serif", "STIXGeneral", "DejaVu Serif"],
      "mathtext.fontset": "stix", "font.size": 10.5, "axes.spines.top": False, "axes.spines.right": False,
      "axes.formatter.use_locale": False}


def _virgula(eixo):
    eixo.set_major_formatter(lambda v, _: f"{v:g}".replace(".", ","))


def _nova(h=3.6, w=6.6):
    f = Figure(figsize=(w, h), layout="constrained")
    ax = f.add_subplot()
    ax.grid(alpha=.25)
    return f, ax


def limites_planta(d, furos):
    """Retângulo da planta com folga de 8%."""
    xs, ys = np.r_[d.x, [f.x for f in furos]], np.r_[d.y, [f.y for f in furos]]
    m = max(np.ptp(xs), np.ptp(ys), 1) * 0.08
    return xs.min() - m, xs.max() + m, ys.min() - m, ys.max() + m


def densidades(res, dist):
    R, S = (Variavel(dist, a, max(v, 1e-6)) for a, v in ((res.mu_R, res.v_R), (res.mu_S, res.v_S)))
    x = np.linspace(max(0, min(res.mu_S * (1 - 4 * res.v_S), res.mu_R * (1 - 4 * res.v_R))),
                    max(res.mu_R * (1 + 4 * res.v_R), res.mu_S * (1 + 4 * res.v_S)), 600)
    f, ax = _nova(3.2)
    ax.plot(x, S.pdf(x), color=LARANJA, lw=2, label="Solicitação (S)")
    ax.plot(x, R.pdf(x), color=AZUL, lw=2, label="Resistência (R), com o viés do método")
    ax.set(xlabel="Carga ou resistência por estaca (kN)", ylabel="Densidade de probabilidade", yticks=[])
    ax.legend(frameon=False)
    return f


def curvas_pf(res, dist, pf_alvo):
    f, ax = _nova(4)
    fs = np.linspace(1, max(4, 1.15 * res.fs), 200)
    for cv, cor in zip(CVS, RAMPA):
        ax.semilogy(fs, pf_fs(fs, cv, res.v_S, dist), color=cor, lw=2, label=num(cv))
    ax.semilogy([res.fs], [max(res.pf(dist), PF_MIN)], "o", color=LARANJA, ms=9, mec="white", label=f"projeto ({num(res.v_R)})")
    ax.axhline(pf_alvo, color=TINTA, ls="--", lw=1, label="pf alvo")
    ax.set(xlabel="Fator de segurança (FS) médio", ylabel="Probabilidade de falha (pf)", ylim=(PF_MIN, 1.5))
    _virgula(ax.xaxis)
    ax.legend(frameon=False, ncols=2, fontsize=9, loc="lower left", title="Coeficiente de variação (CV) da resistência", title_fontsize=9)
    return f


def pf_comprimento(tab, pf_alvo, L):
    f, ax = _nova()
    for d, m, cor in (("lognormal", "o-", AZUL), ("normal", "s-", LARANJA)):
        ax.semilogy(tab.comprimento, tab[f"pf_{d}"].clip(lower=PF_MIN), m, color=cor, ms=5, lw=2, label=f"Distribuição {d}")
    ax.axhline(pf_alvo, color=TINTA, ls="--", lw=1, label="pf alvo")
    ax.axvline(L, color=CINZA, ls=":", lw=1.2, label="Comprimento do projeto")
    ax.set(xlabel="Comprimento da estaca (m)", ylabel="Probabilidade de falha (pf)")
    ax.legend(frameon=False, loc="lower left")
    return f


def aderencia(ajuste, x):
    f, ax = _nova()
    x = np.sort(x)
    z = norm.ppf((np.arange(1, len(x) + 1) - .5) / len(x))
    for d, m, cor in (("lognormal", "o", AZUL), ("normal", "s", LARANJA)):
        ax.plot(z, ajuste[d].variavel.z_de_x(x), m, color=cor, ms=10 if d == "lognormal" else 5, mfc="none" if d == "lognormal" else cor,
                mew=1.6 if d == "lognormal" else 0, label=d.capitalize())
    ax.plot([z[0], z[-1]], [z[0], z[-1]], color=CINZA, ls="--", lw=1, label="Aderência perfeita")
    ax.set(xlabel="Quantil normal padrão dos dados", ylabel="Quantil da distribuição ajustada")
    for e in (ax.xaxis, ax.yaxis):
        _virgula(e)
    ax.legend(frameon=False)
    return f


def planta(res, furos, dist, pf_alvo):
    d = res.estacas
    x0, x1, y0, y1 = lim = limites_planta(d, furos)
    f, ax = _nova(float(np.clip(5.6 * (y1 - y0) / (x1 - x0), 3, 7.5)))
    ax.grid(False)
    for pol in (poligonos_voronoi(furos, lim) if furos else []):
        ax.fill(*pol.T, facecolor="none", edgecolor="#C3C8D0", lw=.8)
    pf = d[f"pf_{dist}"]
    lg = np.log10(pf.clip(lower=PF_MIN))
    a = np.floor(lg.min())
    b = max(np.ceil(lg.max()), a + 1)
    im = None
    for passa, m, nome in ((True, "o", "Atende à pf alvo"), (False, "D", "Não atende à pf alvo")):
        k = (pf <= pf_alvo) == passa
        if k.any():
            im = ax.scatter(d.x[k], d.y[k], c=lg[k], cmap=MAPA_PF, vmin=a, vmax=b, marker=m, s=44, zorder=3, label=nome,
                            edgecolors="#5b6573" if passa else LARANJA, linewidths=.6 if passa else 1.5)
    for i, q in enumerate(furos):
        ax.plot(q.x, q.y, "v", color=TINTA, ms=7, mec="white", label="Sondagem" if i == 0 else None, zorder=4)
        ax.annotate(q.nome, (q.x, q.y), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=8, zorder=5,
                    bbox={"fc": "white", "ec": "none", "alpha": .75, "pad": .5})
    for x in (ax.xaxis, ax.yaxis):
        _virgula(x)
    cb = f.colorbar(im, ax=ax, shrink=.8, ticks=np.arange(a, b + 1))
    cb.ax.set_yticklabels([rf"$10^{{{int(t)}}}$" for t in np.arange(a, b + 1)])
    cb.set_label("Probabilidade de falha (pf)")
    ax.set(xlabel="x (m)", ylabel="y (m)", xlim=lim[:2], ylim=lim[2:], aspect="equal")
    ax.legend(frameon=False, fontsize=9, loc="lower center", bbox_to_anchor=(.5, 1), ncols=3)
    return f


def salvar(funcao, *args, formato="png") -> bytes:
    """Desenha com o estilo do relatório e devolve os bytes."""
    with rc_context(RC):
        fig = funcao(*args)
        b = io.BytesIO()
        fig.savefig(b, format=formato, dpi=200, facecolor="white")
    return b.getvalue()


# ------------------------------------------------------------------ projeto inverso (Fase 7)
def _marca(ax, x, texto, cor, estilo="--"):
    ax.axvline(x, color=cor, ls=estilo, lw=1.3, label=texto)


def inverso_beta(v, eixo):
    t, k = v.todo, v.rotulo[3]
    f, ax = _nova()
    for q in v.trechos[1:]:
        ax.plot([a["x"] for a in q.pontos], [a["beta"] for a in q.pontos], color="#C3C8D0", lw=1, label="Cada sondagem" if q is v.trechos[1] else None)
    ax.plot([a["x"] for a in t.pontos], [a["beta"] for a in t.pontos], "o-", color=AZUL, lw=2, ms=4, label="Terreno todo")
    ax.axhline(v.beta_alvo, color=TINTA, lw=1, ls="--", label=f"Alvo ({num(v.beta_alvo)})")
    if t.alvo.adotado is not None:
        _marca(ax, t.alvo.adotado, f"Pelo alvo ({num(t.alvo.adotado, k)} m)", AZUL)
    if t.norma.adotado is not None:
        _marca(ax, t.norma.adotado, f"Pela norma ({num(t.norma.adotado, k)} m)", LARANJA, ":")
    ax.set(xlabel=eixo, ylabel="Índice de confiabilidade (β)")
    for e in (ax.xaxis, ax.yaxis):
        _virgula(e)
    ax.legend(frameon=False, fontsize=9)
    return f


def inverso_custo(v, eixo):
    c, t, k = v.custos, v.todo, v.rotulo[3]
    f, ax = _nova(3.9)
    x, i = c["x"], c["otimo"]
    ax.plot(x, c["inicial"] / 1e3, color=CINZA, lw=1.6, label="Custo inicial")
    ax.plot(x, c["risco"] / 1e3, color=CINZA, lw=1.6, ls="--", label="Risco: pf × custo da falha")
    ax.plot(x, c["total"] / 1e3, color=AZUL, lw=2.2, label="Custo total esperado")
    ax.plot(x[i], c["total"][i] / 1e3, "o", color=AZUL, ms=9, mec="white", zorder=5, label=f"Mínimo ({num(x[i], k)} m)")
    if t.norma.adotado is not None:
        _marca(ax, t.norma.adotado, f"Pela norma ({num(t.norma.adotado, k)} m)", LARANJA, ":")
    if t.alvo.adotado is not None:
        _marca(ax, t.alvo.adotado, f"Pelo alvo ({num(t.alvo.adotado, k)} m)", TINTA)
    base = c["total"][i] / 1e3
    ax.set(xlabel=eixo, ylabel="Custo por estaca (mil R$)", ylim=(0, min(c["total"].max() / 1e3 * 1.05, base * 4) or 1))
    for e in (ax.xaxis, ax.yaxis):
        _virgula(e)
    ax.legend(frameon=False, fontsize=9)
    return f


def inverso_cv(v, eixo):
    cv, x, atual = v.curva_cv
    f, ax = _nova(3.2)
    ax.plot(cv, x, "o-", color=AZUL, lw=2, ms=5, label=f"Para o alvo de {num(v.beta_alvo)}")
    if v.todo.norma.adotado is not None:
        ax.axhline(v.todo.norma.adotado, color=LARANJA, ls=":", lw=1.5, label="Pela norma, qualquer que seja a dispersão")
    ax.axvline(atual, color=TINTA, ls="--", lw=1, label=f"Este projeto ({num(atual)})")
    ax.set(xlabel="Coeficiente de variação (CV) da resistência, solo e método", ylabel=eixo)
    for e in (ax.xaxis, ax.yaxis):
        _virgula(e)
    ax.legend(frameon=False, fontsize=9)
    return f
