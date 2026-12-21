"""Exemplo 1 — estaca: resistência lognormal × carga normal (interface do roteiro).

Rode:  python exemplos/exemplo_estaca.py
"""
from pathlib import Path

from nucleo import Variavel, analisar
from nucleo.graficos import grafico_convergencia, grafico_sensibilidade

SAIDA = Path(__file__).with_name("saida")
SAIDA.mkdir(exist_ok=True)

R = Variavel("lognormal", media=1200, cv=0.30)   # resistência da estaca, kN
S = Variavel("normal", media=600, cv=0.10)       # carga no topo, kN

res = analisar(lambda R, S: R - S, {"R": R, "S": S},
               metodos=["fosm", "pem", "form", "monte_carlo", "importancia"],
               semente=2026, opcoes={"monte_carlo": {"n": 1_000_000}})
print(res.tabela())
print("\nPonto de projeto (FORM):", {k: round(v, 1) for k, v in res.form.x_estrela.items()})
print("Sensibilidade α²:", {k: f"{100 * v:.1f} %" for k, v in res.form.importancia.items()})
print("Fator de segurança (FS) global médio = 1200/600 = 2,0")

try:
    grafico_convergencia(res.monte_carlo, SAIDA / "estaca_convergencia_mc.png")
    grafico_sensibilidade(res.form, SAIDA / "estaca_sensibilidade.png")
    print(f"\nGráficos salvos em {SAIDA}")
except ImportError:
    print("\n(matplotlib não instalado: gráficos não gerados)")
