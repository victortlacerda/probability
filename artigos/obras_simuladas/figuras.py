"""Figuras dos artigos das obras simuladas. Cada função devolve um PNG."""
from __future__ import annotations

import io
import re

import numpy as np
from matplotlib import rc_context
from matplotlib.figure import Figure
from matplotlib.patches import Circle, Polygon, Rectangle
from matplotlib.text import Text
from matplotlib.ticker import FuncFormatter

AZUL, CINZA, CLARO, ESC = "#1566d1", "#8a8f98", "#cfd6e0", "#222222"
LARANJA = "#c65a00"
SOLO = ("#efe3cf", "#dfcaa4", "#cdb083")
RC = {"font.family": "STIXGeneral", "mathtext.fontset": "stix", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#666666", "axes.linewidth": .7}
PT = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))


def _v(x, c=2):
    return f"{x:.{c}f}".replace(".", ",")


def _ind(s):
    """Índices em Unicode viram matemática, porque a fonte não tem esses sinais."""
    return re.sub("[₀-₉]", lambda m: f"$_{ord(m[0]) - 0x2080}$", s)


def painel(*fs, h=2.7, larg=None):
    """Monta 1 ou 2 desenhos lado a lado; cada um é uma função que recebe os eixos."""
    with rc_context(RC):
        f = Figure(figsize=(6.3, h), layout="constrained")
        ax = f.subplots(1, len(fs), squeeze=False, width_ratios=larg)[0]
        for a, d, l in zip(ax, fs, "ab"):
            d(a)
            if len(fs) > 1:
                nome = a.get_title()
                a.set_title("")
                a.set_title(f"({l}) {nome}", fontsize=10, loc="left")
        for x in f.findobj(Text):
            x.set_text(_ind(x.get_text()))
        b = io.BytesIO()
        f.savefig(b, dpi=220)
        return b.getvalue()


def eixos(a, x="", y="", t="", grade="y"):
    a.set_xlabel(x)
    a.set_ylabel(y)
    a.set_title(t)
    if grade:
        a.grid(axis=grade, color="#e6e6e6", lw=.6)
        a.set_axisbelow(True)


def ensaios(lab, nomes):
    """Frequência acumulada dos ensaios contra as duas distribuições ajustadas."""
    def um(k, rot):
        def d(a):
            x = np.sort(lab[k]["dados"])
            a.plot(x, (np.arange(len(x)) + .5) / len(x), "o", ms=4, color=ESC, label="Ensaios")
            g = np.linspace(x[0] * .8, x[-1] * 1.15, 200)
            for tipo, c, e in (("lognormal", AZUL, "-"), ("normal", LARANJA, "--")):
                a.plot(g, lab[k]["ajuste"][tipo].variavel.cdf(g), e, color=c, lw=1.4, label=tipo.capitalize())
            eixos(a, rot, "Frequência acumulada", "")
            a.xaxis.set_major_formatter(PT)
            a.yaxis.set_major_formatter(PT)
            a.legend(frameon=False, fontsize=8)
        return d
    return painel(*(um(k, r) for k, r in nomes))


def histograma(cen, saida, nomes, xmax=None, xl="Fator de segurança (FS)"):
    def d(a):
        fim = xmax or float(np.quantile(cen[0].saidas[saida].amostra, .998))
        b = np.linspace(0, fim, 90)
        for c, cor, al in zip((next(c for c in cen if c.nome == n) for n in nomes), (AZUL, LARANJA), (.55, .45)):
            a.hist(c.saidas[saida].amostra, b, density=True, color=cor, alpha=al, label=c.nome)
        a.axvline(1, color=ESC, lw=1)
        a.set_xlim(0, fim)
        eixos(a, xl, "Densidade", "Fator de segurança", None)
        a.legend(frameon=False, fontsize=7.5, loc="upper right")
        a.set_ylim(0, a.get_ylim()[1] * 1.45)
        a.yaxis.set_major_formatter(PT)
        a.xaxis.set_major_formatter(PT)
    return d


