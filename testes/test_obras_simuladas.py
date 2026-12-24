"""Cortina em balanço e obras simuladas dos artigos."""
import json
from pathlib import Path

import numpy as np
import pytest

from geotecnia import cortinas as CT

CASOS = json.loads((Path(__file__).parents[1] / "dados" / "obras_simuladas" / "conferencia_cortina.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("i", range(0, len(CASOS), 5))
def test_cortina_repete_o_motor_do_app(i):
    """Z e momento máximo do motor JavaScript de victortlacerda/cortina-e-muro."""
    c = dict(CASOS[i])
    Z, Z15, M = c.pop("Z_app"), c.pop("Z15_app"), c.pop("M_app")
    assert CT.ficha_teorica(**c) == pytest.approx(Z, rel=1e-4)
    assert CT.ficha_teorica(1.5, **c) == pytest.approx(Z15, rel=1e-4)
    assert float(CT.fs_cortina(D=1.2 * Z, **c)["Mmax"]) == pytest.approx(M, rel=1e-4)


def test_ficha_no_equilibrio_tem_fs_1():
    c = {k: v for k, v in CASOS[0].items() if not k.endswith("_app")}
    assert float(CT.fs_cortina(D=1.2 * CT.ficha_teorica(**c), **c)["Ficha"]) == pytest.approx(1, abs=1e-9)


def test_cortina_vetorizada():
    c = {k: v for k, v in CASOS[1].items() if not k.endswith("_app")}
    v = CT.fs_cortina(D=6.0, **{**c, "phi2": np.array([30.0, c["phi2"]])})["Ficha"]
    assert v[1] == pytest.approx(float(CT.fs_cortina(D=6.0, **c)["Ficha"])) and v.shape == (2,)


def test_momento_resistente_de_secao_pouco_armada():
    """Com pouco aço, o momento tende a As·fy vezes um braço entre 0,6 d e 0,9 d da camada tracionada."""
    M = CT.momento_resistente(.5, 8, 16, .07, 25, 500)
    assert 90 < M < 180
    assert CT.momento_resistente(.5, 8, 20, .07, 25, 500) > M


def test_programas_da_fase_10():
    """A superfície refeita a partir dos resultados guardados repete os β publicados."""
    from artigos.obras_simuladas.calculos import programas
    p = programas()
    assert [round(p[k]["beta"], 2) for k in ("Slide (Spencer)", "PLAXIS (ψ = 0)", "PLAXIS (ψ = φ')")] == [1.73, 1.05, 1.61]


def test_montagem_dos_artigos_de_muro_e_cortina():
    """As afirmações do texto e as memórias passo a passo são conferidas durante a montagem."""
    from artigos.obras_simuladas import a3_muro, a4_cortina, calculos
    assert a3_muro.montar(calculos.muro()).blocos and a4_cortina.montar(calculos.cortina()).blocos
