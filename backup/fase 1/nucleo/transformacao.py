"""Transformação de Nataf: espaço físico X ⇄ espaço normal padrão U.

Cada variável é levada a uma normal padrão correlacionada
:math:`z_i = \\Phi^{-1}(F_i(x_i))`, e a correlação entre as ``z`` é removida pela
decomposição de Cholesky :math:`\\mathbf{R}_0 = \\mathbf{L}\\mathbf{L}^T`:

.. math::
   \\mathbf{u} = \\mathbf{L}^{-1}\\mathbf{z}, \\qquad \\mathbf{z} = \\mathbf{L}\\mathbf{u}

A correlação "fictícia" :math:`\\rho_{0,ij}` entre as normais é a que reproduz a
correlação :math:`\\rho_{ij}` pedida entre as variáveis físicas:

.. math::
   \\rho_{ij} = \\iint \\frac{x_i - \\mu_i}{\\sigma_i}\\,\\frac{x_j - \\mu_j}{\\sigma_j}\\,
   \\varphi_2(z_i, z_j; \\rho_{0,ij})\\, dz_i\\, dz_j

resolvida aqui por quadratura de Gauss-Hermite e pelo método de Brent. Para duas
normais :math:`\\rho_0 = \\rho`; para duas lognormais há solução fechada,
usada nos testes.

Referências: Liu, P.-L.; Der Kiureghian, A. Multivariate distribution models
with prescribed marginals and covariances. *Probabilistic Engineering
Mechanics*, 1(2), 105-112, 1986. Melchers, R. E.; Beck, A. T. *Structural
Reliability Analysis and Prediction*, 3ª ed., Wiley, 2018, cap. 4.
"""
from __future__ import annotations

import numpy as np
from scipy import optimize

from .distribuicoes import Variavel

_GH_N = 48
_t, _w = np.polynomial.hermite.hermgauss(_GH_N)
_Z = np.sqrt(2.0) * _t
_W = _w / np.sqrt(np.pi)


def correlacao_nataf(vi: Variavel, vj: Variavel, rho: float) -> float:
    """Correlação equivalente :math:`\\rho_0` entre normais padrão para o par (``vi``, ``vj``).

    Levanta ``ValueError`` se ``rho`` não for alcançável com essas marginais.
    """
    if rho == 0:
        return 0.0
    if vi.tipo == "normal" and vj.tipo == "normal":
        return float(rho)
    hi = (vi.x_de_z(_Z) - vi.media) / vi.desvio  # depende só de z_i
    A, B = np.meshgrid(_Z, _Z, indexing="ij")
    WW = np.outer(_W, _W)

    def rho_de(r0):
        z2 = r0 * A + np.sqrt(1 - r0 * r0) * B
        hj = (vj.x_de_z(z2) - vj.media) / vj.desvio
        return float(np.sum(WW * hi[:, None] * hj))

    lim = 0.999999
    f_lo, f_hi = rho_de(-lim) - rho, rho_de(lim) - rho
    if f_lo * f_hi > 0:
        raise ValueError(
            f"Correlação {rho} inalcançável entre {vi.tipo} e {vj.tipo} "
            f"(faixa possível ≈ [{rho_de(-lim):.3f}, {rho_de(lim):.3f}]).")
    return float(optimize.brentq(lambda r: rho_de(r) - rho, -lim, lim, xtol=1e-12))


class Nataf:
    """Modelo probabilístico conjunto pela transformação de Nataf.

    Parâmetros
    ----------
    variaveis : list[Variavel]
        Marginais, na ordem das colunas de ``x``.
    correlacao : array (d, d), opcional
        Matriz de correlação de Pearson entre as variáveis **físicas**.
        ``None`` = independentes.

    Atributos
    ---------
    R : matriz de correlação física pedida.
    R0 : matriz de correlação equivalente entre as normais.
    L : fator de Cholesky de ``R0`` (triangular inferior).
    """

    def __init__(self, variaveis: list[Variavel], correlacao=None):
        self.variaveis = list(variaveis)
        d = len(self.variaveis)
        self.d = d
        R = np.eye(d) if correlacao is None else np.array(correlacao, float)
        if R.shape != (d, d):
            raise ValueError(f"A matriz de correlação deve ser {d}x{d}.")
        if not np.allclose(R, R.T) or not np.allclose(np.diag(R), 1):
            raise ValueError("A matriz de correlação deve ser simétrica com diagonal 1.")
        if np.any(np.abs(R) > 1):
            raise ValueError("Coeficientes de correlação devem estar em [-1, 1].")
        self.R = R
        R0 = np.eye(d)
        for i in range(d):
            for j in range(i + 1, d):
                if R[i, j] != 0:
                    R0[i, j] = R0[j, i] = correlacao_nataf(
                        self.variaveis[i], self.variaveis[j], R[i, j])
        self.R0 = R0
        try:
            self.L = np.linalg.cholesky(R0)
        except np.linalg.LinAlgError as e:
            raise ValueError("A matriz de correlação equivalente não é positiva "
                             "definida; revise as correlações.") from e
        self.L_inv = np.linalg.inv(self.L)
        self.independente = np.allclose(R, np.eye(d))

    def u_para_x(self, u) -> np.ndarray:
        """Leva pontos ``u`` (n, d) do espaço normal padrão ao espaço físico."""
        u = np.atleast_2d(np.asarray(u, float))
        z = u if self.independente else u @ self.L.T
        x = np.empty_like(z)
        for i, v in enumerate(self.variaveis):
            x[:, i] = v.x_de_z(z[:, i])
        return x

    def x_para_u(self, x) -> np.ndarray:
        """Leva pontos ``x`` (n, d) do espaço físico ao espaço normal padrão."""
        x = np.atleast_2d(np.asarray(x, float))
        z = np.empty_like(x)
        for i, v in enumerate(self.variaveis):
            z[:, i] = v.z_de_x(x[:, i])
        return z if self.independente else z @ self.L_inv.T

    @property
    def medias(self) -> np.ndarray:
        """Vetor de médias."""
        return np.array([v.media for v in self.variaveis])

    @property
    def desvios(self) -> np.ndarray:
        """Vetor de desvios padrão."""
        return np.array([v.desvio for v in self.variaveis])

    @property
    def covariancia(self) -> np.ndarray:
        """Matriz de covariância física :math:`\\mathbf{C} = \\mathbf{D}\\mathbf{R}\\mathbf{D}`."""
        D = np.diag(self.desvios)
        return D @ self.R @ D