def barras(nomes, valores, x, t="", casas=2, marcas=(), cor=AZUL):
    """Barras horizontais com o valor escrito."""
    def d(a):
        y = np.arange(len(nomes))[::-1]
        a.barh(y, valores, color=cor, height=.62)
        m = max(max(valores), 0)
        for i, v in zip(y, valores):
            a.text(max(v, 0) + .02 * m, i, _v(v, casas), va="center", fontsize=8.5)
        a.set_yticks(y, [_ind(n) for n in nomes], fontsize=8.5)
        a.set_xlim(min(0, min(valores) * 1.1), m * 1.18)
        for k in marcas:
            a.axvline(k, color=LARANJA, lw=1, ls="--")
        eixos(a, x, "", t, "x")
        a.xaxis.set_major_formatter(PT)
    return d


def tornado(saida, rot):
    def d(a):
        ls = saida.tornado[:7][::-1]
        for i, (k, lo, hi) in enumerate(ls):
            a.barh(i, hi - saida.fs_medios, left=saida.fs_medios, color=AZUL, height=.6)
            a.barh(i, lo - saida.fs_medios, left=saida.fs_medios, color=CINZA, height=.6)
        a.set_yticks(range(len(ls)), [_ind(rot[k]) for k, *_ in ls], fontsize=8.5)
        a.axvline(saida.fs_medios, color=ESC, lw=.8)
        eixos(a, "FS em 5% (cinza) e 95% (azul)", "", "Uma variável por vez", "x")
        a.xaxis.set_major_formatter(PT)
    return d


def curva_beta(series, alvos, x, t="Índice de confiabilidade", adotados=(), inverte=False, teto=None):
    def d(a):
        for (nome, xs, b), c, e in zip(series, (AZUL, LARANJA, CINZA), ("-", "--", "-.")):
            a.plot(xs, b, e, color=c, lw=1.5, marker="o" if len(xs) < 25 else None, ms=3, label=nome)
        for k in alvos:
            a.axhline(k, color=ESC, lw=.7, ls=":")
            a.annotate(_v(k), (1, k), xycoords=("axes fraction", "data"), fontsize=8, va="bottom", ha="right")
        for xx, yy, tx in adotados:
            a.plot([xx], [yy], "s", color=ESC, ms=5)
            a.annotate(tx, (xx, yy), xytext=(6, -11), textcoords="offset points", fontsize=8)
        if teto:
            a.set_ylim(None, teto)
        if inverte:
            a.invert_xaxis()
        eixos(a, x, "Índice de confiabilidade (β)", t)
        if len(series) > 1:
            a.legend(frameon=False, fontsize=8, loc="upper left")
        a.xaxis.set_major_formatter(PT)
        a.yaxis.set_major_formatter(PT)
    return d


def curva_custo(v, custo, x, milhar="mil reais", inverte=False, teto=None):
    def d(a):
        a.plot(v["x"], custo["c0"] / 1e3, color=CINZA, lw=1.2, label="Só construção")
        for c, cor, e in zip(custo["casos"], (AZUL, LARANJA, ESC), ("-", "--", "-.")):
            a.plot(v["x"], c["total"] / 1e3, e, color=cor, lw=1.4, label=f"Falha de R$ {c['cf'] / 1e3:,.0f} mil".replace(",", "."))
            a.plot([c["x"]], [c["min"] / 1e3], "o", color=cor, ms=5)
        a.set_ylim(custo["c0"].min() / 1e3 * .7, teto or custo["casos"][-1]["min"] / 1e3 * 2)
        if inverte:
            a.invert_xaxis()
        eixos(a, x, f"Custo esperado ({milhar})", "Custo total esperado")
        a.legend(frameon=False, fontsize=7.5)
        a.xaxis.set_major_formatter(PT)
        a.yaxis.set_major_formatter(PT)
    return d


# ------------------------------------------------------------------ desenhos das obras
def _cota(a, x0, y0, x1, y1, t, dx=0., dy=0.):
    a.annotate("", (x0, y0), (x1, y1), arrowprops={"arrowstyle": "<->", "lw": .7, "color": ESC, "shrinkA": 0, "shrinkB": 0})
    a.text((x0 + x1) / 2 + dx, (y0 + y1) / 2 + dy, t, fontsize=8, ha="center", va="center", bbox={"fc": "white", "ec": "none", "pad": .8, "alpha": .85})


def _limpa(a, t=""):
    a.set_aspect("equal")
    a.axis("off")
    a.set_title(t)


