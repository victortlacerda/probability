"""Cada distribuição deve reproduzir a média e o CV pedidos."""
import numpy as np
import pytest

from nucleo import TIPOS, Variavel

CASOS = [(t, 50.0, 0.2) for t in TIPOS] + [
    ("lognormal", 1200, 0.30), ("weibull", 10, 0.8), ("gama", 5, 1.5),
    ("gumbel", 100, 0.25), ("normal", -3, 0.5),
]


@pytest.mark.parametrize("tipo,media,cv", CASOS)
def test_momentos(tipo, media, cv):
    kw = {"minimo": 0, "maximo": 100} if tipo == "beta" else {}
    v = Variavel(tipo, media=media, cv=cv, **kw)
    assert v.dist.mean() == pytest.approx(media, rel=1e-9)
    assert v.dist.std() == pytest.approx(abs(media) * cv, rel=1e-8)


@pytest.mark.parametrize("tipo", TIPOS)
def test_amostras_e_transformacoes(tipo):
    kw = {"minimo": 0, "maximo": 100} if tipo == "beta" else {}
    v = Variavel(tipo, media=50, cv=0.2, **kw)
    x = v.amostrar(200_000, rng=3)
    assert x.mean() == pytest.approx(50, rel=0.005)
    assert x.std() == pytest.approx(10, rel=0.02)
    z = np.array([-6.0, -2.0, 0.0, 1.5, 6.0])
    assert np.allclose(v.z_de_x(v.x_de_z(z)), z, atol=1e-6)


def test_triangular_com_moda():
    v = Variavel("triangular", media=30, desvio=3, moda=28)
    assert v.dist.mean() == pytest.approx(30)
    assert v.dist.std() == pytest.approx(3)
    assert v.parametros["moda"] == 28


def test_gumbel_minimos():
    v = Variavel("gumbel", media=100, cv=0.2, extremo="minimos")
    assert v.dist.mean() == pytest.approx(100)
    assert v.dist.std() == pytest.approx(20)


def test_lognormal_parametros_classicos():
    v = Variavel("lognormal", media=1200, cv=0.30)
    zeta = np.sqrt(np.log(1 + 0.09))
    assert v.parametros["zeta"] == pytest.approx(zeta)
    assert v.parametros["lambda"] == pytest.approx(np.log(1200) - zeta ** 2 / 2)


@pytest.mark.parametrize("kw", [
    dict(tipo="lognormal", media=-1, cv=0.1),
    dict(tipo="normal", media=10),
    dict(tipo="xyz", media=1, cv=0.1),
    dict(tipo="beta", media=0.5, cv=1.2),
])
def test_erros(kw):
    with pytest.raises(ValueError):
        Variavel(**kw)
