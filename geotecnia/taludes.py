r"""Talude infinito com percolação paralela à superfície (Fase 4). Slide e Plaxis entram na Fase 10.

.. math::
   FS = \frac{c' + (\sigma - u)\tan\phi'}{\tau}, \quad \sigma = W\cos^2 i, \quad
   \tau = W \sin i\cos i, \quad u = \gamma_w\, m z \cos^2 i

com :math:`W = [\gamma(1-m) + \gamma_{sat} m]\,z + q_s` e m a fração da espessura z com água.
"""
from __future__ import annotations

import numpy as np

from .sapatas import GAMA_W


def fs_talude_infinito(c, phi, gama, gama_sat, z, i, m, qs=0.0) -> dict:
    """Fator de segurança (FS) do talude infinito. Ângulos em graus, m entre 0 e 1."""
    a = np.radians(i)
    W = (gama * (1 - m) + gama_sat * m) * z + qs
    sigma, tau = W * np.cos(a) ** 2, W * np.sin(a) * np.cos(a)
    u = GAMA_W * m * z * np.cos(a) ** 2
    s = c + np.maximum(sigma - u, 0) * np.tan(np.radians(phi))
    return {"W": W, "sigma": sigma, "tau": tau, "u": u, "s": s, "FS": s / tau}
