r"""Muro de arrimo de gravidade ou de flexão: tombamento, deslizamento e capacidade de carga da base (Fases 4 e 6).

Seção por metro de muro. Tardoz vertical, terrapleno horizontal, empuxo ativo de Rankine no plano vertical que
passa pela extremidade interna da base. O muro de gravidade é o caso com ponta nula e fuste com a largura da base.

Hipóteses, a favor da segurança salvo indicação:

* a coesão do aterro e o solo sobre a ponta da base são desprezados;
* a sobrecarga empurra o muro em todas as verificações, mas o seu peso sobre o talão só entra na capacidade de carga;
* com água atrás do muro, a subpressão é triangular, máxima no talão e nula na ponta;
* na capacidade de carga, usa-se a largura efetiva de Meyerhof e os fatores de inclinação de Vesić, sem fatores de profundidade.
"""
from __future__ import annotations

import numpy as np

from .sapatas import GAMA_W, PHI_MIN

PASSIVO = {"desprezar": 0.0, "considerar metade": 0.5, "considerar inteiro": 1.0}
MODOS = ("Tombamento", "Deslizamento", "Capacidade de carga da base")


def fs_muro(H, B, bp, bt, bb, hb, D, gama_c, gama1, gama1_sat, phi1, q, hw, c2, phi2, gama2, kd, kc,
            passivo="desprezar") -> dict:
    """Fatores de segurança (FS) dos três modos e valores intermediários (kN/m e kN·m/m).

    H altura total; B base; bp ponta; bt e bb espessura do fuste no topo e na base; hb espessura da base;
    D embutimento; hw altura de água atrás do muro; kd e kc frações de φ' e c' mobilizadas no contato.
    """
    hw = np.clip(hw, 0, H)
    talao = B - bp - bb
    Hs = H - hb
    if np.any(np.asarray(talao) < -1e-9) or np.any(np.asarray(Hs) <= 0) or np.any(np.asarray(bb) < bt):
        raise ValueError("Geometria do muro inválida: a ponta mais o fuste não cabem na base, a base é mais "
                         "espessa que a altura ou o fuste é mais largo no topo que na base.")
    # pesos e braços até a ponta
    hsat = np.clip(hw - hb, 0, Hs)
    P = {"base": (gama_c * B * hb, B / 2),
         "fuste, parte retangular": (gama_c * bt * Hs, bp + bb - bt / 2),
         "fuste, parte triangular": (gama_c * (bb - bt) * Hs / 2, bp + 2 / 3 * (bb - bt)),
         "solo sobre o talão": (talao * (gama1 * (Hs - hsat) + gama1_sat * hsat), B - talao / 2)}
    W = sum(p for p, _ in P.values())
    Me = sum(p * x for p, x in P.values())
    # empuxos
    Ka = np.tan(np.pi / 4 - np.radians(phi1) / 2) ** 2
    hs, sub = H - hw, gama1_sat - GAMA_W
    E = {"solo acima da água": (0.5 * Ka * gama1 * hs ** 2, hw + hs / 3),
         "solo abaixo da água, parcela constante": (Ka * gama1 * hs * hw, hw / 2),
         "solo abaixo da água, parcela crescente": (0.5 * Ka * sub * hw ** 2, hw / 3),
         "sobrecarga": (Ka * q * H, H / 2),
         "água": (0.5 * GAMA_W * hw ** 2, hw / 3)}
    Eh = sum(e for e, _ in E.values())
    U, xU = 0.5 * GAMA_W * hw * B, 2 * B / 3
    Mt = sum(e * y for e, y in E.values()) + U * xU
    # deslizamento
    N = W - U
    phi2 = np.maximum(phi2, PHI_MIN)
    Kp = np.tan(np.pi / 4 + np.radians(phi2) / 2) ** 2
    Ep = PASSIVO[passivo] * (0.5 * Kp * gama2 * D ** 2 + 2 * c2 * np.sqrt(Kp) * D)
    tdelta = np.tan(np.radians(kd * phi2))
    T = np.maximum(N, 0) * tdelta + kc * c2 * B + Ep
    # capacidade de carga, com o peso da sobrecarga sobre o talão
    Wq = q * talao
    V = N + Wq
    x = (Me + Wq * (B - talao / 2) - Mt) / V
    e = B / 2 - x
    Bef = np.maximum(B - 2 * np.abs(e), 0)
    tan = np.tan(np.radians(phi2))
    Nq = np.exp(np.pi * tan) * Kp
    Nc, Ng = (Nq - 1) / tan, 2 * (Nq + 1) * tan
    base = np.clip(1 - Eh / (V + Bef * c2 / tan), 0, 1)
    iq, ig = base ** 2, base ** 3
    ic = iq - (1 - iq) / (Nc * tan)
    q0 = gama2 * D
    qu = np.maximum(c2 * Nc * ic + q0 * Nq * iq + 0.5 * gama2 * Bef * Ng * ig, 0)
    return {"P": P, "E": E, "W": W, "Me": Me, "Mt": Mt, "Ka": Ka, "Kp": Kp, "Eh": Eh, "U": U, "xU": xU, "N": N, "Ep": Ep,
            "T": T, "tdelta": tdelta, "Wq": Wq, "V": V, "x": x, "e": e, "Bef": Bef, "Nq": Nq, "Nc": Nc, "Ng": Ng,
            "iq": iq, "ig": ig, "ic": ic, "q0": q0, "qu": qu, "talao": talao, "Hs": Hs,
            MODOS[0]: Me / Mt, MODOS[1]: T / Eh, MODOS[2]: qu * Bef / V}
