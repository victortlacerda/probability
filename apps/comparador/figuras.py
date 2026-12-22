"""Figuras do comparador: as mesmas na tela, na memória de cálculo e na animação (GIF)."""
from __future__ import annotations

import io

import numpy as np
from contourpy import contour_generator
from matplotlib import rc_context
from matplotlib.patches import PathPatch
from matplotlib.path import Path

from ..cenarios_mc.figuras import AZUL, AZUL_CLARO, CINZA, LARANJA, RC, TINTA, _nova, _virgula, salvar  # noqa: F401
from ..comum.formato import num

VERDE = "#1B8A5A"


def contornos(s, passo=4):
    """Linhas de G = 0 e polígonos de G < 0, em listas de pontos."""
    G = np.where(np.isfinite(s["G"]), s["G"], np.nan)
    c = contour_generator(s["x"], s["y"], np.ma.masked_invalid(G))
    r = lambda p: [[round(float(a), passo), round(float(b), passo)] for a, b in p]
    linhas = [r(x) for x in c.lines(0.0)]
    pol, des = c.filled(-1e300, 0.0)
    areas = [[r(p[o[k]:o[k + 1]]) for k in range(len(o) - 1)] for p, o in zip(pol, des)]
    return linhas, areas


def comparacao(linhas, ic, ref, tol, n_min):
    """β de cada método, com a faixa aceita em torno da referência, e número de avaliações."""
    from matplotlib.figure import Figure
    f = Figure(figsize=(6.6, 2.75), layout="constrained")
    a, b = f.subplots(1, 2, sharey=True)
    y = np.arange(len(linhas))[::-1]
    for ax in (a, b):
        ax.grid(axis="x", alpha=.25)
        ax.set_axisbelow(True)
    val = [x[1] for x in linhas if x[1] is not None and np.isfinite(x[1])]
    if np.isfinite(ref):
        a.axvspan(ref - tol, ref + tol, color=AZUL, alpha=.13, lw=0)
        a.axvline(ref, color=TINTA, lw=1, ls="--")
        val += [ref - tol, ref + tol]
    for yi, (_, v, _, ok) in zip(y, linhas):
        if v is None or not np.isfinite(v):
            a.text(.02, yi, "não calculado", transform=a.get_yaxis_transform(), va="center", fontsize=9, color=TINTA)
            continue
        a.plot(v, yi, "o" if ok is not False else "X", ms=9, color=AZUL if ok is not False else LARANJA, zorder=3)
        a.annotate(num(v, 3), (v, yi), xytext=(0, 7), textcoords="offset points", ha="center", fontsize=9, bbox={"fc": "white", "ec": "none", "pad": .4, "alpha": .8})
    lo, hi = (min(val), max(val)) if val else (0, 1)
    m = .16 * (hi - lo or 1)
    a.set(yticks=y, yticklabels=[x[0] for x in linhas], xlabel="Índice de confiabilidade (β)", xlim=(lo - m, hi + m), ylim=(-.5, len(linhas) - .35))
    n = [max(x[2], .5) for x in linhas]
    b.barh(y, n, height=.5, color=AZUL_CLARO)
    for yi, x in zip(y, linhas):
        b.annotate(num(x[2], 0), (max(x[2], n_min or 0) if yi == 0 else max(x[2], .5), yi), xytext=(4, 0), textcoords="offset points", va="center", fontsize=9)
    if n_min:
        b.plot([n_min] * 2, [y[-1] - .32, y[-1] + .32], color=TINTA, lw=1.6)
    b.set(xscale="log", xlabel="Avaliações da função (escala log)", xlim=(1, max(n) * 40))
    _virgula(a.xaxis)
    b.xaxis.set_major_formatter(lambda v, _: num(v, 0) if v < 1e4 else f"$10^{{{int(round(np.log10(v)))}}}$")
    return f


