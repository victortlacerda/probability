r"""Bishop simplificado com busca em grade, na mesma geometria dos casos do Slide e do PLAXIS (Fase 10).

É o motor de equilíbrio limite que roda sem programa comercial: serve para calibrar o estudo, conferir o Slide
e fazer milhares de avaliações em Monte Carlo.

.. math::
   FS = \frac{\sum\,[c'b + (W - ub)\tan\phi']/m_\alpha}{\sum W\sin\alpha}, \qquad
   m_\alpha = \cos\alpha + \frac{\sin\alpha\tan\phi'}{FS}

A geometria repete ``geo/geometria.py`` do repositório dados-sim-estab-taludes: pé à esquerda em (2H, D), crista à
direita, base rígida em y = 0 e D = 1,5 H. O nível d'água sai do pé, sobe em reta até a altura ``hw`` a uma
distância H atrás da crista e segue horizontal; a poropressão é hidrostática na vertical. Peso: γ acima do nível
d'água e γsat abaixo.

Referência: Bishop, A. W. The use of the slip circle in the stability analysis of slopes. *Géotechnique*,
5(1), 7-17, 1955. Whitman, R. V.; Bailey, W. A. *JSMFD ASCE*, 93(SM4), 475-498, 1967 (:math:`m_\alpha > 0{,}2`).
"""
from __future__ import annotations

import functools

import numpy as np

GAMA_W = 9.81
M_ALFA_MIN = 0.2


