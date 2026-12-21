r"""Resistência de estacas cravadas pelo controle de cravação (nega), Fase 3.

Com peso do martelo :math:`W_r`, peso da estaca :math:`W_p`, altura de queda :math:`h` e
nega por golpe :math:`s`:

.. math::
   R_{Brix} = \frac{W_r^2\, W_p\, h}{s\,(W_r + W_p)^2} \qquad
   R_{Holandeses} = \frac{W_r^2\, h}{s\,(W_r + W_p)}

Os resultados são cargas dinâmicas de ruptura e superestimam muito a resistência
estática; por isso os fatores de segurança recomendados são altos: 5 para Brix e 10 para
Holandeses com martelo de queda livre (notas de aula da UFPR, GEGEO, com base em Velloso e
Lopes, 2010).

:func:`resistencia_nega` oferece uma resistência *estática equivalente*, critério deste
projeto: a carga admissível recomendada pela fórmula vezes 2,0, o fator de segurança global
usual de estacas. Assim o fator de segurança fica comparável com o dos métodos
semiempíricos.
"""
from __future__ import annotations

FS_RECOMENDADO = {"Brix": 5.0, "Holandeses": 10.0}


def resistencia_nega(formula: str, peso_martelo: float, peso_estaca: float, altura_queda: float,
                     nega_10_golpes: float, equivalente_estatica: bool = True) -> float:
    """Resistência (kN) pela nega.

    Pesos em kN, altura de queda em m e nega em mm para 10 golpes, como no diário de cravação.
    Com ``equivalente_estatica=False`` devolve a carga dinâmica de ruptura da fórmula.
    """
    if formula not in FS_RECOMENDADO:
        raise ValueError(f"Fórmula desconhecida: {formula!r}. Use {list(FS_RECOMENDADO)}.")
    if min(peso_martelo, peso_estaca, altura_queda, nega_10_golpes) <= 0:
        raise ValueError("Pesos, altura de queda e nega devem ser positivos.")
    s = nega_10_golpes / 10 / 1000  # m por golpe
    soma = peso_martelo + peso_estaca
    R = peso_martelo ** 2 * altura_queda / (s * soma)
    if formula == "Brix":
        R *= peso_estaca / soma
    return R * 2.0 / FS_RECOMENDADO[formula] if equivalente_estatica else R
