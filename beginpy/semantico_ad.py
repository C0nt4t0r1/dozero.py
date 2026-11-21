from typing import Dict, List, Optional, Set, Tuple

from .arvore import NoAST, Programa, Ler, Atribuicao, Se, Enquanto, Repetir, Numero, expressoes_de
from .erros import ErroBeginPy
from .semantico_comum import AnalisadorSemantico

Definidas = Dict[str, int]


def _repete_ao_menos_uma_vez(cmd: Repetir) -> bool:
    return isinstance(cmd.quantidade, Numero) and cmd.quantidade.valor > 0


class AnalisadorSemanticoAD(AnalisadorSemantico):
    """Atribuição definida (cap. 16 da especificação do Java): um nome só conta como
    atribuído se recebeu valor em todos os caminhos até o ponto de uso."""

    def __init__(self, arquivo: str = "<entrada>"):
        super().__init__(arquivo)
        self._condicionais: Dict[str, Tuple[str, int]] = {}

    def analisar(self, programa: Programa) -> List[ErroBeginPy]:
        self._bloco(programa.comandos, {})
        return self.erros

    def _bloco(self, comandos: List[NoAST], definidas: Definidas) -> Definidas:
        estado = definidas
        for cmd in comandos:
            estado = self._comando(cmd, estado)
        return estado

    def _comando(self, cmd: NoAST, estado: Definidas) -> Definidas:
        for expressao in expressoes_de(cmd):
            self._usar(expressao, estado)

        if isinstance(cmd, (Ler, Atribuicao)):
            return {**estado, cmd.identificador: estado.get(cmd.identificador, cmd.linha)}

        if isinstance(cmd, Se):
            apos_entao = self._bloco(cmd.bloco_entao, estado)
            novas_entao = apos_entao.keys() - estado.keys()
            if not cmd.senao:
                self._marcar(novas_entao, "se", cmd.linha)
                return estado
            apos_senao = self._bloco(cmd.senao, estado)
            novas_senao = apos_senao.keys() - estado.keys()
            self._marcar(novas_entao - novas_senao, "se", cmd.linha)
            self._marcar(novas_senao - novas_entao, "senão", cmd.linha)
            return {**estado, **{nome: min(apos_entao[nome], apos_senao[nome]) for nome in novas_entao & novas_senao}}

        if isinstance(cmd, Enquanto):
            self._marcar(self._bloco(cmd.bloco, estado).keys() - estado.keys(), "enquanto", cmd.linha)
            return estado

        if isinstance(cmd, Repetir):
            apos_corpo = self._bloco(cmd.bloco, estado)
            if _repete_ao_menos_uma_vez(cmd):
                return apos_corpo
            self._marcar(apos_corpo.keys() - estado.keys(), "repetir", cmd.linha)
            return estado

        return estado

    def _marcar(self, nomes: Set[str], estrutura: str, linha: int) -> None:
        for nome in nomes:
            self._condicionais[nome] = (estrutura, linha)

    def _explicar(self, identificador: str, definidas: Definidas) -> Tuple[str, Optional[str]]:
        if identificador not in self._condicionais:
            return super()._explicar(identificador, definidas)
        estrutura, linha = self._condicionais[identificador]
        return (
            f'A variável "{identificador}" só recebe valor dentro do "{estrutura}" da linha {linha}. '
            "Se o bloco não executar, ela chega aqui sem valor.",
            f'Atribua um valor inicial para "{identificador}" antes da linha {linha}.',
        )
