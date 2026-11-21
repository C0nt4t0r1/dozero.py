from dataclasses import dataclass, field
from typing import Iterator, List


@dataclass
class NoAST:
    linha: int
    coluna: int


@dataclass
class Numero(NoAST):
    valor: float


@dataclass
class Texto(NoAST):
    valor: str


@dataclass
class Logico(NoAST):
    valor: bool


@dataclass
class Nome(NoAST):
    identificador: str


@dataclass
class Unaria(NoAST):
    operador: str
    operando: NoAST


@dataclass
class Binaria(NoAST):
    esquerda: NoAST
    # Texto canônico do operador ("+", "igual a", "e", "ou"); o executor decide por ele.
    operador: str
    direita: NoAST


@dataclass
class Mostrar(NoAST):
    expressoes: List[NoAST]


@dataclass
class Ler(NoAST):
    identificador: str


@dataclass
class Atribuicao(NoAST):
    identificador: str
    expressao: NoAST


@dataclass
class Se(NoAST):
    condicao: NoAST
    bloco_entao: List[NoAST]
    # "senão se" é uma lista com um único Se; sem senão, a lista é vazia.
    senao: List[NoAST] = field(default_factory=list)


@dataclass
class Enquanto(NoAST):
    condicao: NoAST
    bloco: List[NoAST]


@dataclass
class Repetir(NoAST):
    quantidade: NoAST
    bloco: List[NoAST]


@dataclass
class Programa(NoAST):
    comandos: List[NoAST]


def expressoes_de(comando: NoAST) -> List[NoAST]:
    """Expressões que o comando avalia antes de executar seus blocos."""
    if isinstance(comando, Mostrar):
        return comando.expressoes
    if isinstance(comando, Atribuicao):
        return [comando.expressao]
    if isinstance(comando, (Se, Enquanto)):
        return [comando.condicao]
    if isinstance(comando, Repetir):
        return [comando.quantidade]
    return []


def nomes_em(expressao: NoAST) -> Iterator[Nome]:
    """Nomes usados na expressão, na ordem em que são avaliados."""
    if isinstance(expressao, Nome):
        yield expressao
    elif isinstance(expressao, Binaria):
        yield from nomes_em(expressao.esquerda)
        yield from nomes_em(expressao.direita)
    elif isinstance(expressao, Unaria):
        yield from nomes_em(expressao.operando)


def imprimir_arvore(no: NoAST, nivel: int = 0) -> str:
    ind = "  " * nivel
    pos = f"(L{no.linha}:C{no.coluna})"

    def filhos(lista: List[NoAST], profundidade: int) -> List[str]:
        return [imprimir_arvore(f, nivel + profundidade) for f in lista]

    def secao(titulo: str, lista: List[NoAST]) -> List[str]:
        return [f"{ind}  {titulo}:"] + filhos(lista, 2)

    if isinstance(no, Programa):
        linhas = [f"{ind}Programa"] + filhos(no.comandos, 1)
    elif isinstance(no, Mostrar):
        linhas = [f"{ind}Mostrar {pos}"] + filhos(no.expressoes, 1)
    elif isinstance(no, Ler):
        linhas = [f"{ind}Ler({no.identificador}) {pos}"]
    elif isinstance(no, Atribuicao):
        linhas = [f"{ind}Atribuicao({no.identificador}) {pos}"] + filhos([no.expressao], 1)
    elif isinstance(no, Se):
        linhas = [f"{ind}Se {pos}"] + secao("Condicao", [no.condicao]) + secao("Entao", no.bloco_entao)
        if no.senao:
            linhas += secao("Senao", no.senao)
    elif isinstance(no, Enquanto):
        linhas = [f"{ind}Enquanto {pos}"] + secao("Condicao", [no.condicao]) + secao("Bloco", no.bloco)
    elif isinstance(no, Repetir):
        linhas = [f"{ind}Repetir {pos}"] + secao("Quantidade", [no.quantidade]) + secao("Bloco", no.bloco)
    elif isinstance(no, Binaria):
        linhas = [f"{ind}Binaria({no.operador})"] + filhos([no.esquerda, no.direita], 1)
    elif isinstance(no, Unaria):
        linhas = [f"{ind}Unaria({no.operador})"] + filhos([no.operando], 1)
    elif isinstance(no, Numero):
        linhas = [f"{ind}Numero({no.valor})"]
    elif isinstance(no, Texto):
        linhas = [f'{ind}Texto("{no.valor}")']
    elif isinstance(no, Logico):
        linhas = [f"{ind}Logico({no.valor})"]
    else:
        linhas = [f"{ind}Nome({no.identificador})"]
    return "\n".join(linhas)
