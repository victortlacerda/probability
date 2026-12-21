"""Gráficos do app de Aoki: Plotly para a tela e Matplotlib para o PDF, com os mesmos dados."""
from __future__ import annotations

import numpy as np
import plotly.graph_objects as go

from geotecnia.estaqueamento import poligonos_voronoi
from nucleo import Variavel, pf_fs

AZUL, LARANJA, TINTA, CINZA = "#1566D1", "#C8650A", "#1F2937", "#9CA3AF"
CORES = {"lognormal": AZUL, "normal": LARANJA}
CVS = (0.10, 0.20, 0.30, 0.40, 0.50)
RAMPA = ("#84b9f3", "#519ced", "#257de0", "#1757ac", "#0b3570")
ESCALA_PF = [[0, "#cce3fd"], [.33, "#84b9f3"], [.66, "#257de0"], [1, "#0b3570"]]
PF_MIN = 1e-8


def num(v, casas=2):
    """Número com vírgula decimal."""
    return f"{v:,.{casas}f}".replace(",", " ").replace(".", ",")


def fpf(p):
    """Probabilidade de falha legível: porcentagem e '1 em N'."""
    if p < 1e-15:
        return "menor que 1 em 10¹⁵"
    n = 1 / p
    if n >= 100:
        n = float(f"{n:.1e}")  # dois algarismos significativos bastam
    if n < 1000:
        um = num(n, 1 if n < 10 else 0)
    elif n < 1e6:
        um = f"{num(n / 1e3, 1 if n < 1e4 else 0)} mil"
    elif n < 1e12:
        v, nome = (n / 1e6, "milhões") if n < 1e9 else (n / 1e9, "bilhões")
        um = f"{num(v, 1)} {nome}"
    else:
        um = f"{num(n / 1e12, 0)} trilhões"
    pct = num(100 * p, 2) if p >= 1e-3 else f"{100 * p:.1e}".replace(".", ",")
    return f"1 em {um} ({pct}%)"


def dados_curvas(vS, dist, fs_ponto):
    fs = np.linspace(1.0, max(4.0, 1.15 * fs_ponto), 160)
    return fs, {cv: np.asarray(pf_fs(fs, cv, vS, dist)) for cv in CVS}


def _base(fig, x, y, altura=440, **kw):
    fig.update_layout(template="plotly_white", height=altura, margin=dict(l=10, r=10, t=70, b=10),
                      font=dict(color=TINTA), separators=", ", xaxis_title=x, yaxis_title=y,
                      legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0), **kw)
    return fig


def _eixo_pf(fig, minimo=PF_MIN):
    fig.update_yaxes(type="log", range=[np.log10(minimo), 0], exponentformat="power", dtick=1)
    return fig


def _linha_alvo(fig, pf_alvo):
    fig.add_hline(y=pf_alvo, line=dict(color=TINTA, dash="dash", width=1))
    # em eixo log a anotação usa log10(y)
    fig.add_annotation(x=0, xref="paper", y=float(np.log10(pf_alvo)), text="pf alvo", showarrow=False,
                       xanchor="left", yanchor="bottom")


def curvas_pf(fs_ponto, vR, vS, dist, pf_alvo):
    fs, cs = dados_curvas(vS, dist, fs_ponto)
    fig = go.Figure()
    for (cv, y), cor in zip(cs.items(), RAMPA):
        fig.add_scatter(x=fs, y=y, mode="lines", line=dict(color=cor, width=2),
                        name=f"Coeficiente de variação {num(cv)}",
                        hovertemplate="FS %{x:.2f}<br>pf %{y:.2e}<extra>CV " + num(cv) + "</extra>")
    p = max(float(pf_fs(fs_ponto, vR, vS, dist)), PF_MIN)
    fig.add_scatter(x=[fs_ponto], y=[p], mode="markers+text", text=["Projeto"], textposition="top right",
                    marker=dict(size=13, color=LARANJA, line=dict(color="white", width=2)), name="Projeto",
                    hovertemplate=f"FS {num(fs_ponto)}<br>CV da resistência {num(vR, 3)}<br>pf {p:.2e}<extra>Projeto</extra>")
    _linha_alvo(fig, pf_alvo)
    return _eixo_pf(_base(fig, "Fator de segurança (FS) médio", "Probabilidade de falha (pf)"))


def pf_comprimento(tab, pf_alvo, L_projeto):
    fig = go.Figure()
    for d in ("lognormal", "normal"):
        fig.add_scatter(x=tab.comprimento, y=tab[f"pf_{d}"].clip(lower=PF_MIN), mode="lines+markers",
                        name=d.capitalize(), line=dict(color=CORES[d], width=2), marker=dict(size=8),
                        customdata=tab.FS,
                        hovertemplate="%{x:.1f} m<br>pf %{y:.2e}<br>FS %{customdata:.2f}<extra>" + d + "</extra>")
    _linha_alvo(fig, pf_alvo)
    fig.add_vline(x=L_projeto, line=dict(color=CINZA, dash="dot", width=1), annotation_text="projeto")
    return _eixo_pf(_base(fig, "Comprimento da estaca (m)", "Probabilidade de falha (pf)"))


