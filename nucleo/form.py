"""Método avançado de confiabilidade de primeira ordem (AFORM ou FORM, capítulo 5).

Procura o ponto de projeto :math:`\\mathbf{u}^*` — o ponto da superfície de falha
:math:`G(\\mathbf{u}) = 0` mais próximo da origem no espaço normal padrão — pelo
algoritmo de Hasofer-Lind-Rackwitz-Fiessler (HL-RF):

.. math::
   \\mathbf{u}_{k+1} = \\frac{\\nabla G(\\mathbf{u}_k)^T\\mathbf{u}_k - G(\\mathbf{u}_k)}
   {\\lVert \\nabla G(\\mathbf{u}_k) \\rVert^2}\\, \\nabla G(\\mathbf{u}_k)

.. math::
   \\boldsymbol{\\alpha} = -\\frac{\\nabla G(\\mathbf{u}^*)}{\\lVert \\nabla G(\\mathbf{u}^*)\\rVert},
   \\qquad \\beta = \\boldsymbol{\\alpha}^T\\mathbf{u}^*, \\qquad p_f \\approx \\Phi(-\\beta)

Por padrão usa a versão melhorada (iHL-RF), com busca linear de Armijo sobre a
função mérito :math:`m(\\mathbf{u}) = \\tfrac12\\lVert\\mathbf{u}\\rVert^2 + c\\,|G(\\mathbf{u})|`,
que converge em casos nos quais o HL-RF puro oscila.

Fatores de sensibilidade: :math:`\\alpha_i < 0` para resistências (aumentar a
variável afasta da falha) e :math:`\\alpha_i > 0` para solicitações;
:math:`\\alpha_i^2` é a parcela da incerteza devida a cada variável. Com
variáveis correlacionadas, o vetor de importância :math:`\\boldsymbol{\\gamma}`
(Der Kiureghian, 2005) vale :math:`\\boldsymbol{\\gamma}^T \\propto \\boldsymbol{\\alpha}^T\\mathbf{L}^{-1}`.

Referências: Hasofer, A. M.; Lind, N. C. *J. Eng. Mech. Div. ASCE*, 100(1),
111-121, 1974. Rackwitz, R.; Fiessler, B. *Computers & Structures*, 9(5),
489-494, 1978. Zhang, Y.; Der Kiureghian, A. *Two improved algorithms for
reliability analysis*, IFIP WG 7.5, 1995. Der Kiureghian, A. First- and
second-order reliability methods, in *Engineering Design Reliability
Handbook*, CRC, 2005, cap. 14.
"""
from __future__ import annotations

import time

import numpy as np
from scipy import stats

from .problema import Problema, ResultadoMetodo


def _d(nomes, valores):
    return {k: float(v) for k, v in zip(nomes, valores)}


def _G_e_gradiente(problema: Problema, u, h):
    d = u.size
    P = np.repeat(u[None, :], 2 * d + 1, axis=0)
    for i in range(d):
        P[1 + 2 * i, i] += h
        P[2 + 2 * i, i] -= h
    Gv = problema.G_u(P)
    grad = (Gv[1::2] - Gv[2::2]) / (2 * h)
    return float(Gv[0]), grad


def form(problema: Problema, u0=None, tol: float = 1e-6, tol_u: float = 1e-5,
         max_iter: int = 100, metodo: str = "ihlrf", h: float = 1e-5) -> ResultadoMetodo:
    """Índice de confiabilidade pelo FORM (algoritmo HL-RF ou iHL-RF).

    Parâmetros
    ----------
    problema : Problema
    u0 : array, opcional
        Ponto inicial no espaço normal padrão (padrão: origem, isto é, as medianas).
    tol : float
        Tolerância em :math:`|G(\\mathbf{u})| / |G(\\mathbf{0})|`.
    tol_u : float
        Tolerância na colinearidade entre :math:`\\mathbf{u}` e :math:`\\boldsymbol{\\alpha}`.
    max_iter : int
    metodo : {'ihlrf', 'hlrf'}
    h : float
        Passo das diferenças finitas centrais no espaço normal padrão.

    Retorna
    -------
    ResultadoMetodo
        ``detalhes``: ``u_estrela``, ``x_estrela`` (dict por variável),
        ``alfa``, ``importancia`` (:math:`\\alpha_i^2`), ``gama``,
        ``iteracoes``, ``historico_beta``, ``historico_u``, ``historico_G`` e
        ``historico_grad`` (um item por ponto visitado), ``convergiu``.
    """
    t0 = time.perf_counter()
    ev0 = problema.g.n_avaliacoes
    d = problema.d
    u = np.zeros(d) if u0 is None else np.asarray(u0, float).copy()
    Gu, grad = _G_e_gradiente(problema, u, h)
    G0 = float(problema.G_u(np.zeros((1, d)))[0]) if np.any(u) else Gu
    escala = abs(G0) if G0 != 0 else 1.0
    hist, trilha = [], []
    convergiu = False
    k = 0
    for k in range(1, max_iter + 1):
        ng = np.linalg.norm(grad)
        if ng == 0 or not np.isfinite(ng):
            raise RuntimeError("Gradiente nulo ou inválido no FORM; verifique g.")
        alfa = -grad / ng
        beta_k = float(alfa @ u)
        hist.append(beta_k)
        trilha.append((u.copy(), Gu, grad.copy()))
        colin = np.linalg.norm(u - beta_k * alfa) / max(1.0, np.linalg.norm(u))
        if k > 1 and abs(Gu) / escala <= tol and colin <= tol_u:
            convergiu = True
            break
        u_hl = ((grad @ u - Gu) / ng ** 2) * grad
        dirc = u_hl - u
        if metodo == "hlrf":
            u = u_hl
        elif metodo == "ihlrf":
            c = 2.0 * max(np.linalg.norm(u), np.linalg.norm(u_hl)) / ng + 1e-12
            m0 = 0.5 * u @ u + c * abs(Gu)
            lam = 1.0
            for _ in range(12):
                un = u + lam * dirc
                Gn = float(problema.G_u(un[None, :])[0])
                if np.isfinite(Gn) and 0.5 * un @ un + c * abs(Gn) <= m0:
                    break
                lam *= 0.5
            u = un
        else:
            raise ValueError("metodo deve ser 'ihlrf' ou 'hlrf'.")
        Gu, grad = _G_e_gradiente(problema, u, h)
    ng = np.linalg.norm(grad)
    alfa = -grad / ng
    beta = float(alfa @ u)
    gama = alfa @ problema.nataf.L_inv
    gama = gama / np.linalg.norm(gama)
    x_est = problema.nataf.u_para_x(u[None, :])[0]
    det = {
        "u_estrela": u, "x_estrela": _d(problema.nomes, x_est),
        "alfa": _d(problema.nomes, alfa),
        "importancia": _d(problema.nomes, alfa ** 2),
        "gama": _d(problema.nomes, gama),
        "alfa_vetor": alfa, "iteracoes": k, "historico_beta": hist,
        "historico_u": np.array([t[0] for t in trilha]),
        "historico_G": np.array([t[1] for t in trilha]),
        "historico_grad": np.array([t[2] for t in trilha]),
        "convergiu": convergiu, "algoritmo": metodo,
        "g_no_ponto": float(Gu + problema.limite),
    }
    if not convergiu:
        det["aviso"] = f"FORM não convergiu em {max_iter} iterações."
    return ResultadoMetodo("FORM", beta, float(stats.norm.cdf(-beta)),
                           time.perf_counter() - t0, problema.g.n_avaliacoes - ev0, det)
