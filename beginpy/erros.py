from dataclasses import dataclass
from typing import Optional


@dataclass
class ErroBeginPy(Exception):
    arquivo: str
    linha: int
    coluna: int
    comprimento: int
    mensagem: str
    dica: Optional[str] = None
    fase: str = "Semântico"

    def formatar(self, codigo_fonte: str) -> str:
        partes = [f"Erro em {self.arquivo}, linha {self.linha}, coluna {self.coluna}:"]
        linhas = codigo_fonte.splitlines()
        if 1 <= self.linha <= len(linhas):
            partes.append(f"    {linhas[self.linha - 1]}")
            partes.append("    " + " " * (self.coluna - 1) + "^" * max(1, self.comprimento))
        partes.append(self.mensagem)
        if self.dica:
            partes.append(self.dica)
        return "\n".join(partes)

    def __str__(self) -> str:
        return f"[{self.fase}] {self.arquivo}:{self.linha}:{self.coluna} - {self.mensagem}"


class Relator:
    """Cria os erros de uma fase para um arquivo, sem repetir arquivo e fase em cada raise."""

    def __init__(self, arquivo: str, fase: str):
        self.arquivo = arquivo
        self.fase = fase

    def __call__(
        self, linha: int, coluna: int, comprimento: int, mensagem: str, dica: Optional[str] = None
    ) -> ErroBeginPy:
        return ErroBeginPy(self.arquivo, linha, coluna, comprimento, mensagem, dica, self.fase)

    def em(self, posicao, mensagem: str, dica: Optional[str] = None, comprimento: int = 1) -> ErroBeginPy:
        """`posicao` é qualquer objeto com linha e coluna: Token ou nó da árvore."""
        return self(posicao.linha, posicao.coluna, comprimento, mensagem, dica)
