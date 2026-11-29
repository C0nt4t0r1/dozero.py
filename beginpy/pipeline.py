"""Etapas do Begin.py reunidas em funções: ler, analisar e verificar.

Usado pela linha de comando (__main__.py) e pelos testes.
"""

from pathlib import Path
from typing import List, Type

from .arvore import Programa
from .erros import ErroBeginPy
from .lexico import tokenizar
from .semantico_ad import AnalisadorSemanticoAD
from .semantico_comum import AnalisadorSemantico
from .semantico_ot import AnalisadorSemanticoOT
from .sintatico import AnalisadorSintatico

# Análises semânticas disponíveis na opção --analise.
ANALISES: dict = {"ot": AnalisadorSemanticoOT, "ad": AnalisadorSemanticoAD}


def ler_fonte(caminho: Path) -> str:
    # utf-8-sig: o Bloco de Notas do Windows pode gravar uma marca BOM no início.
    return caminho.read_text(encoding="utf-8-sig")


def parsear(codigo: str, arquivo: str) -> Programa:
    """Faz a análise léxica e sintática e devolve a árvore do programa."""
    return AnalisadorSintatico(tokenizar(codigo, arquivo), arquivo).analisar()


def verificar(programa: Programa, arquivo: str, analise: str = "ad") -> List[ErroBeginPy]:
    """Roda a análise semântica escolhida e devolve a lista de erros (vazia se não houver)."""
    classe: Type[AnalisadorSemantico] = ANALISES[analise]
    return classe(arquivo).analisar(programa)
