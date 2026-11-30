
from typing import Dict, List

from .arvore import NoAST, Programa, Ler, Atribuicao, Se, Enquanto, Repetir, expressoes_de
from .erros import ErroBeginPy
from .semantico_comum import AnalisadorSemantico


# Analisador semântico que verifica as variáveis considerando a ordem do texto.
class AnalisadorSemanticoOT(AnalisadorSemantico):
    """Um nome conta como atribuído se recebeu valor em qualquer ponto anterior do texto."""

    def __init__(self, arquivo: str = "<entrada>"):
        super().__init__(arquivo)

        # Armazena as variáveis atribuídas e suas linhas.
        self.atribuidas: Dict[str, int] = {}

    # Inicia a análise dos comandos do programa.
    def analisar(self, programa: Programa) -> List[ErroBeginPy]:
        self._comandos(programa.comandos)
        return self.erros

    # Percorre a lista de comandos para realizar a análise.
    def _comandos(self, comandos: List[NoAST]) -> None:
        for cmd in comandos:
            self._comando(cmd)

    # Analisa individualmente cada comando do programa.
    def _comando(self, cmd: NoAST) -> None:

        # Verifica se as variáveis utilizadas já foram atribuídas.
        for expressao in expressoes_de(cmd):
            self._usar(expressao, self.atribuidas)

        # Registra variáveis que receberam valores.
        if isinstance(cmd, (Ler, Atribuicao)):
            self.atribuidas.setdefault(cmd.identificador, cmd.linha)

        # Analisa os blocos condicionais.
        elif isinstance(cmd, Se):
            self._comandos(cmd.bloco_entao)
            self._comandos(cmd.senao)

        # Analisa os comandos dentro de estruturas de repetição.
        elif isinstance(cmd, (Enquanto, Repetir)):
            self._comandos(cmd.bloco)
