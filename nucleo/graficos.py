"""Gráficos de apoio (requer matplotlib): convergência da simulação e sensibilidade do FORM."""
from __future__ import annotations

import numpy as np

AZUL = (21 / 255, 102 / 255, 209 / 255)


def grafico_convergencia(resultado, arquivo: str | None = None, ax=None):
    """Curva de convergência da :math:`\\hat p_f` com a faixa de ±2 desvios padrão.

    Serve para Monte Carlo e amostragem por importância. Salva em ``arquivo``
    (PNG, PDF, SVG) se informado. Retorna o eixo do matplotlib.
    """
    import matplotlib.pyplot as plt
    c = resultado.convergencia
    n, pf, cv = c["n"], c["pf"], c["cv"]
    if ax is None:
        _, ax = plt.subplots(figsize=(7, 4))
    ok = np.isfinite(cv) & (pf > 0)
    ax.plot(n, pf, color=AZUL, lw=1.6, label=r"$\hat p_f$")
    ax.fill_between(n[ok], (pf * (1 - 2 * cv))[ok].clip(min=0), (pf * (1 + 2 * cv))[ok],
                    color=AZUL, alpha=0.15, label=r"$\pm 2\sigma$")
    ax.axhline(resultado.pf, color="0.3", ls="--", lw=1)
    ax.set_xscale("log")
    ax.set_xlabel("número de simulações")
    ax.set_ylabel("probabilidade de falha")
    ax.set_title(f"Convergência — {resultado.metodo}")
    ax.legend()
    ax.grid(alpha=0.3, which="both")
    if arquivo:
        ax.figure.tight_layout()
        ax.figure.savefig(arquivo, dpi=150)
    return ax


def grafico_sensibilidade(resultado_form, arquivo: str | None = None, ax=None):
    """Barras com os fatores de sensibilidade :math:`\\alpha_i^2` do FORM (em %)."""
    import matplotlib.pyplot as plt
    imp = resultado_form.importancia
    nomes = list(imp)
    vals = np.array([imp[k] for k in nomes]) * 100
    sinais = [resultado_form.alfa[k] for k in nomes]
    if ax is None:
        _, ax = plt.subplots(figsize=(6, 0.5 * len(nomes) + 1.5))
    cores = [AZUL if s < 0 else (0.85, 0.55, 0.1) for s in sinais]
    ax.barh(nomes, vals, color=cores)
    for i, v in enumerate(vals):
        ax.text(v + 1, i, f"{v:.1f} %", va="center")
    ax.set_xlabel(r"$\alpha_i^2$ (%)  — azul: resistência; laranja: solicitação")
    ax.set_xlim(0, 110)
    ax.invert_yaxis()
    ax.set_title("Sensibilidade (FORM)")
    if arquivo:
        ax.figure.tight_layout()
        ax.figure.savefig(arquivo, dpi=150)
    return ax
