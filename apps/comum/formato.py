"""Números em português."""


def num(v, casas=2):
    """Número com vírgula decimal."""
    return f"{v:,.{casas}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def fpf(p):
    """Probabilidade de falha legível: "1 em N" e porcentagem."""
    if p < 1e-15:
        return "menor que 1 em mil trilhões"
    n = 1 / p
    if n >= 100:
        n = float(f"{n:.1e}")  # dois algarismos significativos bastam
    if n < 1e6:
        um = num(n, 1 if n < 10 else 0)
    elif n < 1e12:
        v, nome = (n / 1e6, "milhões") if n < 1e9 else (n / 1e9, "bilhões")
        um = f"{num(v, 1)} {nome}"
    else:
        um = f"{num(n / 1e12, 0)} trilhões"
    return f"1 em {um}" + (f" ({num(100 * p, 2)}%)" if p >= 5e-5 else "")