def limites_planta(d, furos):
    xs = np.r_[d.x, [f.x for f in furos]]
    ys = np.r_[d.y, [f.y for f in furos]]
    m = max(np.ptp(xs), np.ptp(ys), 1) * 0.08
    return xs.min() - m, xs.max() + m, ys.min() - m, ys.max() + m


def mapa(d, furos, dist, pf_alvo):
    lim = limites_planta(d, furos)
    fig = go.Figure()
    if furos:
        for pol in poligonos_voronoi(furos, lim):
            pol = np.vstack([pol, pol[:1]])
            fig.add_scatter(x=pol[:, 0], y=pol[:, 1], mode="lines", line=dict(color="#D1D5DB", width=1),
                            hoverinfo="skip", showlegend=False)
    pf = d[f"pf_{dist}"].clip(lower=PF_MIN)
    lg = np.log10(pf)
    a, b = np.floor(lg.min()), max(np.ceil(lg.max()), np.floor(lg.min()) + 1)
    ticks = np.arange(a, b + 1)
    for passa, simbolo, nome in ((True, "circle", "Atende à pf alvo"), (False, "diamond", "Não atende à pf alvo")):
        s = d[(d[f"pf_{dist}"] <= pf_alvo) == passa]
        if s.empty:
            continue
        fig.add_scatter(
            x=s.x, y=s.y, mode="markers", name=nome, customdata=np.c_[s.estaca, s.pilar, s.FS, s[f"beta_{dist}"], pf[s.index]],
            marker=dict(symbol=simbolo, size=14, color=lg[s.index], cmin=a, cmax=b, colorscale=ESCALA_PF,
                        line=dict(color="white" if passa else LARANJA, width=1 if passa else 2.5), showscale=bool(passa) or bool((d[f"pf_{dist}"] > pf_alvo).all()),
                        colorbar=dict(title="pf", tickvals=ticks, ticktext=[f"10<sup>{int(t)}</sup>" for t in ticks])),
            hovertemplate="%{customdata[0]} (%{customdata[1]})<br>FS %{customdata[2]:.2f}<br>"
                          "β %{customdata[3]:.2f}<br>pf %{customdata[4]:.2e}<extra></extra>")
    if furos:  # por cima das estacas
        fig.add_scatter(x=[f.x for f in furos], y=[f.y for f in furos], mode="markers+text",
                        text=[f.nome for f in furos], textposition="bottom center", name="Sondagem",
                        marker=dict(symbol="triangle-down", size=12, color=TINTA))
    _base(fig, "x (m)", "y (m)", 560)
    fig.update_xaxes(range=lim[:2], showgrid=False, zeroline=False)
    fig.update_yaxes(range=lim[2:], showgrid=False, zeroline=False, scaleanchor="x")
    return fig


def dados_densidade(res, dist):
    R = Variavel(dist, res.mu_R, max(res.v_R, 1e-6))
    S = Variavel(dist, res.mu_S, max(res.v_S, 1e-6))
    x = np.linspace(max(0, min(res.mu_S * (1 - 4 * res.v_S), res.mu_R * (1 - 4 * res.v_R))),
                    max(res.mu_R * (1 + 4 * res.v_R), res.mu_S * (1 + 4 * res.v_S)), 500)
    return x, R.pdf(x), S.pdf(x)


def densidades(res, dist):
    x, r, s = dados_densidade(res, dist)
    fig = go.Figure()
    fig.add_scatter(x=x, y=s, name="Solicitação (S)", mode="lines", line=dict(color=LARANJA, width=2))
    fig.add_scatter(x=x, y=r, name="Resistência (R), com o viés do método", mode="lines", line=dict(color=AZUL, width=2))
    fig.update_traces(hovertemplate="%{x:.0f} kN<extra></extra>")
    return _base(fig, "Carga ou resistência por estaca (kN)", "Densidade de probabilidade", 380)


def grafico_probabilidade(ajuste, x):
    """Papel de probabilidade: dados sobre a reta 1:1 seguem a distribuição."""
    from scipy.stats import norm
    x = np.sort(x)
    z = norm.ppf((np.arange(1, len(x) + 1) - 0.5) / len(x))
    fig = go.Figure()
    for d in ("lognormal", "normal"):
        fig.add_scatter(x=z, y=ajuste[d].variavel.z_de_x(x), mode="markers", name=d.capitalize(),
                        marker=dict(size=8, color=CORES[d], symbol="circle" if d == "lognormal" else "square"),
                        customdata=x, hovertemplate="R = %{customdata:.0f} kN<extra>" + d + "</extra>")
    e = [z[0] - .3, z[-1] + .3]
    fig.add_scatter(x=e, y=e, mode="lines", line=dict(color=CINZA, dash="dash", width=1), name="Aderência perfeita")
    return _base(fig, "Quantil normal padrão dos dados", "Quantil normal padrão da distribuição ajustada", 420)


