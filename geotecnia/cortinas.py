r"""Cortina de estacas em balanço: ficha e flexão (parte da Fase 6, usada nos artigos das obras simuladas).

Mesmo método do app cortina-e-muro (victortlacerda/cortina-e-muro): empuxos de Rankine por camada, ponto C na base do
trecho teórico e equilíbrio de momentos em C. A ficha de projeto é 1,2 vez a teórica, e o acréscimo cobre a reação
que o método concentra em C. Todas as funções aceitam vetores, para simulação.

Duas camadas: a de cima (coesão c1, atrito φ1) vai até ``t1`` ≤ H; a de baixo é granular (atrito φ2, sem coesão) e segue
além da ficha. O nível d'água fica na cota da escavação na frente e ``hw`` acima dela atrás (hidrostático, sem percolação).

Fatores de segurança (FS), por metro de cortina:

* **ficha**: momento passivo / momento ativo em C, com C na profundidade D/1,2;
* **flexão**: momento resistente da estaca / (momento máximo × espaçamento entre eixos).
"""
from __future__ import annotations

import numpy as np

GAMA_W = 9.81
MODOS = ("Ficha", "Flexão da estaca")


def ka(phi):
    """Coeficiente de empuxo ativo de Rankine; ``phi`` em graus."""
    return np.tan(np.pi / 4 - np.radians(phi) / 2) ** 2


def _parcela(p0, p1, h):
    """Resultante e momento, em relação ao pé do trecho, de max(0, p) com p linear de p0 (topo) a p1 (pé)."""
    p0, p1, h = np.broadcast_arrays(*(np.asarray(a, float) for a in (p0, p1, h)))
    with np.errstate(divide="ignore", invalid="ignore"):
        t = np.where((p0 < 0) & (p1 > 0), p0 / (p0 - p1), 0.0)       # começa a empurrar em t
        s = np.where((p0 > 0) & (p1 < 0), p0 / (p0 - p1), 1.0)       # deixa de empurrar em s
    a, b = np.maximum(p0, 0), np.maximum(p1, 0)
    L = np.where((p0 <= 0) & (p1 <= 0), 0.0, (s - t) * h)
    E = (a + b) / 2 * L
    return E, L ** 2 * (2 * a + b) / 6 + E * (1 - s) * h


def esforcos_escavacao(H, t1, q, c1, phi1, gama1, gama1_sat, phi2, gama2, gama2_sat, hw=0.0):
    """Cortante e momento na cota da escavação (kN/m e kN·m/m) e empuxo efetivo ativo logo abaixo dela (kPa)."""
    hw = np.clip(hw, 0, H)
    if np.any(np.asarray(t1) > H):
        raise ValueError("A primeira camada deve terminar acima do fundo da escavação.")
    K1, K2, zw = ka(phi1), ka(phi2), H - hw
    # quatro trechos: camada 1 seca e submersa, camada 2 seca e submersa
    z = [0.0, np.minimum(t1, zw), t1, np.maximum(t1, zw), H]
    g = [gama1, gama1_sat - GAMA_W, gama2, gama2_sat - GAMA_W]
    sv, V, M, trechos = np.asarray(q, float), 0.0, 0.0, []
    for i in range(4):
        h = z[i + 1] - z[i]
        sb = sv + g[i] * h
        K, c = (K1, c1) if i < 2 else (K2, 0.0)
        p0, p1 = K * sv - 2 * c * np.sqrt(K), K * sb - 2 * c * np.sqrt(K)
        E, m = _parcela(p0, p1, h)
        V, M = V + E, M + m + E * (H - z[i + 1])
        trechos.append((z[i], z[i + 1], p0, p1, E, m))
        sv = sb
    Ew = GAMA_W * hw ** 2 / 2
    return {"V": V + Ew, "M": M + Ew * hw / 3, "pa": K2 * sv, "sv": sv, "Ea": V, "Ew": Ew, "K1": K1, "K2": K2, "trechos": trechos}


def fs_cortina(H, D, t1, q, c1, phi1, gama1, gama1_sat, phi2, gama2, gama2_sat, hw=0.0, MR=np.inf, s=1.0, Mp=1.0) -> dict:
    """Fatores de segurança (FS) da ficha e da flexão.

    ``D`` ficha de projeto (m); ``MR`` momento resistente de uma estaca (kN·m); ``s`` espaçamento entre eixos (m);
    ``Mp`` multiplicador do empuxo passivo, usado como viés do modelo.
    """
    e = esforcos_escavacao(H, t1, q, c1, phi1, gama1, gama1_sat, phi2, gama2, gama2_sat, hw)
    hw = np.clip(hw, 0, H)
    sub, p0 = gama2_sat - GAMA_W, e["pa"] + GAMA_W * hw       # a diferença de água é constante abaixo da escavação
    Kp = Mp / e["K2"]
    z = D / 1.2
    ativo = e["M"] + e["V"] * z + p0 * z ** 2 / 2 + e["K2"] * sub * z ** 3 / 6
    passivo = Kp * sub * z ** 3 / 6
    a = (Kp - e["K2"]) * sub
    zm = (p0 + np.sqrt(p0 ** 2 + 2 * a * e["V"])) / a         # cortante nulo
    Mmax = e["M"] + e["V"] * zm + p0 * zm ** 2 / 2 - a * zm ** 3 / 6
    return {**e, "Kp": Kp, "z": z, "ativo": ativo, "passivo": passivo, "zm": zm, "Mmax": Mmax, "p0": p0, "sub": sub,
            MODOS[0]: passivo / ativo, MODOS[1]: MR / (Mmax * s)}


def ficha_teorica(FSp=1.0, **k) -> float:
    """Profundidade Z do ponto C com o empuxo passivo dividido por ``FSp``. A ficha de projeto é 1,2 Z."""
    from scipy.optimize import brentq
    k = {n: v for n, v in k.items() if n not in ("D", "MR", "s", "Mp")}
    return float(brentq(lambda z: fs_cortina(D=1.2 * z, Mp=1 / FSp, **k)[MODOS[0]] - 1, .05, 60))


def momento_resistente(d, n, bitola, cobrimento, fc, fy, Es=210e3, eps_cu=.0035, fator_fc=.85, faixas=400) -> float:
    """Momento resistente (kN·m) de seção circular de concreto armado em flexão simples, com barras iguais no contorno.

    ``d`` diâmetro da estaca e ``cobrimento`` até o eixo das barras, em m; ``bitola`` em mm; ``fc`` e ``fy`` em MPa.
    Diagrama retangular do concreto (0,8 x) e aço elastoplástico.
    """
    from scipy.optimize import brentq
    As = np.pi * (bitola / 1000) ** 2 / 4
    ang = 2 * np.pi * (np.arange(n) + .5) / n
    yb = d / 2 - (d / 2 - cobrimento) * np.cos(ang)            # profundidade de cada barra
    y = (np.arange(faixas) + .5) * d / faixas
    larg = 2 * np.sqrt(np.maximum((d / 2) ** 2 - (y - d / 2) ** 2, 0))

    def forcas(x):
        comp = np.clip((0.8 * x - (y - d / faixas / 2)) / (d / faixas), 0, 1)
        Fc = fator_fc * fc * 1000 * larg * comp * d / faixas
        ss = np.clip(Es * eps_cu * (x - yb) / x, -fy, fy) * 1000 * As
        return Fc, ss
    x = brentq(lambda x: sum(f.sum() for f in forcas(x)), .01 * d, d)
    Fc, ss = forcas(x)
    return float(-(Fc @ y) - (ss @ yb))
