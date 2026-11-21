from typing import Dict, List

from .arvore import NoAST, Programa, Ler, Atribuicao, Se, Enquanto, Repetir, expressoes_de
from .erros import ErroBeginPy
from .semantico_comum import AnalisadorSemantico


class AnalisadorSemanticoOT(AnalisadorSemantico):
    """Um nome conta como atribuído se recebeu valor em qualquer ponto anterior do texto."""

    def __init__(self, arquivo: str = "<entrada>"):
        super().__init__(arquivo)
        self.atribuidas: Dict[str, int] = {}

    def analisar(self, programa: Programa) -> List[ErroBeginPy]:
        self._comandos(programa.comandos)
        return self.erros

    def _comandos(self, comandos: List[NoAST]) -> None:
        for cmd in comandos:
            self._comando(cmd)

    def _comando(self, cmd: NoAST) -> None:
        for expressao in expressoes_de(cmd):
            self._usar(expressao, self.atribuidas)

        if isinstance(cmd, (Ler, Atribuicao)):
            self.atribuidas.setdefault(cmd.identificador, cmd.linha)
        elif isinstance(cmd, Se):
            self._comandos(cmd.bloco_entao)
            self._comandos(cmd.senao)
        elif isinstance(cmd, (Enquanto, Repetir)):
            self._comandos(cmd.bloco)
