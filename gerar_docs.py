"""Gera docs/API.md a partir das docstrings de todas as funções e classes públicas.

Rode:  python gerar_docs.py
"""
import importlib
import inspect
from pathlib import Path

import nucleo

MODULOS = ["distribuicoes", "ajuste", "transformacao", "amostragem", "problema",
           "momentos", "form", "monte_carlo", "importancia", "sistemas", "fs_probabilistico", "cenarios", "formula",
           "comparador", "inverso", "analise", "graficos"]


def assinatura(obj):
    try:
        return str(inspect.signature(obj))
    except (TypeError, ValueError):
        return "(...)"


def main():
    linhas = [f"# Referência da API — nucleo {nucleo.__version__}", "",
              "Gerado automaticamente por `gerar_docs.py` a partir das docstrings.", ""]
    for nome in MODULOS:
        mod = importlib.import_module(f"nucleo.{nome}")
        linhas += [f"## `nucleo.{nome}`", "", inspect.cleandoc(mod.__doc__ or ""), ""]
        for n, obj in inspect.getmembers(mod):
            if n.startswith("_") or getattr(obj, "__module__", None) != mod.__name__:
                continue
            if not (inspect.isfunction(obj) or inspect.isclass(obj)):
                continue
            tipo = "classe" if inspect.isclass(obj) else "função"
            linhas += [f"### `{n}{assinatura(obj)}` ({tipo})", "", "```text",
                       inspect.cleandoc(obj.__doc__ or "(sem documentação)"), "```", ""]
            if inspect.isclass(obj):
                for mn, m in inspect.getmembers(obj):
                    if mn.startswith("_") or mn in getattr(obj, "__dataclass_fields__", {}):
                        continue
                    doc = inspect.getdoc(m)
                    if doc and (inspect.isfunction(m) or isinstance(m, property)
                                or inspect.ismethod(m)):
                        sig = "" if isinstance(m, property) else assinatura(m)
                        linhas += [f"- **`{n}.{mn}{sig}`** — {doc.splitlines()[0]}"]
                linhas.append("")
    destino = Path(__file__).with_name("docs") / "API.md"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text("\n".join(linhas), encoding="utf-8")
    print(f"Documentação gerada em {destino}")


if __name__ == "__main__":
    main()