# ------------------------------------------------------------------ PDF
def figuras_pdf(res, furos, varredura, dist, pf_alvo):
    """Lista de (título, figura do Matplotlib)."""
    from matplotlib.colors import LinearSegmentedColormap
    from matplotlib.figure import Figure
    out = []

    def nova(w=7, h=3.7):
        f = Figure(figsize=(w, h), dpi=160, layout="constrained")
        ax = f.add_subplot()
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(alpha=.25)
        return f, ax

    f, ax = nova()
    x, r, s = dados_densidade(res, dist)
    ax.plot(x, s, color=LARANJA, label="Solicitação (S)")
    ax.plot(x, r, color=AZUL, label="Resistência (R), com o viés do método")
    ax.set(xlabel="Carga ou resistência por estaca (kN)", ylabel="Densidade de probabilidade")
    ax.set_yticks([])
    ax.legend(frameon=False)
    out.append((f"Resistência e solicitação, distribuição {dist}", f))

    f, ax = nova()
    fs, cs = dados_curvas(res.v_S, dist, res.fs)
    for (cv, y), cor in zip(cs.items(), RAMPA):
        ax.semilogy(fs, y, color=cor, label=f"CV = {num(cv)}")
    ax.semilogy([res.fs], [max(res.pf(dist), PF_MIN)], "o", color=LARANJA, ms=9, mec="white", label="Projeto")
    ax.axhline(pf_alvo, color=TINTA, ls="--", lw=1, label="pf alvo")
    ax.set(xlabel="Fator de segurança (FS) médio", ylabel="Probabilidade de falha (pf)", ylim=(PF_MIN, 1))
    ax.legend(frameon=False, ncols=2, fontsize=8, title="Coeficiente de variação (CV) da resistência", title_fontsize=8)
    out.append((f"Probabilidade de falha (pf) em função do fator de segurança (FS), distribuição {dist}", f))

    if varredura is not None and len(varredura):
        f, ax = nova()
        for d, m in (("lognormal", "o-"), ("normal", "s-")):
            ax.semilogy(varredura.comprimento, varredura[f"pf_{d}"].clip(lower=PF_MIN), m, color=CORES[d], ms=5, label=d.capitalize())
        ax.axhline(pf_alvo, color=TINTA, ls="--", lw=1, label="pf alvo")
        ax.set(xlabel="Comprimento da estaca (m)", ylabel="Probabilidade de falha (pf)")
        ax.legend(frameon=False)
        out.append(("Probabilidade de falha (pf) em função do comprimento", f))

    d = res.estacas
    lim = limites_planta(d, furos)
    f, ax = nova(7, min(7, max(3.5, 6 * (lim[3] - lim[2]) / (lim[1] - lim[0]))))
    ax.grid(False)
    for pol in (poligonos_voronoi(furos, lim) if furos else []):
        ax.fill(*pol.T, facecolor="none", edgecolor="#D1D5DB", lw=.8)
    lg = np.log10(d[f"pf_{dist}"].clip(lower=PF_MIN))
    cmap = LinearSegmentedColormap.from_list("pf", [c for _, c in ESCALA_PF])
    a, b = np.floor(lg.min()), max(np.ceil(lg.max()), np.floor(lg.min()) + 1)
    im = None
    for passa, m, nome in ((True, "o", "Atende à pf alvo"), (False, "D", "Não atende à pf alvo")):
        k = (d[f"pf_{dist}"] <= pf_alvo) == passa
        if k.any():
            im = ax.scatter(d.x[k], d.y[k], c=lg[k], cmap=cmap, vmin=a, vmax=b, marker=m, s=48,
                            edgecolors="white" if passa else LARANJA, linewidths=.8 if passa else 1.6, label=nome, zorder=3)
    for i, q in enumerate(furos):
        ax.plot(q.x, q.y, "v", color=TINTA, ms=7, label="Sondagem" if i == 0 else None, zorder=4)
        ax.annotate(q.nome, (q.x, q.y), xytext=(0, -13), textcoords="offset points", ha="center", fontsize=7)
    cb = f.colorbar(im, ax=ax, shrink=.8, ticks=np.arange(a, b + 1))
    cb.ax.set_yticklabels([rf"$10^{{{int(t)}}}$" for t in np.arange(a, b + 1)])
    cb.set_label("Probabilidade de falha (pf)")
    ax.set(xlabel="x (m)", ylabel="y (m)", xlim=lim[:2], ylim=lim[2:], aspect="equal")
    ax.legend(frameon=False, fontsize=8, loc="lower center", bbox_to_anchor=(.5, 1.0), ncols=3)
    out.append((f"Planta com a probabilidade de falha (pf) por estaca, distribuição {dist}", f))
    return out
