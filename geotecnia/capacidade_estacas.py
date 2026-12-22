r"""Capacidade de carga de estacas por métodos semiempíricos com o N_SPT (Fase 3).

Três métodos, todos com :math:`R = R_P + R_L` (ponta + atrito lateral), em kN:

* **Aoki-Velloso (1975)**

.. math::
   R = \frac{K N_P}{F_1} A_P + U \sum \frac{\alpha K N_L}{F_2} \Delta L

* **Décourt-Quaresma (1978; coeficientes α e β de Décourt, 1996)**

.. math::
   R = \alpha\, C \bar N_P A_P + \beta\, 10\left(\frac{\bar N_L}{3} + 1\right) U L

* **Teixeira (1996)**

.. math::
   R = \alpha \bar N_P A_P + \beta \bar N_L U L

Convenções deste módulo (as publicações deixam margem para escolha):

* cada leitura do N_SPT representa o trecho até a metade da distância às leituras
  vizinhas (com leituras a cada metro, ±0,5 m);
* :math:`N_P` do Aoki-Velloso é a leitura mais próxima da cota de apoio;
* :math:`\bar N_P` do Décourt-Quaresma é a média da leitura da ponta, da anterior e da
  posterior; no fuste, as leituras usadas na ponta ficam fora de :math:`\bar N_L`;
* :math:`\bar N_P` do Teixeira vai de 4 diâmetros acima a 1 diâmetro abaixo da ponta;
* limites do N_SPT: Aoki-Velloso N ≤ 40 (escolha conservadora deste módulo);
  Décourt-Quaresma 3 ≤ N ≤ 50; Teixeira N ≤ 40 (a tabela vale para 4 < N < 40);
* a estaca só é calculada se a sondagem passar pelo menos 1 m da ponta. Nada é extrapolado.

Fontes das tabelas: notas de aula da UFPR (GEGEO), *Capacidade de carga axial de
fundações profundas* (Aoki-Velloso e Décourt-Quaresma); Ferreira, Delalibera e Silva,
REEC 8(3), 2014 (F1, F2 e Teixeira); *Geotecnia* n.º 135, 2015, p. 89-113, quadros 5 e 6
(Teixeira, tabela completa).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

METODOS = ("Aoki-Velloso", "Décourt-Quaresma", "Teixeira")

# Aoki-Velloso: K (kPa) e razão de atrito α (fração)
AV_SOLO = {
    "areia": (1000, 0.014), "areia siltosa": (800, 0.020), "areia silto-argilosa": (700, 0.024),
    "areia argilosa": (600, 0.030), "areia argilo-siltosa": (500, 0.028),
    "silte": (400, 0.030), "silte arenoso": (550, 0.022), "silte areno-argiloso": (450, 0.028),
    "silte argiloso": (230, 0.034), "silte argilo-arenoso": (250, 0.030),
    "argila": (200, 0.060), "argila arenosa": (350, 0.024), "argila areno-siltosa": (300, 0.028),
    "argila siltosa": (220, 0.040), "argila silto-arenosa": (330, 0.030),
}
SOLOS = tuple(AV_SOLO)

TIPOS_ESTACA = ("pré-moldada", "metálica", "franki", "escavada", "escavada com lama",
                "hélice contínua", "raiz")
CRAVADAS = {"pré-moldada", "metálica", "franki"}

_F1 = {"metálica": 1.75, "franki": 2.5, "escavada": 3.0, "escavada com lama": 3.0,
       "hélice contínua": 2.0, "raiz": 2.0}  # F2 = 2 F1 em todos

# Décourt-Quaresma: α e β por (argila, silte, areia)
_DQ_ALFA = {"escavada": (.85, .60, .50), "escavada com lama": (.85, .60, .50),
            "hélice contínua": (.30, .30, .30), "raiz": (.85, .60, .50)}
_DQ_BETA = {"escavada": (.80, .65, .50), "escavada com lama": (.90, .75, .60),
            "hélice contínua": (1., 1., 1.), "raiz": (1.5, 1.5, 1.5)}

# Teixeira: α (kPa) por (cravada, franki, escavada, raiz)
_TX_ALFA = {"areia": (400, 340, 270, 260), "areia siltosa": (360, 300, 240, 220),
            "areia argilosa": (300, 240, 200, 190), "silte arenoso": (260, 210, 160, 160),
            "silte argiloso": (160, 120, 110, 110), "argila arenosa": (210, 160, 130, 140),
            "argila siltosa": (110, 100, 100, 100)}
_TX_COL = {"pré-moldada": 0, "metálica": 0, "franki": 1, "escavada": 2,
           "escavada com lama": 2, "hélice contínua": 2, "raiz": 3}
_TX_BETA = (4.0, 5.0, 4.0, 6.0)
# Solos sem linha própria: vale a fração secundária dominante; solo "puro" vai para a linha menor
_TX_EQUIV = {"areia silto-argilosa": "areia siltosa", "areia argilo-siltosa": "areia argilosa",
             "silte": "silte argiloso", "silte areno-argiloso": "silte arenoso",
             "silte argilo-arenoso": "silte argiloso", "argila": "argila siltosa",
             "argila areno-siltosa": "argila arenosa", "argila silto-arenosa": "argila siltosa"}


class SondagemCurta(ValueError):
    """A sondagem não passa 1 m da ponta da estaca (ou não cobre o fuste)."""


@dataclass(frozen=True)
class Estaca:
    """Geometria e tipo da estaca.

    Parâmetros
    ----------
    tipo : str
        Um de :data:`TIPOS_ESTACA`.
    dimensao : float
        Diâmetro ou lado, em m.
    secao : {'circular', 'quadrada'}
    area_ponta, perimetro : float, opcional
        Valores próprios (m² e m), por exemplo de perfil metálico ou base alargada.
    """
    tipo: str
    dimensao: float
    secao: str = "circular"
    area_ponta: float | None = None
    perimetro: float | None = None

    def __post_init__(self):
        if self.tipo not in TIPOS_ESTACA:
            raise ValueError(f"Tipo de estaca desconhecido: {self.tipo!r}. Use um de {TIPOS_ESTACA}.")
        if self.secao not in ("circular", "quadrada"):
            raise ValueError("A seção deve ser 'circular' ou 'quadrada'.")
        if not self.dimensao > 0:
            raise ValueError("A dimensão da estaca deve ser positiva.")

    @property
    def Ap(self) -> float:
        """Área da ponta (m²)."""
        if self.area_ponta:
            return self.area_ponta
        return self.dimensao ** 2 * (math.pi / 4 if self.secao == "circular" else 1.0)

    @property
    def U(self) -> float:
        """Perímetro do fuste (m)."""
        if self.perimetro:
            return self.perimetro
        return self.dimensao * (math.pi if self.secao == "circular" else 4.0)


@dataclass
class Sondagem:
    """Furo de sondagem à percussão (SPT): profundidades (m), N_SPT e solo de cada leitura."""
    nome: str
    x: float
    y: float
    cota: float
    prof: np.ndarray
    nspt: np.ndarray
    solo: list

    def __post_init__(self):
        ordem = np.argsort(np.asarray(self.prof, float))
        self.prof = np.asarray(self.prof, float)[ordem]
        self.nspt = np.asarray(self.nspt, float)[ordem]
        self.solo = [str(self.solo[i]).strip().lower() for i in ordem]
        ruins = sorted({s for s in self.solo if s not in AV_SOLO})
        if ruins:
            raise ValueError(f"Furo {self.nome}: solo sem coeficientes: {', '.join(ruins)}. "
                             f"Use um de: {', '.join(SOLOS)}.")
        if len(self.prof) < 2 or np.any(np.diff(self.prof) <= 0):
            raise ValueError(f"Furo {self.nome}: profundidades repetidas ou menos de 2 leituras.")
        if not np.all(np.isfinite(self.nspt)) or np.any(self.nspt < 0):
            raise ValueError(f"Furo {self.nome}: N_SPT ausente ou negativo.")


@dataclass
class Resistencia:
    """Resistência de ruptura prevista, em kN."""
    ponta: float
    lateral: float
    ponta_calculada: float
    avisos: list = field(default_factory=list)
    detalhe: dict = field(default_factory=dict)  # valores intermediários, para a memória de cálculo

    @property
    def total(self) -> float:
        """:math:`R = R_P + R_L` (kN)."""
        return self.ponta + self.lateral


def _classe(solo):
    return 0 if solo.startswith("argila") else 1 if solo.startswith("silte") else 2


def _C(solo):
    if solo.startswith("argila"):
        return 120.0
    if solo.startswith("areia"):
        return 400.0
    # silte puro fica com o menor valor (200 kPa)
    return 250.0 if solo.startswith("silte aren") else 200.0


def _solo_tx(solo):
    return _TX_EQUIV.get(solo, solo)


def capacidade(sond: Sondagem, estaca: Estaca, metodo: str, prof_topo: float, prof_ponta: float,
               deslocamento_ponta: int = 0, limitar_ponta: bool | None = None) -> Resistencia:
    """Resistência de ruptura da estaca em um furo.

    Parâmetros
    ----------
    prof_topo, prof_ponta : float
        Profundidades do topo e da ponta da estaca em relação à boca do furo (m).
    deslocamento_ponta : {-1, 0, 1}
        Usa na ponta o N_SPT de 1 m acima (−1) ou 1 m abaixo (+1) da cota de apoio, com o
        fuste inalterado: a amostra de três valores de Barros et al. (2010).
    limitar_ponta : bool, opcional
        Limita :math:`R_P \\le R_L`. Padrão: só nas estacas não cravadas.
    """
    if metodo not in METODOS:
        raise ValueError(f"Método desconhecido: {metodo!r}. Use um de {METODOS}.")
    z = sond.prof
    if not prof_ponta > max(prof_topo, 0):
        raise ValueError("A ponta da estaca deve ficar abaixo do topo e do terreno.")
    if z[-1] + 1e-6 < prof_ponta + 1.0:
        raise SondagemCurta(f"Furo {sond.nome}: vai até {z[-1]:.1f} m e a ponta está a "
                            f"{prof_ponta:.1f} m; é preciso passar pelo menos 1 m da ponta.")
    topo = max(prof_topo, 0.0)
    lim = np.concatenate([[0.0], (z[1:] + z[:-1]) / 2, [z[-1]]])
    dz = np.clip(np.minimum(lim[1:], prof_ponta) - np.maximum(lim[:-1], topo), 0, None)
    avisos = []
    zp = prof_ponta + deslocamento_ponta
    ip = int(np.argmin(np.abs(z - zp)))
    solo_p = sond.solo[ip]
    Ap, U, tipo = estaca.Ap, estaca.U, estaca.tipo

    if metodo == "Aoki-Velloso":
        N = np.minimum(sond.nspt, 40)
        F1 = 1 + estaca.dimensao / 0.80 if tipo == "pré-moldada" else _F1[tipo]
        F2 = 2 * F1
        Rp = AV_SOLO[solo_p][0] * N[ip] / F1 * Ap
        rl = np.array([AV_SOLO[s][0] * AV_SOLO[s][1] for s in sond.solo]) * N / F2
        Rl = U * float(np.sum(rl * dz))
        det = {"F1": F1, "F2": F2, "K": AV_SOLO[solo_p][0], "Np": float(N[ip])}
        colunas = {"K": [AV_SOLO[s][0] for s in sond.solo], "alfa": [AV_SOLO[s][1] for s in sond.solo], "rl": rl}
    elif metodo == "Décourt-Quaresma":
        i0 = int(np.argmin(np.abs(z - prof_ponta)))  # o fuste não muda com o deslocamento
        Np = float(np.mean(np.minimum(sond.nspt[max(ip - 1, 0): ip + 2], 50)))
        a = 1.0 if tipo in CRAVADAS else _DQ_ALFA[tipo][_classe(solo_p)]
        Rp = a * _C(solo_p) * Np * Ap
        N = np.clip(sond.nspt, 3, 50)
        fuste = (dz > 0) & (np.arange(len(z)) < max(i0 - 1, 0))
        if not fuste.any():
            fuste = dz > 0
        NL = float(np.average(N[fuste], weights=dz[fuste]))
        b = np.array([1.0 if tipo in CRAVADAS else _DQ_BETA[tipo][_classe(s)] for s in sond.solo])
        Rl = 10 * (NL / 3 + 1) * U * float(np.sum(b * dz))
        det = {"C": _C(solo_p), "alfa": a, "Np": Np, "NL": NL,
               "leituras_ponta": np.minimum(sond.nspt[max(ip - 1, 0): ip + 2], 50).tolist()}
        colunas = {"beta": b, "na_media": fuste, "rl": b * 10 * (NL / 3 + 1)}
    else:
        col = _TX_COL[tipo]
        N = np.minimum(sond.nspt, 40)
        D = estaca.dimensao
        faixa = (z >= zp - 4 * D - 1e-9) & (z <= zp + D + 1e-9)
        Np = float(np.mean(N[faixa])) if faixa.any() else float(N[ip])
        Rp = _TX_ALFA[_solo_tx(solo_p)][col] * Np * Ap
        NL = float(np.average(N, weights=dz))
        Rl = _TX_BETA[col] * NL * U * float(dz.sum())
        det = {"alfa": _TX_ALFA[_solo_tx(solo_p)][col], "beta": _TX_BETA[col], "Np": Np, "NL": NL,
               "leituras_ponta": N[faixa].tolist() if faixa.any() else [float(N[ip])]}
        colunas = {"rl": np.full(len(z), _TX_BETA[col] * NL)}
        if tipo in ("hélice contínua", "escavada com lama"):
            avisos.append(f"Teixeira (1996) não traz coeficientes para estaca {tipo}; "
                          "foram usados os de estaca escavada a céu aberto.")
        if Np < 4:
            avisos.append("Teixeira (1996) vale para N_SPT entre 4 e 40; a média na ponta ficou abaixo de 4.")
    if limitar_ponta is None:
        limitar_ponta = tipo not in CRAVADAS
    det.update(Ap=Ap, U=U, solo_ponta=solo_p, prof_ponta=prof_ponta, prof_topo=topo, L_solo=float(dz.sum()),
               limitar_ponta=limitar_ponta, trechos=[
                   {"prof": float(z[i]), "solo": sond.solo[i], "nspt": float(sond.nspt[i]), "N": float(N[i]),
                    "dz": float(dz[i]), "Rl": float(U * colunas["rl"][i] * dz[i]),
                    **{k: v[i] for k, v in colunas.items()}} for i in np.flatnonzero(dz > 0)])
    return Resistencia(min(Rp, Rl) if limitar_ponta else Rp, Rl, Rp, avisos, det)


def capacidade_parametrica(estaca: Estaca, metodo: str, camadas, Np, solo_ponta: str, limitar_ponta: bool | None = None) -> dict:
    """Resistência a partir de valores médios do N_SPT, para simulação (aceita vetores).

    Parâmetros
    ----------
    camadas : lista de (N médio, espessura em m, solo)
        Trechos do fuste.
    Np : float ou array
        N_SPT representativo da ponta, já com a média que o método pede.

    Usa os mesmos coeficientes e limites de :func:`capacidade`.
    """
    if metodo not in METODOS:
        raise ValueError(f"Método desconhecido: {metodo!r}. Use um de {METODOS}.")
    camadas = [(N, dz, s) for N, dz, s in camadas if np.any(np.asarray(dz) > 0)]
    if not camadas:
        raise ValueError("Informe pelo menos uma camada de fuste com espessura positiva.")
    Ap, U, tipo = estaca.Ap, estaca.U, estaca.tipo
    L = sum(dz for _, dz, _ in camadas)
    if metodo == "Aoki-Velloso":
        F1 = 1 + estaca.dimensao / 0.80 if tipo == "pré-moldada" else _F1[tipo]
        K, Npl = AV_SOLO[solo_ponta][0], np.minimum(Np, 40)
        det = {"F1": F1, "F2": 2 * F1, "K": K}
        Rp = K * Npl / F1 * Ap
        tr = [{"N": np.minimum(N, 40), "K": AV_SOLO[s][0], "alfa": AV_SOLO[s][1],
               "rl": AV_SOLO[s][0] * AV_SOLO[s][1] * np.minimum(N, 40) / (2 * F1)} for N, _, s in camadas]
    elif metodo == "Décourt-Quaresma":
        a, Npl = 1.0 if tipo in CRAVADAS else _DQ_ALFA[tipo][_classe(solo_ponta)], np.minimum(Np, 50)
        NL = sum(np.clip(N, 3, 50) * dz for N, dz, _ in camadas) / L
        det = {"C": _C(solo_ponta), "alfa": a, "NL": NL}
        Rp = a * _C(solo_ponta) * Npl * Ap
        b = [1.0 if tipo in CRAVADAS else _DQ_BETA[tipo][_classe(s)] for _, _, s in camadas]
        tr = [{"N": np.clip(N, 3, 50), "beta": bi, "rl": bi * 10 * (NL / 3 + 1)} for (N, _, _), bi in zip(camadas, b)]
    else:
        col, Npl = _TX_COL[tipo], np.minimum(Np, 40)
        det = {"alfa": _TX_ALFA[_solo_tx(solo_ponta)][col], "beta": _TX_BETA[col]}
        Rp = det["alfa"] * Npl * Ap
        tr = [{"N": np.minimum(N, 40), "rl": _TX_BETA[col] * np.minimum(N, 40)} for N, _, _ in camadas]
    for x, (_, dz, s) in zip(tr, camadas):
        x.update(dz=dz, solo=s, Rl=U * x["rl"] * dz)
    Rl = sum(x["Rl"] for x in tr)
    if limitar_ponta is None:
        limitar_ponta = tipo not in CRAVADAS
    Rpa = np.minimum(Rp, Rl) if limitar_ponta else Rp
    return {**det, "Ap": Ap, "U": U, "Np": Npl, "trechos": tr, "Rl": Rl, "Rp_calc": Rp, "Rp": Rpa, "R": Rl + Rpa, "limitar": limitar_ponta}
