from pathlib import Path
from typing import List, Type

from .arvore import Programa
from .erros import ErroBeginPy
from .lexico import tokenizar
from .semantico_ad import AnalisadorSemanticoAD
from .semantico_comum import AnalisadorSemantico
from .semantico_ot import AnalisadorSemanticoOT
from .sintatico import AnalisadorSintatico

ANALISES: dict = {"ot": AnalisadorSemanticoOT, "ad": AnalisadorSemanticoAD}


def ler_fonte(caminho: Path) -> str:
    # utf-8-sig: o Bloco de Notas do Windows pode gravar uma marca BOM no início.
    return caminho.read_text(encoding="utf-8-sig")


def parsear(codigo: str, arquivo: str) -> Programa:
    return AnalisadorSintatico(tokenizar(codigo, arquivo), arquivo).analisar()


def verificar(programa: Programa, arquivo: str, analise: str = "ad") -> List[ErroBeginPy]:
    classe: Type[AnalisadorSemantico] = ANALISES[analise]
    return classe(arquivo).analisar(programa)
