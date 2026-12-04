"""Command line: python3 -m pulso [medir|pagina] ..."""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import __version__, history, measure, page, table


def load_targets(path):
    targets = json.loads(Path(path).read_text(encoding="utf-8"))
    for target in targets:
        if not {"nome", "host", "porta"} <= target.keys():
            raise ValueError(f"alvo incompleto (precisa de nome, host e porta): {target}")
    return targets


def main(argv=None):
    parser = argparse.ArgumentParser(prog="pulso", description="Mede a latência TCP de uma lista de alvos.")
    parser.add_argument("--version", action="version", version=f"pulso {__version__}")
    parser.add_argument("comando", choices=["medir", "pagina"],
                        help="medir: mede e mostra a tabela; pagina: gera a página a partir do histórico")
    parser.add_argument("--alvos", default="alvos.json", help="ficheiro com os alvos (por omissão: alvos.json)")
    parser.add_argument("--historico", help="ficheiro JSON onde acumular as medições")
    parser.add_argument("--pagina", help="ficheiro HTML a gerar")
    parser.add_argument("--amostras", type=int, default=5, help="amostras por alvo (por omissão: 5)")
    args = parser.parse_args(argv)

    try:
        targets = load_targets(args.alvos)
    except (OSError, ValueError) as error:
        print(f"pulso: erro: {error}", file=sys.stderr)
        return 1

    rounds = history.load(args.historico) if args.historico else []
    if args.comando == "medir":
        if not 1 <= args.amostras <= 20:
            print("pulso: erro: --amostras tem de estar entre 1 e 20", file=sys.stderr)
            return 1
        results = measure.measure_all(targets, samples=args.amostras)
        print(table.render(results))
        when = datetime.now(timezone.utc).isoformat(timespec="seconds")
        rounds = history.append(rounds, when, results)
        if args.historico:
            history.save(args.historico, rounds)
    if args.pagina:
        names = [target["nome"] for target in targets]
        Path(args.pagina).write_text(page.render(names, rounds), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
