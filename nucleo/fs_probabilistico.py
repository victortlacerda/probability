r"""Fator de segurança probabilístico de Aoki: fórmulas fechadas (capítulo 8 e literatura brasileira).

Resistência R e solicitação S independentes, com coeficientes de variação (CV)
:math:`v_R` e :math:`v_S` e fator de segurança médio :math:`FS = \mu_R/\mu_S`:

.. math::
   \beta_{normal} = \frac{1 - 1/FS}{\sqrt{v_R^2 + (v_S/FS)^2}} \qquad
   \beta_{lognormal} = \frac{\ln\left(FS\sqrt{\dfrac{1+v_S^2}{1+v_R^2}}\right)}
   {\sqrt{\ln\left[(1+v_R^2)(1+v_S^2)\right]}}

Referências: Barros et al. (2010); Batista, Rubatino e Duarte (2022); Ang e Tang (2007);
curso, capítulos 8.1 e 8.2.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy import stats

Z05 = 1.645
DISTRIBUICOES = ("lognormal", "normal")


def beta_fs(fs, vR, vS, distribuicao: str = "lognormal"):
    """Índice de confiabilidade β a partir do fator de segurança (FS) médio. Aceita vetores.

    >>> round(float(beta_fs(2.08, 0.117, 0.081, 'normal')), 2)
    4.21
    """
    fs, vR, vS = (np.asarray(a, float) for a in (fs, vR, vS))
    if distribuicao == "normal":
        return (1 - 1 / fs) / np.sqrt(vR ** 2 + (vS / fs) ** 2)
    if distribuicao == "lognormal":
        return np.log(fs * np.sqrt((1 + vS ** 2) / (1 + vR ** 2))) / np.sqrt(
            np.log((1 + vR ** 2) * (1 + vS ** 2)))
    raise ValueError(f"Distribuição deve ser uma de {DISTRIBUICOES}.")


def pf_fs(fs, vR, vS, distribuicao: str = "lognormal"):
    r"""Probabilidade de falha :math:`p_f = \Phi(-\beta)`."""
    return stats.norm.sf(beta_fs(fs, vR, vS, distribuicao))


def fs_para_beta(beta: float, vR: float, vS: float, distribuicao: str = "lognormal") -> float:
    r"""Fator de segurança (FS) médio necessário para atingir β.

    Normal: :math:`FS = [1 + \beta\sqrt{v_S^2 + v_R^2 - \beta^2 v_S^2 v_R^2}]/(1 - \beta^2 v_R^2)`.
    Devolve infinito se :math:`\beta v_R \ge 1`: na normal nenhum FS atinge esse β.
    """
    if distribuicao == "normal":
        if beta * vR >= 1:
            return float("inf")
        return float((1 + beta * np.sqrt(vS ** 2 + vR ** 2 - (beta * vS * vR) ** 2))
                     / (1 - (beta * vR) ** 2))
    if distribuicao == "lognormal":
        a, b = 1 + vR ** 2, 1 + vS ** 2
        return float(np.sqrt(a / b) * np.exp(beta * np.sqrt(np.log(a * b))))
    raise ValueError(f"Distribuição deve ser uma de {DISTRIBUICOES}.")


def cv_carga_total(razao_ql_qd: float, cv_qd: float, cv_ql: float) -> float:
    """CV da carga total Q = QD + QL, com QD e QL independentes (curso, 8.1).

    >>> round(cv_carga_total(0.2, 0.07, 0.29), 3)
    0.076
    """
    return float(np.hypot(cv_qd, razao_ql_qd * cv_ql) / (1 + razao_ql_qd))


def cv_produto(*cvs) -> float:
    r"""CV exato do produto de variáveis independentes: :math:`\sqrt{\prod(1+v_i^2) - 1}`."""
    return float(np.sqrt(np.prod([1 + v ** 2 for v in cvs]) - 1))


@dataclass(frozen=True)
class Decomposicao:
    """Decomposição do fator de segurança (FS) em fatores parciais (Barros et al., 2010)."""
    fs: float
    gama_S: float
    gama_R: float
    gama_f_gama_m: float

    @property
    def fs_caracteristico(self) -> float:
        """Fator de segurança característico Rk/Sk, igual a γf·γm."""
        return self.gama_f_gama_m


def decompor_fs(fs: float, vR: float, vS: float) -> Decomposicao:
    r"""Separa FS em :math:`(\gamma_S\gamma_R)(\gamma_f\gamma_m)` com quantis de 5% da normal.

    :math:`\gamma_S = 1 + 1{,}645 v_S` e :math:`\gamma_R = 1/(1 - 1{,}645 v_R)`. Com
    :math:`v_R \ge 0{,}608` a resistência característica normal não é positiva.
    """
    gS = 1 + Z05 * vS
    rk = 1 - Z05 * vR
    gR = 1 / rk if rk > 0 else float("inf")
    return Decomposicao(fs, gS, gR, fs / (gS * gR) if np.isfinite(gR) else 0.0)
