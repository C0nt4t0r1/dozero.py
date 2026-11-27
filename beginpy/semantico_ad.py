from typing import Dict, List, Optional, Set, Tuple

from .arvore import NoAST, Programa, Ler, Atribuicao, Se, Enquanto, Repetir, Numero, expressoes_de
from .erros import ErroBeginPy
from .semantico_comum import AnalisadorSemantico

# Tipo que guarda as variáveis já definidas e a linha em que foram definidas.
Definidas = Dict[str, int]


# Verifica se o comando "repetir" executa pelo menos uma vez.
# Isso acontece quando a quantidade é um número escrito no código e maior que zero.
def _repete_ao_menos_uma_vez(cmd: Repetir) -> bool:
    return isinstance(cmd.quantidade, Numero) and cmd.quantidade.valor > 0


# Analisador semântico baseado na Atribuição Definida (AD).
# Ele verifica se uma variável recebeu valor antes de ser usada.
class AnalisadorSemanticoAD(AnalisadorSemantico):
    """Atribuição definida (cap. 16 da especificação do Java): um nome só conta como
    atribuído se recebeu valor em todos os caminhos até o ponto de uso."""

    def __init__(self, arquivo: str = "<entrada>"):
        super().__init__(arquivo)
        # Guarda variáveis definidas apenas dentro de estruturas condicionais.
        self._condicionais: Dict[str, Tuple[str, int]] = {}

    # Ponto de entrada da análise: percorre os comandos do programa.
    def analisar(self, programa: Programa) -> List[ErroBeginPy]:
        self._bloco(programa.comandos, {})
        return self.erros

    # Analisa uma lista de comandos, atualizando o estado das variáveis definidas.
    def _bloco(self, comandos: List[NoAST], definidas: Definidas) -> Definidas:
        estado = definidas
        for cmd in comandos:
            estado = self._comando(cmd, estado)
        return estado

    # Analisa um comando e retorna o novo estado das variáveis definidas.
    def _comando(self, cmd: NoAST, estado: Definidas) -> Definidas:
        # Verifica as expressões usadas antes de executar o comando.
        for expressao in expressoes_de(cmd):
            self._usar(expressao, estado)

        # "ler" e atribuição definem a variável usada.
        if isinstance(cmd, (Ler, Atribuicao)):
            return {**estado, cmd.identificador: estado.get(cmd.identificador, cmd.linha)}

        # Analisa o "se", considerando os caminhos do "então" e do "senão".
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

        # No "enquanto", o bloco pode não executar, então nenhuma variável
        # definida apenas dentro dele é considerada definida depois.
        if isinstance(cmd, Enquanto):
            self._marcar(self._bloco(cmd.bloco, estado).keys() - estado.keys(), "enquanto", cmd.linha)
            return estado

        # No "repetir", se a quantidade garante pelo menos uma execução,
        # as variáveis definidas no bloco continuam definidas depois.
        if isinstance(cmd, Repetir):
            apos_corpo = self._bloco(cmd.bloco, estado)
            if _repete_ao_menos_uma_vez(cmd):
                return apos_corpo
            self._marcar(apos_corpo.keys() - estado.keys(), "repetir", cmd.linha)
            return estado

        return estado

    # Marca variáveis que só recebem valor dentro de uma estrutura específica.
    def _marcar(self, nomes: Set[str], estrutura: str, linha: int) -> None:
        for nome in nomes:
            self._condicionais[nome] = (estrutura, linha)

    # Cria uma mensagem de erro mais específica quando a variável
    # só foi definida dentro de um "se", "enquanto" ou "repetir".
    def _explicar(self, identificador: str, definidas: Definidas) -> Tuple[str, Optional[str]]:
        if identificador not in self._condicionais:
            return super()._explicar(identificador, definidas)
        estrutura, linha = self._condicionais[identificador]
        return (
            f'A variável "{identificador}" só recebe valor dentro do "{estrutura}" da linha {linha}. '
            "Se o bloco não executar, ela chega aqui sem valor.",
            f'Atribua um valor inicial para "{identificador}" antes da linha {linha}.',
        )
