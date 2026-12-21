"""Abre o app do fator de segurança probabilístico de Aoki no navegador."""
import sys


def main():
    try:
        import docx, matplotlib, pandas, PIL, reportlab, scipy  # noqa: E401, F401
    except ImportError as e:
        sys.exit(f"Falta a biblioteca {e.name}. Dê dois cliques em instalar.bat e abra o programa de novo.")
    try:
        from apps.aoki_probabilistico.servidor import servir
    except ModuleNotFoundError as e:
        sys.exit(f"Falta o arquivo {e.name}. O programa precisa da pasta completa: extraia o ZIP inteiro numa pasta nova.")
    servir()


if __name__ == "__main__":
    main()
