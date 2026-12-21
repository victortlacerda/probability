"""Exemplo 2 — talude infinito seco com c' e φ' correlacionados (Cholesky + Nataf).

Fator de segurança (FS) do talude infinito sem água:

    FS = c' / (γ z sen i cos i) + tan φ' / tan i      falha quando FS < 1

Rode:  python exemplos/exemplo_talude.py
"""
import numpy as np

from nucleo import Variavel, ajustar, analisar, tabela_ajuste

i = np.radians(30.0)   # inclinação do talude
z = 4.0                # profundidade da superfície de ruptura, m

variaveis = {
    "c": Variavel("lognormal", media=8.0, cv=0.40),    # coesão efetiva c', kPa
    "phi": Variavel("normal", media=28.0, cv=0.10),    # ângulo de atrito efetivo φ', graus
    "gam": Variavel("normal", media=19.0, cv=0.05),    # peso específico γ, kN/m³
}


def FS(c, phi, gam):
    return c / (gam * z * np.sin(i) * np.cos(i)) + np.tan(np.radians(phi)) / np.tan(i)


res = analisar(FS, variaveis, limite=1.0, correlacao={("c", "phi"): -0.5},
               metodos=["fosm", "pem", "form", "monte_carlo", "importancia"], semente=7,
               opcoes={"monte_carlo": {"n": 2_000_000}})
print(f"FS com valores médios = {FS(8.0, 28.0, 19.0):.3f}\n")
print(res.tabela())
print("\nβ do PEM supondo FS lognormal:", round(res.pem.beta_lognormal, 4))
print("Vetor de importância γ (FORM, considera a correlação):",
      {k: round(v, 3) for k, v in res.form.gama.items()})

# Ajuste de distribuição a ensaios fictícios de c' (gerados aqui só para ilustrar)
ensaios = variaveis["c"].amostrar(40, rng=3)
print("\nAjuste de distribuições a 40 valores de c':")
print(tabela_ajuste(ajustar(ensaios, bootstrap=200, semente=1)))
