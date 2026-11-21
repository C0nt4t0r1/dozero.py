from typing import Callable, List, Optional, Tuple

from .arvore import (
    NoAST, Programa, Mostrar, Ler, Atribuicao, Se, Enquanto, Repetir,
    Binaria, Unaria, Numero, Texto, Logico, Nome
)
from .erros import ErroBeginPy, Relator
from .lexico import OPERADORES_RELACIONAIS, Token

TIPOS_RELACIONAIS = tuple(OPERADORES_RELACIONAIS.values())

DESCRICAO_ESTRUTURAL = {
    "NOVA_LINHA": "o fim da linha",
    "FIM": "o fim do arquivo",
    "INDENTA": "um recuo inesperado",
    "DEDENTA": "o fim do bloco",
}


class AnalisadorSintatico:
    def __init__(self, tokens: List[Token], arquivo: str = "<entrada>"):
        self.tokens = tokens
        self.erro = Relator(arquivo, "Sintático")
        self.pos = 0

    def atual(self) -> Token:
        return self.tokens[self.pos]

    def avancar(self) -> Token:
        tok = self.tokens[self.pos]
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return tok

    def verificar(self, *tipos: str) -> bool:
        return self.atual().tipo in tipos

    def erro_em(self, tok: Token, mensagem: str, dica: Optional[str] = None) -> ErroBeginPy:
        comprimento = 1 if tok.tipo in DESCRICAO_ESTRUTURAL else max(1, len(tok.lexema))
        return self.erro.em(tok, mensagem, dica, comprimento)

    def rotulo(self, tok: Token) -> str:
        return DESCRICAO_ESTRUTURAL.get(tok.tipo) or f'"{tok.lexema}"'

    def consumir(self, tipo: str, mensagem: str, dica: Optional[str] = None) -> Token:
        if self.verificar(tipo):
            return self.avancar()
        raise self.erro_em(self.atual(), mensagem, dica)

    def analisar(self) -> Programa:
        comandos: List[NoAST] = []
        while not self.verificar("FIM"):
            comandos.append(self.comando())
        return Programa(linha=1, coluna=1, comandos=comandos)

    def comando(self) -> NoAST:
        tipo = self.atual().tipo
        if tipo == "SE":
            return self.se()
        if tipo == "ENQUANTO":
            return self.enquanto()
        if tipo == "REPETIR":
            return self.repetir()
        cmd = self.simples()
        self.consumir("NOVA_LINHA", "Esperada quebra de linha após o comando.")
        return cmd

    def simples(self) -> NoAST:
        tok = self.atual()
        if tok.tipo == "MOSTRAR":
            self.avancar()
            expressoes = [self.expr()]
            while self.verificar("VIRGULA"):
                self.avancar()
                expressoes.append(self.expr())
            return Mostrar(tok.linha, tok.coluna, expressoes)

        if tok.tipo == "LER":
            self.avancar()
            nome = self.consumir(
                "IDENTIFICADOR",
                'Esperado o nome de uma variável após "ler".',
                "Exemplo: ler idade",
            )
            return Ler(tok.linha, tok.coluna, nome.lexema)

        if tok.tipo == "IDENTIFICADOR":
            nome = self.avancar()
            self.consumir(
                "ATRIB",
                f'Esperado "=" após "{nome.lexema}".',
                'Para atribuir um valor, use "=" (ex: x = 10).',
            )
            return Atribuicao(nome.linha, nome.coluna, nome.lexema, self.expr())

        raise self.erro_em(
            tok,
            f"Comando inesperado: {self.rotulo(tok)}.",
            "Comandos válidos: mostrar, ler, atribuição, se, enquanto ou repetir.",
        )

    def se(self) -> Se:
        tok = self.avancar()
        condicao = self.condicao()
        self.consumir(
            "DOIS_PONTOS", 'Esperado ":" após a condição do "se".',
            "Exemplo: se nota maior ou igual a 7:",
        )
        entao = self.bloco()
        senao: List[NoAST] = []
        if self.verificar("SENAO"):
            self.avancar()
            if self.verificar("SE"):
                senao = [self.se()]
            else:
                self.consumir(
                    "DOIS_PONTOS", 'Esperado ":" ou "se" após "senão".',
                    'Use "senão:" ou "senão se <condição>:".',
                )
                senao = self.bloco()
        return Se(tok.linha, tok.coluna, condicao, entao, senao)

    def enquanto(self) -> Enquanto:
        tok = self.avancar()
        condicao = self.condicao()
        self.consumir(
            "DOIS_PONTOS", 'Esperado ":" após a condição do "enquanto".',
            "Exemplo: enquanto x menor que 10:",
        )
        return Enquanto(tok.linha, tok.coluna, condicao, self.bloco())

    def repetir(self) -> Repetir:
        tok = self.avancar()
        quantidade = self.expr()
        self.consumir(
            "VEZES", 'Esperado a palavra "vezes" após a quantidade em "repetir".',
            "Exemplo: repetir 3 vezes:",
        )
        self.consumir("DOIS_PONTOS", 'Esperado ":" após "vezes".', "Exemplo: repetir 3 vezes:")
        return Repetir(tok.linha, tok.coluna, quantidade, self.bloco())

    def bloco(self) -> List[NoAST]:
        self.consumir("NOVA_LINHA", 'Esperada quebra de linha após ":".')
        self.consumir(
            "INDENTA", "Esperado bloco recuado na linha seguinte.",
            "Recue os comandos internos com 4 espaços.",
        )
        comandos: List[NoAST] = []
        while not self.verificar("DEDENTA", "FIM"):
            comandos.append(self.comando())
        self.consumir("DEDENTA", "Esperado fim do bloco recuado.")
        return comandos

    def condicao(self) -> NoAST:
        no = self.expr()
        if self.verificar("ATRIB"):
            raise self.erro_em(
                self.atual(),
                'O símbolo "=" é usado para atribuição, não para comparação.',
                'Para comparar, use "igual a" (ex: se idade igual a 18:).',
            )
        return no

    def cadeia(self, operando: Callable[[], NoAST], tipos: Tuple[str, ...]) -> NoAST:
        no = operando()
        while self.verificar(*tipos):
            op = self.avancar()
            no = Binaria(op.linha, op.coluna, no, op.lexema, operando())
        return no

    def expr(self) -> NoAST:
        return self.cadeia(self.conj, ("OU",))

    def conj(self) -> NoAST:
        return self.cadeia(self.neg, ("E",))

    def neg(self) -> NoAST:
        if self.verificar("NAO"):
            op = self.avancar()
            return Unaria(op.linha, op.coluna, "não", self.neg())
        return self.comparacao()

    def comparacao(self) -> NoAST:
        no = self.arit()
        if self.verificar(*TIPOS_RELACIONAIS):
            op = self.avancar()
            return Binaria(op.linha, op.coluna, no, op.lexema, self.arit())
        return no

    def arit(self) -> NoAST:
        return self.cadeia(self.termo, ("MAIS", "MENOS"))

    def termo(self) -> NoAST:
        return self.cadeia(self.fator, ("MULT", "DIV"))

    def fator(self) -> NoAST:
        if self.verificar("MENOS"):
            op = self.avancar()
            return Unaria(op.linha, op.coluna, "-", self.fator())
        return self.primario()

    def primario(self) -> NoAST:
        tok = self.atual()
        if tok.tipo == "NUMERO":
            self.avancar()
            return Numero(tok.linha, tok.coluna, float(tok.lexema))
        if tok.tipo == "TEXTO":
            self.avancar()
            return Texto(tok.linha, tok.coluna, tok.lexema)
        if tok.tipo in ("VERDADEIRO", "FALSO"):
            self.avancar()
            return Logico(tok.linha, tok.coluna, tok.tipo == "VERDADEIRO")
        if tok.tipo == "IDENTIFICADOR":
            self.avancar()
            return Nome(tok.linha, tok.coluna, tok.lexema)
        if tok.tipo == "ABRE_PAR":
            self.avancar()
            no = self.expr()
            self.consumir("FECHA_PAR", 'Esperado ")" para fechar a expressão.')
            return no
        raise self.erro_em(
            tok, f"Expressão inválida: encontrei {self.rotulo(tok)} onde era esperado um valor."
        )
