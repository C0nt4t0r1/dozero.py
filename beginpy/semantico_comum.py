from typing import Dict, List, Optional, Tuple

from .arvore import NoAST, nomes_em
from .erros import ErroBeginPy, Relator

LIMITE_DISTANCIA_SUGESTAO = 2


def distancia_levenshtein(a: str, b: str) -> int:
    a, b = a.lower(), b.lower()
    linha = list(range(len(b) + 1))
    for i, ca in enumerate(a, start=1):
        anterior, linha[0] = linha[0], i
        for j, cb in enumerate(b, start=1):
            anterior, linha[j] = linha[j], min(linha[j] + 1, linha[j - 1] + 1, anterior + (ca != cb))
    return linha[-1]


def sugerir_variavel(nome_errado: str, declaradas: Dict[str, int]) -> Optional[str]:
    """Mensagem com o nome mais próximo; em empate de distância, vence a declarada mais tarde."""
    candidatos: List[Tuple[int, int, str]] = [
        (distancia_levenshtein(nome_errado, nome), -linha, nome) for nome, linha in declaradas.items()
    ]
    candidatos = [c for c in candidatos if c[0] <= LIMITE_DISTANCIA_SUGESTAO]
    if not candidatos:
        return None
    _, linha_negativa, nome = min(candidatos)
    return f'Você quis dizer "{nome}"? Ela recebeu valor na linha {-linha_negativa}.'


class AnalisadorSemantico:
    """Registro de erros de uso de nome, comum às duas análises (OT e AD)."""

    def __init__(self, arquivo: str = "<entrada>"):
        self.erro = Relator(arquivo, "Semântico")
        self.erros: List[ErroBeginPy] = []
        self._reportados = set()

    def _usar(self, expressao: NoAST, definidas: Dict[str, int]) -> None:
        for nome in nomes_em(expressao):
            identificador = nome.identificador
            if identificador in definidas or identificador in self._reportados:
                continue
            self._reportados.add(identificador)
            mensagem, dica = self._explicar(identificador, definidas)
            self.erros.append(self.erro(nome.linha, nome.coluna, len(identificador), mensagem, dica))

    def _explicar(self, identificador: str, definidas: Dict[str, int]) -> Tuple[str, Optional[str]]:
        return (
            f'A variável "{identificador}" está sendo usada, mas ainda não recebeu nenhum valor.',
            sugerir_variavel(identificador, definidas),
        )