def obra_sapatas(r):
    cor = {"Canto": CLARO, "Borda": "#7fa9e6", "Centro": AZUL}

    def planta(a):
        for i, x in enumerate((0, 5, 10, 15)):
            for j, y in enumerate((0, 5, 10)):
                g = "Centro" if i in (1, 2) and j == 1 else "Canto" if i in (0, 3) and j in (0, 2) else "Borda"
                B = r["grupos"][g]["B"]
                a.add_patch(Rectangle((x - B / 2, y - B / 2), B, B, fc=cor[g], ec=ESC, lw=.7))
                a.add_patch(Rectangle((x - .2, y - .2), .4, .4, fc=ESC))
        for g, y in zip(cor, (-2.6, -2.6, -2.6)):
            k = list(cor).index(g)
            a.add_patch(Rectangle((-.8 + 6 * k, y - .4), .8, .8, fc=cor[g], ec=ESC, lw=.6))
            a.text(.3 + 6 * k, y, g, fontsize=8, va="center")
        _cota(a, 0, 12, 5, 12, "5 m")
        _cota(a, -2, 0, -2, 5, "5 m")
        a.set_xlim(-3, 17.5)
        a.set_ylim(-3.6, 12.8)
        _limpa(a, "Planta")

    def corte(a):
        B, D = r["B"], 1.5
        a.add_patch(Rectangle((-3, -6.5), 6, 6.5, fc=SOLO[0], ec="none"))
        a.add_patch(Rectangle((-3, -6.5), 6, 1.5, fc=SOLO[1], ec="none"))
        a.plot([-3, 3], [0, 0], color=ESC, lw=1)
        a.plot([-3, 3], [-5, -5], color=AZUL, lw=1, ls="--")
        a.text(2.9, -4.75, "nível d'água", fontsize=8, ha="right", color=AZUL)
        a.add_patch(Polygon([(-B / 2, -D), (B / 2, -D), (B / 2, -D + .25), (.25, -D + .5), (.25, .7), (-.25, .7), (-.25, -D + .5), (-B / 2, -D + .25)], fc="#d9d9d9", ec=ESC, lw=.8))
        a.annotate("", (0, .7), (0, 1.7), arrowprops={"arrowstyle": "->", "lw": 1.2, "color": ESC})
        a.text(.2, 1.35, "G + Q", fontsize=9)
        _cota(a, -B / 2, -D - .35, B / 2, -D - .35, f"B = {_v(B)} m", dy=-.42)
        _cota(a, 2.2, 0, 2.2, -D, "1,5 m")
        a.text(-2.9, -3.7, "silte arenoso\nc', φ' e γ incertos", fontsize=8)
        a.set_xlim(-3, 3)
        a.set_ylim(-6.5, 2)
        _limpa(a, "Corte na sapata central")
    return painel(planta, corte, h=3.3, larg=[1.45, 1])


def obra_estacas(r):
    def planta(a):
        for _, e in r["estacas"].iterrows():
            a.add_patch(Circle((e.x, e.y), .32, fc=AZUL, ec="none"))
        for k, (_, g) in enumerate(r["estacas"].groupby("pilar", sort=False)):
            a.text(g.x.mean(), g.y.max() + .75, g.pilar.iloc[0], fontsize=8, ha="center")
        for f in r["furos"]:
            a.plot([f.x], [f.y], "^", color=LARANJA, ms=6)
            a.text(f.x, f.y - 2.3 if f.nome != 'SP-03' else f.y - 1.3, f.nome, fontsize=7.5, color=LARANJA, ha='center')
        a.set_xlim(0, 29)
        a.set_ylim(-.5, 18.5)
        _limpa(a, "Locação (m)")
        a.axis("on")
        a.grid(False)

    def perfis(a):
        for f in r["furos"]:
            a.plot(f.nspt, f.prof, color=CLARO, lw=1)
        m = np.mean([f.nspt for f in r["furos"]], axis=0)
        a.plot(m, r["furos"][0].prof, color=AZUL, lw=1.8, label="Média dos furos")
        for z, t in ((3, "argila arenosa"), (9.8, "silte arenoso"), (15.5, "areia siltosa")):
            a.text(44, z, t, fontsize=8, ha="right", va="center")
        for z in (6.5, 13.5):
            a.axhline(z, color=CINZA, lw=.6, ls=":")
        a.axhline(1 + r["L"], color=LARANJA, lw=1, ls="--")
        a.text(44, .7 + r["L"], "ponta das estacas", fontsize=8, color=LARANJA, ha="right", va="bottom")
        a.set_ylim(22.5, 0)
        a.set_xlim(0, 46)
        eixos(a, "N do ensaio SPT", "Profundidade (m)", "Sondagens", None)
        a.legend(frameon=False, fontsize=8, loc="lower left")
    return painel(planta, perfis, h=3.2, larg=[1.4, 1])


