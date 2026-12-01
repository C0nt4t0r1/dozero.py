import argparse
import sys
from pathlib import Path
from typing import List, Optional

from .arvore import imprimir_arvore
from .erros import ErroBeginPy
from .execucao import Executor
from .pipeline import ANALISES, ler_fonte, parsear, verificar


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="beginpy", description="Interpretador da linguagem educacional Begin.py"
    )
    parser.add_argument("arquivo", help="Caminho para o arquivo .bpy")
    parser.add_argument("--arvore", action="store_true", help="Imprime a árvore sintática abstrata")
    parser.add_argument(
        "--analise",
        choices=list(ANALISES),
        default="ad",
        help="Análise semântica: ot (Ordem do Texto) ou ad (Atribuição Definida, padrão)",
    )
    parser.add_argument(
        "--verificar",
        action="store_true",
        help="Só verifica o programa (sintaxe e análise semântica), sem executá-lo",
    )
    args = parser.parse_args(argv)

    caminho = Path(args.arquivo)
    if not caminho.exists():
        print(f"Arquivo não encontrado: {caminho}", file=sys.stderr)
        return 1
    if not caminho.is_file():
        print(f"O caminho informado não é um arquivo: {caminho}", file=sys.stderr)
        return 1

    try:
        codigo = ler_fonte(caminho)
    except UnicodeDecodeError:
        print(
            f"Não foi possível ler {caminho.name}: o arquivo precisa estar salvo em UTF-8.",
            file=sys.stderr,
        )
        return 1
    try:
        programa = parsear(codigo, caminho.name)
        if args.arvore:
            print(imprimir_arvore(programa))

        erros = verificar(programa, caminho.name, args.analise)
        for erro in erros:
            print(erro.formatar(codigo), file=sys.stderr)
        if erros:
            return 1

        if args.verificar:
            print("Nenhum erro encontrado.")
            return 0

        Executor(arquivo=caminho.name).executar(programa)
        return 0
    except ErroBeginPy as erro:
        print(erro.formatar(codigo), file=sys.stderr)
        return 1
    except EOFError:
        print("A entrada terminou antes de o programa pedir um valor.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        # Ctrl+C durante um "ler" ou um laço longo: sai sem mostrar o traceback.
        print("\nExecução interrompida pelo usuário.", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
