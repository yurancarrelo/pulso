"""Plain-text table for the terminal."""


def fmt_ms(value):
    return "falhou" if value is None else f"{value:.1f} ms".replace(".", ",")


def render(results):
    rows = [("ALVO", "MEDIANA", "MÍN", "MÁX", "FALHAS")]
    for name, r in results.items():
        rows.append((name, fmt_ms(r["mediana"]), fmt_ms(r["min"]), fmt_ms(r["max"]),
                     f'{r["falhas"]}/{r["amostras"]}'))
    widths = [max(len(row[i]) for row in rows) for i in range(5)]
    lines = []
    for row in rows:
        cells = [row[0].ljust(widths[0])] + [row[i].rjust(widths[i]) for i in range(1, 5)]
        lines.append("  ".join(cells))
    return "\n".join(lines)