def obra_muro(r):
    g, B = r["geo"], r["B"]
    H, bp, bt, bb, hb, D = (g[k] for k in ("H", "bp", "bt", "bb", "hb", "D"))

    def corte(a):
        a.add_patch(Polygon([(bp + bb, hb), (B, hb), (B, 0), (B + 2.2, 0), (B + 2.2, H), (bp + bb, H)], fc=SOLO[1], ec="none"))
        a.add_patch(Rectangle((-2, -1.4), B + 4.2, 1.4, fc=SOLO[0], ec="none"))
        a.add_patch(Rectangle((-2, 0), 2, D, fc=SOLO[0], ec="none"))
        a.add_patch(Rectangle((0, hb), bp, D - hb, fc=SOLO[0], ec="none"))
        a.add_patch(Polygon([(0, 0), (B, 0), (B, hb), (bp + bb, hb), (bp + bb, H), (bp + bb - bt, H), (bp, hb), (0, hb)], fc="#d9d9d9", ec=ESC, lw=.9))
        for x in np.linspace(bp + bb + .3, B + 2, 7):
            a.annotate("", (x, H), (x, H + .45), arrowprops={"arrowstyle": "->", "lw": .7, "color": ESC})
        a.text(B + .4, H + .6, "q", fontsize=9)
        _cota(a, -.5, 0, -.5, H, "5,0 m")
        _cota(a, 0, -.45, B, -.45, f"B = {_v(B)} m")
        _cota(a, -1.6, 0, -1.6, D, "1,0 m")
        a.text(B - .1, 2.7, "aterro compactado\nφ'₁, γ₁", fontsize=8, ha="center")
        a.text(B / 2, -1.05, "solo de fundação: c'₂, φ'₂", fontsize=8, ha="center")
        a.set_xlim(-2, B + 2.2)
        a.set_ylim(-1.4, H + 1)
        _limpa(a, "Seção do muro")

    def fsbeta(a):
        nomes = ["Tombamento", "Deslizamento", "Base"]
        x = np.arange(3)
        f = [float(r["det"][m]) / r["mins"][m] for m in r["modos"]]
        b = [r["form"][m].beta for m in r["modos"]]
        a.bar(x, b, .55, color=[AZUL if v > 4 else LARANJA for v in b])
        for i in range(3):
            a.text(i, b[i] + .15, f"β = {_v(b[i], 1)}\nFS = {_v(f[i] * r['mins'][r['modos'][i]])}", ha="center", fontsize=8)
        a.set_xticks(x, nomes, fontsize=8.5)
        a.set_ylim(0, 11)
        eixos(a, "", "Índice de confiabilidade (β)", "Resultado por verificação")
    return painel(corte, fsbeta, h=3.1, larg=[1.25, 1])