def formas(lista, exato):
    """β de cada método para cada modo de escrever a mesma falha."""
    f, ax = _nova(2.9)
    y = np.arange(len(lista))[::-1]
    ax.grid(axis="y", visible=False)
    for k, (m, nome, cor, marca) in enumerate((("fosm", "FOSM", LARANJA, "X"), ("pem", "PEM", VERDE, "D"), ("form", "FORM", AZUL, "o"))):
        p = [(getattr(x, m), yi + .2 - .2 * k) for x, yi in zip(lista, y) if getattr(x, m) is not None]
        if p:
            ax.plot(*zip(*p), ls="", marker=marca, ms=8, color=cor, label=nome)
        for v, yi in p:
            ax.annotate(num(v, 3), (v, yi), xytext=(9, 0), textcoords="offset points", va="center", fontsize=8.5)
    if np.isfinite(exato):
        ax.axvline(exato, color=TINTA, lw=1, ls="--", label="Referência")
    v = [getattr(x, m) for x in lista for m in ("fosm", "pem", "form") if getattr(x, m) is not None] + ([exato] if np.isfinite(exato) else [])
    lo, hi = min(v), max(v)
    d = max(hi - lo, .05)
    ax.set(yticks=y, yticklabels=[f"g = {x.nome}" for x in lista], xlabel="Índice de confiabilidade (β)", ylim=(-.5, len(lista) - .5), xlim=(lo - .1 * d, hi + .17 * d))
    _virgula(ax.xaxis)
    ax.legend(frameon=False, fontsize=9, ncols=4, loc="lower center", bbox_to_anchor=(.5, 1))
    return f


def convergencia(dist, beta):
    """Distância da origem a cada ponto visitado."""
    f, ax = _nova(2.6)
    k = np.arange(len(dist))
    ax.axhline(beta, color=TINTA, lw=1, ls="--", label=f"β = {num(beta, 3)}")
    ax.plot(k, dist, "-o", color=AZUL, lw=2, ms=6, label="Distância do ponto à origem")
    ax.set(xlabel="Iteração", ylabel="Distância à origem", ylim=(0, 1.15 * max(max(dist), beta)))
    ax.xaxis.get_major_locator().set_params(integer=True)
    _virgula(ax.yaxis)
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    return f


def pesos(itens, correlacionado):
    """Parcela da incerteza de cada variável no ponto de projeto e no ponto das médias."""
    f, ax = _nova(1.4 + .5 * len(itens))
    ax.grid(axis="y", visible=False)
    y = np.arange(len(itens))[::-1]
    nome = "FORM, no ponto de projeto (" + ("γ²" if correlacionado else "α²") + ")"
    for d, i, cor, r in ((.18, 1, AZUL, nome), (-.18, 2, CINZA, "FOSM, no ponto das médias")):
        v = [100 * x[i] for x in itens]
        ax.barh(y + d, v, height=.32, color=cor, label=r)
        for yi, x in zip(y + d, v):
            ax.text(max(x, 0) + 1, yi, f"{num(x, 1)}%", va="center", fontsize=9)
    ax.axvline(0, color=TINTA, lw=.8)
    ax.set(yticks=y, yticklabels=[x[0] for x in itens], xlabel="Parcela da incerteza (%)", xlim=(min(0, 110 * min(x[2] for x in itens)), 112))
    ax.legend(frameon=False, fontsize=9, ncols=2, loc="lower center", bbox_to_anchor=(.5, 1))
    return f


