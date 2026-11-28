
from dataclasses import dataclass
from typing import Optional


# Classe responsável por representar os erros encontrados no código.
# Herda de Exception para permitir o uso do comando raise.
@dataclass
class ErroBeginPy(Exception):
    # Informações sobre a localização e descrição do erro.
    arquivo: str
    linha: int
    coluna: int
    comprimento: int
    mensagem: str

    # Dica opcional para ajudar a identificar ou corrigir o erro.
    dica: Optional[str] = None

    # Fase em que o erro aconteceu. Por padrão, é Semântico.
    fase: str = "Semântico"

    # Formata o erro mostrando o código-fonte e indicando
    # exatamente onde o problema está localizado.
    def formatar(self, codigo_fonte: str) -> str:
        # Cria a primeira linha com o nome do arquivo e a posição do erro.
        partes = [f"Erro em {self.arquivo}, linha {self.linha}, coluna {self.coluna}:"]

        # Separa o código-fonte em linhas.
        linhas = codigo_fonte.splitlines()

        # Verifica se a linha informada existe no código.
        if 1 <= self.linha <= len(linhas):
            # Mostra a linha onde ocorreu o erro.
            partes.append(f"    {linhas[self.linha - 1]}")

            # Desenha os caracteres ^ para indicar a posição do erro.
            partes.append("    " + " " * (self.coluna - 1) + "^" * max(1, self.comprimento))

        # Adiciona a mensagem que explica o erro.
        partes.append(self.mensagem)

        # Adiciona uma dica caso ela tenha sido informada.
        if self.dica:
            partes.append(self.dica)

        # Junta todas as partes em uma única string.
        return "\n".join(partes)

    # Define como o erro será exibido quando convertido para texto.
    def __str__(self) -> str:
        return f"[{self.fase}] {self.arquivo}:{self.linha}:{self.coluna} - {self.mensagem}"


# Classe responsável por facilitar a criação de erros.
# Evita repetir o nome do arquivo e a fase em cada erro gerado.
class Relator:

    # Inicializa o relator recebendo o arquivo e a fase do compilador.
    def __init__(self, arquivo: str, fase: str):
        self.arquivo = arquivo
        self.fase = fase

    # Permite criar um erro informando apenas sua posição e descrição.
    def __call__(
        self, linha: int, coluna: int, comprimento: int, mensagem: str, dica: Optional[str] = None
    ) -> ErroBeginPy:
        # Retorna um novo erro com os dados do arquivo e da fase já preenchidos.
        return ErroBeginPy(self.arquivo, linha, coluna, comprimento, mensagem, dica, self.fase)

    # Cria um erro utilizando a posição de um Token ou nó da árvore sintática.
    def em(self, posicao, mensagem: str, dica: Optional[str] = None, comprimento: int = 1) -> ErroBeginPy:
        # Obtém a linha e a coluna diretamente do objeto recebido.
        return self(posicao.linha, posicao.coluna, comprimento, mensagem, dica)
