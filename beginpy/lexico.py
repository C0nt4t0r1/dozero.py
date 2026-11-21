import re
from dataclasses import dataclass
from typing import List

from .erros import Relator


@dataclass
class Token:
    tipo: str
    lexema: str
    linha: int
    coluna: int


OPERADORES_RELACIONAIS = {
    "maior ou igual a": "MAIOR_IGUAL",
    "menor ou igual a": "MENOR_IGUAL",
    "maior que": "MAIOR_QUE",
    "menor que": "MENOR_QUE",
    "igual a": "IGUAL",
    "diferente de": "DIFERENTE",
}

PALAVRAS_CHAVE = {
    "mostrar": "MOSTRAR",
    "ler": "LER",
    "se": "SE",
    "senão": "SENAO",
    "senao": "SENAO",
    "enquanto": "ENQUANTO",
    "repetir": "REPETIR",
    "vezes": "VEZES",
    "e": "E",
    "ou": "OU",
    "não": "NAO",
    "nao": "NAO",
    "verdadeiro": "VERDADEIRO",
    "falso": "FALSO",
}

PRIMEIRAS_PALAVRAS_DE_OPERADOR = {frase.split()[0] for frase in OPERADORES_RELACIONAIS}

SIMBOLOS = {
    "+": "MAIS",
    "-": "MENOS",
    "*": "MULT",
    "/": "DIV",
    "=": "ATRIB",
    ",": "VIRGULA",
    ":": "DOIS_PONTOS",
    "(": "ABRE_PAR",
    ")": "FECHA_PAR",
}

REGEX_ID = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿ_][A-Za-zÀ-ÖØ-öø-ÿ0-9_]*")
REGEX_NUM = re.compile(r"\d+(?:\.\d+)?")
REGEX_NUM_COM_VIRGULA = re.compile(r"\d+,\d+")
REGEX_ERRO_IGUAL_QUE = re.compile(r"(maior|menor) ou igual que\b")


def _continua_palavra(linha: str, indice: int) -> bool:
    return indice < len(linha) and (linha[indice].isalnum() or linha[indice] == "_")


class _Lexico:
    def __init__(self, codigo: str, arquivo: str):
        self.linhas = codigo.splitlines()
        self.erro = Relator(arquivo, "Léxico")
        self.tokens: List[Token] = []
        self.niveis = [0]

    def executar(self) -> List[Token]:
        for numero, linha in enumerate(self.linhas, start=1):
            if not linha.strip() or linha.lstrip().startswith("#"):
                continue
            recuo = self._recuo(numero, linha)
            self._linha(numero, linha, recuo)
            self._emitir("NOVA_LINHA", "\\n", numero, len(linha) + 1)

        fim = len(self.linhas) + 1
        for _ in self.niveis[1:]:
            self._emitir("DEDENTA", "<DEDENTA>", fim, 1)
        self._emitir("FIM", "<FIM>", fim, 1)
        return self.tokens

    def _emitir(self, tipo: str, lexema: str, linha: int, coluna: int) -> None:
        self.tokens.append(Token(tipo, lexema, linha, coluna))

    def _recuo(self, numero: int, linha: str) -> int:
        prefixo = linha[: len(linha) - len(linha.lstrip())]
        if "\t" in prefixo:
            raise self.erro(
                numero, prefixo.index("\t") + 1, 1,
                "Tabulação não é permitida na indentação.",
                "Use 4 espaços para recuar blocos.",
            )
        recuo = len(prefixo)
        if recuo > self.niveis[-1]:
            self.niveis.append(recuo)
            self._emitir("INDENTA", "<INDENTA>", numero, 1)
            return recuo
        while recuo < self.niveis[-1]:
            self.niveis.pop()
            self._emitir("DEDENTA", "<DEDENTA>", numero, 1)
        if recuo != self.niveis[-1]:
            raise self.erro(
                numero, 1, recuo,
                "Recuo inconsistente com os níveis anteriores.",
                "Alinhe o bloco com um nível de indentação válido.",
            )
        return recuo

    def _linha(self, numero: int, linha: str, pos: int) -> None:
        while pos < len(linha):
            c = linha[pos]
            if c == " ":
                pos += 1
            elif c == "#":
                return
            elif c == "\t":
                raise self.erro(
                    numero, pos + 1, 1,
                    "Caractere de tabulação inesperado.", "Use espaços em vez de Tab.",
                )
            elif c in "\"'":
                pos = self._texto(numero, linha, pos)
            elif c.isdigit():
                pos = self._numero(numero, linha, pos)
            elif c in SIMBOLOS:
                self._emitir(SIMBOLOS[c], c, numero, pos + 1)
                pos += 1
            else:
                pos = self._palavra(numero, linha, pos)

    def _texto(self, numero: int, linha: str, inicio: int) -> int:
        aspas = linha[inicio]
        pos = inicio + 1
        conteudo = []
        while pos < len(linha):
            c = linha[pos]
            if c == "\\" and pos + 1 < len(linha):
                proximo = linha[pos + 1]
                conteudo.append("\n" if proximo == "n" else proximo)
                pos += 2
            elif c == aspas:
                self._emitir("TEXTO", "".join(conteudo), numero, inicio + 1)
                return pos + 1
            else:
                conteudo.append(c)
                pos += 1
        raise self.erro(
            numero, inicio + 1, pos - inicio,
            "Texto não foi fechado antes do fim da linha.",
            f"Adicione {aspas} ao final do texto.",
        )

    def _numero(self, numero: int, linha: str, pos: int) -> int:
        com_virgula = REGEX_NUM_COM_VIRGULA.match(linha, pos)
        if com_virgula:
            lexema = com_virgula.group()
            raise self.erro(
                numero, pos + 1, len(lexema),
                f'Número decimal "{lexema}" escrito com vírgula.',
                f'No código, use ponto decimal: "{lexema.replace(",", ".")}".',
            )
        lexema = REGEX_NUM.match(linha, pos).group()
        self._emitir("NUMERO", lexema, numero, pos + 1)
        return pos + len(lexema)

    def _palavra(self, numero: int, linha: str, pos: int) -> int:
        coluna = pos + 1

        errado = REGEX_ERRO_IGUAL_QUE.match(linha, pos)
        if errado:
            lexema = errado.group()
            raise self.erro(
                numero, coluna, len(lexema),
                f'Operador relacional inválido: "{lexema}".',
                f'Você quis dizer "{errado.group(1)} ou igual a"?',
            )

        for frase, tipo in OPERADORES_RELACIONAIS.items():
            fim = pos + len(frase)
            if linha.startswith(frase, pos) and not _continua_palavra(linha, fim):
                self._emitir(tipo, frase, numero, coluna)
                return fim

        nome = REGEX_ID.match(linha, pos)
        if not nome:
            raise self.erro(numero, coluna, 1, f'Caractere inválido "{linha[pos]}".')
        lexema = nome.group()
        if lexema in PALAVRAS_CHAVE:
            self._emitir(PALAVRAS_CHAVE[lexema], lexema, numero, coluna)
        elif lexema in PRIMEIRAS_PALAVRAS_DE_OPERADOR:
            raise self.erro(
                numero, coluna, len(lexema),
                f'Uso incompleto da palavra reservada "{lexema}".',
                'Operadores válidos: "maior que", "menor que", "maior ou igual a", '
                '"menor ou igual a", "igual a", "diferente de".',
            )
        else:
            self._emitir("IDENTIFICADOR", lexema, numero, coluna)
        return nome.end()


def tokenizar(codigo: str, arquivo: str = "<entrada>") -> List[Token]:
    return _Lexico(codigo, arquivo).executar()
