"""Exibe somente contagens agregadas. Aceita JSON por arquivo ou entrada padrão."""

import argparse
import json
import sys
from pathlib import Path

from . import ler_lote, organizar

LIMITE = 8 * 1024 * 1024


class _Argumentos(argparse.ArgumentParser):
    def error(self, message: str):
        # O texto padrão pode reproduzir um caminho ou um argumento privado.
        self.exit(2, "Argumentos inválidos. Use --help para consultar a sintaxe.\n")


def main() -> int:
    parser = _Argumentos(description=__doc__)
    parser.add_argument("arquivo", help="Arquivo JSON UTF-8 ou - para entrada padrão.")
    args = parser.parse_args()
    try:
        if args.arquivo == "-":
            dados = sys.stdin.buffer.read(LIMITE + 1)
        else:
            with Path(args.arquivo).open("rb") as arquivo:
                dados = arquivo.read(LIMITE + 1)
        if len(dados) > LIMITE:
            raise ValueError("Lote maior que 8 MiB.")
        resultado = organizar(ler_lote(dados.decode("utf-8-sig")))
    except (OSError, UnicodeError):
        print("Falha ao ler arquivo UTF-8.", file=sys.stderr)
        return 2
    except ValueError as erro:
        print(erro, file=sys.stderr)
        return 2
    print(json.dumps(resultado.resumo(), indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