class TaludeBishop:
    """Talude de altura ``H`` e inclinação ``beta`` (graus). A grade de círculos é montada uma vez só."""

    def __init__(self, H, beta, D=None, fatias=30, centros=(26, 26), raios=26, prof_min=0.05):
        self.H, self.beta = float(H), float(beta)
        if not 0 < self.beta < 90:
            raise ValueError("A inclinação do talude deve ficar entre 0 e 90 graus.")
        if self.H <= 0:
            raise ValueError("A altura do talude deve ser positiva.")
        D = self.D = 1.5 * H if D is None else float(D)
        self.xp = 2 * H
        self.xc = self.xp + H / np.tan(np.radians(beta))
        self.W = self.xc + 2.5 * H
        self.tx = np.array([0, self.xp, self.xc, self.W])
        self.ty = np.array([D, D, D + H, D + H])
        esq = 0.8 + 0.8 * np.clip((beta - 45) / 15, 0, 1)  # talude íngreme: centro crítico mais à esquerda
        cx = np.linspace(self.xp - esq * H, self.xc + 0.4 * H, centros[0])
        cy = np.linspace(D + 1.02 * H, D + 3.2 * H, centros[1])
        X, Y = (a.ravel() for a in np.meshgrid(cx, cy))
        r_pe = np.hypot(X - self.xp, Y - D)
        dmin = np.minimum(self._dist_face(X, Y), Y - D - H)
        # raios: do que toca o terreno ao que passa pelo pé (onde o mínimo costuma estar) e alguns mais fundos
        k, m = np.linspace(0, 1, raios + 1)[1:], np.array([0.05, 0.12, 0.2, 0.3, 0.45, 0.6]) * H
        dmin = np.maximum(dmin, 0)[:, None]
        R = np.column_stack([dmin + k * np.maximum(r_pe[:, None] - dmin, 0), r_pe[:, None] + m])
        X, Y = (np.repeat(a[:, None], R.shape[1], 1).ravel() for a in (X, Y))
        R = R.ravel()
        ok = (R <= Y + 1e-9) & (R > 0)
        self._montar(X[ok], Y[ok], R[ok], fatias, prof_min * H)

    def _dist_face(self, X, Y):
        ax, ay, bx, by = self.xp, self.D, self.xc, self.D + self.H
        t = np.clip(((X - ax) * (bx - ax) + (Y - ay) * (by - ay)) / ((bx - ax) ** 2 + (by - ay) ** 2), 0, 1)
        return np.hypot(ax + t * (bx - ax) - X, ay + t * (by - ay) - Y)

    def _montar(self, X, Y, R, n, prof_min):
        # saída (à esquerda) e entrada (à direita) de cada círculo: interseções exatas com o terreno
        h1 = np.sqrt(np.maximum(R ** 2 - (Y - self.D) ** 2, 0))            # nível do pé
        h2 = np.sqrt(np.maximum(R ** 2 - (Y - self.D - self.H) ** 2, 0))   # nível da crista
        t = np.array([self.xc - self.xp, self.H])
        L2 = t @ t
        b = ((X - self.xp) * t[0] + (Y - self.D) * t[1]) / L2
        disc = b ** 2 - ((X - self.xp) ** 2 + (Y - self.D) ** 2 - R ** 2) / L2
        raiz = np.sqrt(np.maximum(disc, 0))
        s1, s2 = b - raiz, b + raiz                                       # posição na face, de 0 (pé) a 1 (crista)
        esq = X - h1
        sai_base = (R > np.abs(Y - self.D)) & (esq <= self.xp + 1e-9) & (esq >= 0)
        sai_face = (disc > 0) & (s1 > -1e-9) & (s1 < 1) & ~sai_base
        x1 = np.where(sai_base, esq, self.xp + s1 * t[0])
        dire = X + h2
        ent_crista = (R > np.abs(Y - self.D - self.H)) & (dire >= self.xc - 1e-9) & (dire <= self.W)
        ent_face = (disc > 0) & (s2 > 0) & (s2 <= 1) & ~ent_crista
        x2 = np.where(ent_crista, dire, self.xp + s2 * t[0])
        bom = (sai_base | sai_face) & (ent_crista | ent_face) & (x2 - x1 > 1e-3 * self.H) & (x2 <= X + R) & (x2 > self.xp)
        X, Y, R, x1, x2 = (a[bom] for a in (X, Y, R, x1, x2))
        lb = (x2 - x1) / n
        xm = x1[:, None] + (np.arange(n) + 0.5) * lb[:, None]
        yb = Y[:, None] - np.sqrt(np.maximum(R[:, None] ** 2 - (xm - X[:, None]) ** 2, 0))
        yt = np.interp(xm, self.tx, self.ty)
        alt = yt - yb
        sel = (alt.min(axis=1) > -1e-6 * self.H) & (alt.max(axis=1) >= prof_min)
        self.c = np.column_stack([X, Y, R, x1, x2])[sel]
        self.b, self.xm, self.yb, self.yt, self.alt = lb[sel, None], xm[sel], yb[sel], yt[sel], np.maximum(alt[sel], 0)
        self.sen = (self.xm - self.c[:, :1]) / self.c[:, 2:3]
        self.cos = np.sqrt(1 - self.sen ** 2)

    def fs(self, c, phi, gama, gama_sat=None, hw=None, detalhe=False):
        """Fator de segurança (FS) mínimo. ``phi`` em graus; ``hw`` em metros acima do pé (``None`` = seco)."""
        gama_sat = gama + 2.0 if gama_sat is None else gama_sat
        t = np.tan(np.radians(phi))
        if hw is None:
            hsat = 0.0
        else:
            fim = self.xc + self.H
            # em cada ponto, a menor cota entre a linha d'água e o terreno
            ya = np.minimum(np.interp(self.xm, [0, self.xp, fim, self.W + 1], [self.D, self.D, self.D + hw, self.D + hw]), self.yt)
            hsat = np.clip(ya - self.yb, 0, None)
        W = self.b * (gama * (self.alt - hsat) + gama_sat * hsat)
        mov = (W * self.sen).sum(axis=1)
        res = c * self.b + np.maximum(W - GAMA_W * hsat * self.b, 0) * t
        F = np.full(len(mov), 1.5)
        with np.errstate(divide="ignore", invalid="ignore"):
            for _ in range(60):
                ma = self.cos + self.sen * t / F[:, None]
                novo = (res / ma).sum(axis=1) / mov
                pronto = np.nanmax(np.abs(novo - F)) < 1e-6
                F = np.where(novo > 0, novo, np.nan)
                if pronto:
                    break
            ma = self.cos + self.sen * t / F[:, None]
        F = np.where((mov > 0) & (ma.min(axis=1) > M_ALFA_MIN) & np.isfinite(F), F, np.inf)
        i = int(np.argmin(F))
        if not np.isfinite(F[i]):
            return (np.nan, None) if detalhe else np.nan
        return (float(F[i]), dict(zip(("xc", "yc", "r", "x1", "x2"), map(float, self.c[i])))) if detalhe else float(F[i])


@functools.lru_cache(maxsize=16)
def _talude(H, beta, D):
    return TaludeBishop(H, beta, D)


def fs_bishop(H, beta, c, phi, gama, gama_sat=None, hw=None, D=None) -> float:
    """Fator de segurança (FS) mínimo de Bishop simplificado para talude homogêneo."""
    return _talude(float(H), float(beta), None if D is None else float(D)).fs(c, phi, gama, gama_sat, hw)