def plano(d, quadro=None, titulo=None):
    """Espaço normal padrão com a superfície de falha e as iterações até ``quadro`` (padrão: o último)."""
    from matplotlib.figure import Figure
    q = d["quadros"][-1 if quadro is None else quadro]
    L, t, k, fim = d["alcance"], d["trilha"], q["k"], q["fase"] == "fim"
    f = Figure(figsize=(6.0, 6.0 if titulo is None else 6.9), layout="constrained")
    ax = f.add_subplot()
    for a in d["areas"]:
        v, c = [], []
        for anel in a:
            v += anel
            c += [Path.MOVETO] + [Path.LINETO] * (len(anel) - 2) + [Path.CLOSEPOLY]
        ax.add_patch(PathPatch(Path(v, c), fc=LARANJA, alpha=.16, lw=0))
    ang = np.linspace(0, 2 * np.pi, 200)
    for r in range(1, int(L * 1.4) + 1):
        ax.plot(r * np.cos(ang), r * np.sin(ang), color=CINZA, lw=.6, alpha=.6)
    ax.axhline(0, color=CINZA, lw=.8)
    ax.axvline(0, color=CINZA, lw=.8)
    for i, li in enumerate(d["linhas"]):
        ax.plot(*zip(*li), color=LARANJA, lw=2.2, label="Superfície de falha (g = 0)" if i == 0 else None)
    if fim:
        ax.plot(d["raio"] * np.cos(ang), d["raio"] * np.sin(ang), color=AZUL, lw=1.4, ls="--")
    P = np.array([x["u"] for x in t[: k + 1]])
    ax.plot(P[:, 0], P[:, 1], "-o", color=AZUL, lw=1.4, ms=4.5, alpha=.75, label="Iterações" + (" (projeção no corte)" if d["corte"] else ""))
    if not d["corte"] and not fim:
        j = k if q["fase"] == "reta" else k - 1
        ret = reta(t[j], L)
        if ret:
            ax.plot(*zip(*ret), color=TINTA, lw=1.3, ls=(0, (5, 3)), label="Reta no ponto da iteração")
    ax.plot(0, 0, "+", color=TINTA, ms=11, mew=1.6)
    if fim:
        e = d["estrela"]
        ax.annotate("", e, (0, 0), arrowprops={"arrowstyle": "-|>", "color": TINTA, "lw": 1.8, "shrinkA": 0, "shrinkB": 3})
        rot = f"β = {num(d['raio'], 3)}" if not d["corte"] else f"distância no corte = {num(d['raio'], 3)}"
        n = np.array([-e[1], e[0]]) / (np.hypot(*e) or 1)
        n = n if n[1] >= 0 else -n
        ax.annotate(rot, np.array(e) / 2, xytext=n * 13, textcoords="offset points", ha="center", va="center", fontsize=11, bbox={"fc": "white", "ec": "none", "pad": 1.5, "alpha": .85})
        ax.plot(*e, "*", color=AZUL, ms=17, mec="white", mew=.8, zorder=6, label="Ponto de projeto")
    else:
        ax.plot(*P[-1], "o", color=AZUL, ms=9, mec="white", zorder=6)
    # legenda no canto oposto ao ponto de projeto, fixa em todos os quadros
    canto = ("lower" if d["estrela"][1] > 0 else "upper") + (" left" if d["estrela"][0] > 0 else " right")
    ax.set(xlim=(-L, L), ylim=(-L, L), aspect="equal", xlabel=eixo(d, 0), ylabel=eixo(d, 1))
    _virgula(ax.xaxis, ax.yaxis)
    ax.legend(frameon=True, framealpha=.9, edgecolor="none", fontsize=9, loc=canto)
    if titulo is not None:
        import textwrap
        f.suptitle("\n".join(textwrap.wrap(titulo, 88)[:4]), fontsize=10, x=.02, ha="left")
    return f


def eixo(d, i):
    s = d["simbolos"][i]
    if d["residuo"][i]:
        return f"u de {s}, sem a parte explicada pela correlação"
    return f"u de {s} (normal padrão)"


def reta(p, L):
    """Reta G + ∇G·(u − u_k) = 0 cortada na janela, ou None."""
    (a, b), (x0, y0) = p["grad"], p["u"]
    n2 = a * a + b * b
    if n2 == 0:
        return None
    s = (a * x0 + b * y0 - p["G"]) / n2
    x, y = a * s, b * s                     # ponto da reta mais próximo da origem
    if np.hypot(x, y) > 1.5 * L:
        return None
    m = 3 * L / np.sqrt(n2)
    return [(x - b * m, y + a * m), (x + b * m, y - a * m)]


def animacao(d, dpi=110) -> bytes:
    """GIF das iterações, com a explicação de cada quadro no topo."""
    from PIL import Image
    im = []
    with rc_context(RC):
        for i, q in enumerate(d["quadros"]):
            f = plano(d, i, q["texto"])
            b = io.BytesIO()
            f.savefig(b, format="png", dpi=dpi, facecolor="white")
            im.append(Image.open(b).convert("RGB").quantize(128, dither=Image.Dither.NONE))
    s = io.BytesIO()
    im[0].save(s, format="GIF", save_all=True, append_images=im[1:], duration=[2200] * (len(im) - 1) + [6000], loop=0)
    return s.getvalue()