def obra_cortina(r):
    H, D, z1, d = r["H"], r["D"], r["geo"]["t1"], r["det"]
    Z = D / 1.2

    def corte(a):
        a.add_patch(Rectangle((0, -z1), 4, z1, fc=SOLO[0], ec="none"))
        a.add_patch(Rectangle((0, -H - D - .8), 4, H + D + .8 - z1, fc=SOLO[1], ec="none"))
        a.add_patch(Rectangle((-3.4, -H - D - .8), 3.4, D + .8, fc=SOLO[1], ec="none"))
        a.add_patch(Rectangle((-.25, -H - D), .5, H + D, fc="#d9d9d9", ec=ESC, lw=.9))
        for x in np.linspace(.6, 3.8, 6):
            a.annotate("", (x, 0), (x, .6), arrowprops={"arrowstyle": "->", "lw": .7, "color": ESC})
        a.text(2, .75, "q", fontsize=9)
        _cota(a, -.8, 0, -.8, -H, f"H = {_v(H, 1)} m")
        _cota(a, -.8, -H, -.8, -H - D, f"D = {_v(D)} m")
        a.plot([-3.4, -.25], [-H, -H], color=AZUL, lw=1, ls="--")
        a.text(-3.3, -H + .25, "NA", fontsize=8, color=AZUL)
        a.text(2.2, -1.6, "camada 1\nc'₁, φ'₁, γ₁", fontsize=8, ha="center")
        a.text(2.2, -7, "camada 2\nφ'₂", fontsize=8, ha="center")
        a.set_xlim(-3.4, 4)
        a.set_ylim(-H - D - .8, 1.3)
        _limpa(a, "Seção")

    def emp(a):
        za, pa = [], []
        for t in d["trechos"]:
            if t[1] > t[0]:
                za += [t[0], t[1]]
                pa += [max(float(t[2]), 0), max(float(t[3]), 0)]
        za += [H, H + Z]
        pa += [float(d["pa"]), float(d["pa"] + d["K2"] * d["sub"] * Z)]
        a.fill_betweenx([-v for v in za], 0, pa, color=LARANJA, alpha=.45, label="Ativo")
        a.fill_betweenx([-H, -H - Z], 0, [0, -float(d["Kp"] * d["sub"] * Z)], color=AZUL, alpha=.45, label="Passivo")
        a.axvline(0, color=ESC, lw=1)
        a.plot([0], [-H - Z], "o", color=ESC, ms=4)
        a.text(8, -H - Z - .35, "C", fontsize=9)
        eixos(a, "Empuxo (kPa)", "Profundidade (m)", "Empuxos nos valores médios", None)
        a.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{abs(v):g}"))
        a.xaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{abs(v):g}"))
        a.legend(frameon=False, fontsize=8, loc="upper left")
    return painel(corte, emp, h=3.6)


def obra_talude(r):
    """Seção original e a abatida, com o nível d'água na mediana."""
    H = 10.0
    ad = r["adotada"]

    def corte(a):
        x40, xa = H / np.tan(np.radians(40)), H / np.tan(np.radians(ad))
        a.add_patch(Polygon([(-8, -5), (-8, 0), (0, 0), (x40, H), (34, H), (34, -5)], fc=SOLO[0], ec=ESC, lw=.8))
        a.plot([0, xa], [0, H], color=AZUL, lw=1.6, ls="--")
        a.fill([0, x40, xa], [0, H, H], color=AZUL, alpha=.18)
        a.text(xa + .6, H + .5, f"seção abatida a {ad:.0f}°", fontsize=8.5, color=AZUL)
        a.text(1.5, H * .62, "40°", fontsize=9, ha="center")
        z = r["agua"]
        a.plot(*z, color="#2a7f9e", lw=1.1)
        a.text(33.5, z[1][-1] - 1.1, "nível d'água (mediana)", fontsize=8, ha="right", color="#2a7f9e")
        _cota(a, -3, 0, -3, H, "10 m")
        a.text(18, -2.8, "solo homogêneo: c', φ' e γ incertos", fontsize=8.5, ha="center")
        a.set_xlim(-8, 34)
        a.set_ylim(-5, 12)
        _limpa(a)
    return painel(corte, h=2.6)


def rodadas(prog):
    def d(a):
        for (n, p), c, m in zip(((k, v) for k, v in prog.items() if k != "validacao"), (AZUL, LARANJA, CINZA), "os^"):
            h = p["estudo"].historico_beta
            a.plot(range(1, len(h) + 1), h, "-", marker=m, color=c, ms=5, label=n)
        a.set_xticks((1, 2, 3))
        a.set_ylim(.8, 2.3)
        eixos(a, "Rodada de 25 análises", "Índice de confiabilidade (β)", "Convergência")
        a.legend(frameon=False, fontsize=7.5, loc="upper right")
        a.yaxis.set_major_formatter(PT)
    return d


def validacao(v):
    def d(a):
        a.plot(v["fs"], v["sup"], ".", ms=3, color=AZUL, alpha=.6)
        L = (float(min(v["fs"].min(), v["sup"].min())), float(max(v["fs"].max(), v["sup"].max())))
        a.plot(L, L, color=ESC, lw=.8)
        eixos(a, "FS do Slide", "FS da superfície", "Conferência", "both")
        a.xaxis.set_major_formatter(PT)
        a.yaxis.set_major_formatter(PT)
    return d
