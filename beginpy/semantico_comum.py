
from typing import Dict, List, Optional, Tuple

from .arvore import NoAST, nomes_em
from .erros import ErroBeginPy, Relator

# Distância máxima para sugerir um nome de variável parecido.
LIMITE_DISTANCIA_SUGESTAO = 2


# Calcula a diferença entre dois nomes de palavras.
def distancia_levenshtein(a: str, b: str) -> int:
    a, b = a.lower(), b.lower()
    linha = list(range(len(b) + 1))

    # Compara os caracteres para calcular a distância entre os nomes.
    for i, ca in enumerate(a, start=1):
        anterior, linha[0] = linha[0], i
        for j, cb in enumerate(b, start=1):
            anterior, linha[j] = linha[j], min(linha[j] + 1, linha[j - 1] + 1, anterior + (ca != cb))

    return linha[-1]


# Procura uma variável declarada com nome parecido ao nome errado.
def sugerir_variavel(nome_errado: str, declaradas: Dict[str, int]) -> Optional[str]:
    """Mensagem com o nome mais próximo; em empate de distância, vence a declarada mais tarde."""
    candidatos: List[Tuple[int, int, str]] = [
        (distancia_levenshtein(nome_errado, nome), -linha, nome) for nome, linha in declaradas.items()
    ]

    # Mantém apenas sugestões dentro do limite de distância.
    candidatos = [c for c in candidatos if c[0] <= LIMITE_DISTANCIA_SUGESTAO]

    if not candidatos:
        return None

    # Escolhe a melhor sugestão e informa a linha onde foi declarada.
    _, linha_negativa, nome = min(candidatos)
    return f'Você quis dizer "{nome}"? Ela recebeu valor na linha {-linha_negativa}.'


# Classe responsável por analisar o uso de variáveis no código.
class AnalisadorSemantico:
    """Registro de erros de uso de nome, comum às duas análises (OT e AD)."""

    def __init__(self, arquivo: str = "<entrada>"):
        self.erro = Relator(arquivo, "Semântico")
        self.erros: List[ErroBeginPy] = []
        self._reportados = set()

    # Verifica se as variáveis utilizadas já foram definidas.
    def _usar(self, expressao: NoAST, definidas: Dict[str, int]) -> None:
        for nome in nomes_em(expressao):
            identificador = nome.identificador

            # Evita erros para variáveis já definidas ou já reportadas.
            if identificador in definidas or identificador in self._reportados:
                continue

            self._reportados.add(identificador)
            mensagem, dica = self._explicar(identificador, definidas)

            # Registra o erro com sua localização no código.
            self.erros.append(self.erro(nome.linha, nome.coluna, len(identificador), mensagem, dica))

    # Cria a mensagem de erro e uma possível sugestão de variável.
    def _explicar(self, identificador: str, definidas: Dict[str, int]) -> Tuple[str, Optional[str]]:
        return (
            f'A variável "{identificador}" está sendo usada, mas ainda não recebeu nenhum valor.',
            sugerir_variavel(identificador, definidas),
        )
