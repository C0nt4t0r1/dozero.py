import operator
import re
from typing import Any, Callable, Dict, List

from .arvore import (
    NoAST, Programa, Mostrar, Ler, Atribuicao, Se, Enquanto, Repetir,
    Binaria, Unaria, Numero, Texto, Logico, Nome
)
from .erros import Relator

LIMITE_ITERACOES = 100_000
CASAS_DECIMAIS_EXIBIDAS = 10

REGEX_NUMERO_DIGITADO = re.compile(r"[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)")

# Valores em tempo de execução: float (número), str (texto) e bool (lógico).
NOMES_DE_TIPO = {float: "número", str: "texto", bool: "lógico"}

OPERACOES_ARITMETICAS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.truediv,
}
COMPARACOES_DE_ORDEM = {
    "maior que": operator.gt,
    "menor que": operator.lt,
    "maior ou igual a": operator.ge,
    "menor ou igual a": operator.le,
}
OPERACOES = {**OPERACOES_ARITMETICAS, **COMPARACOES_DE_ORDEM}


def formatar_valor(valor: Any) -> str:
    if isinstance(valor, bool):
        return "verdadeiro" if valor else "falso"
    if isinstance(valor, float):
        valor = round(valor, CASAS_DECIMAIS_EXIBIDAS)
        return str(int(valor)) if valor.is_integer() else str(valor)
    return valor


class Executor:
    def __init__(
        self,
        arquivo: str = "<entrada>",
        ler_linha: Callable[[], str] = input,
        escrever: Callable[[str], None] = print,
    ):
        self.erro = Relator(arquivo, "Execução")
        self.ler_linha = ler_linha
        self.escrever = escrever
        self.memoria: Dict[str, Any] = {}

    def executar(self, programa: Programa) -> None:
        self._bloco(programa.comandos)

    def _bloco(self, comandos: List[NoAST]) -> None:
        for cmd in comandos:
            self._comando(cmd)

    def _comando(self, cmd: NoAST) -> None:
        if isinstance(cmd, Mostrar):
            self.escrever(" ".join(formatar_valor(self._avaliar(e)) for e in cmd.expressoes))

        elif isinstance(cmd, Ler):
            digitado = self.ler_linha().strip()
            numero = REGEX_NUMERO_DIGITADO.fullmatch(digitado)
            self.memoria[cmd.identificador] = float(digitado.replace(",", ".")) if numero else digitado

        elif isinstance(cmd, Atribuicao):
            self.memoria[cmd.identificador] = self._avaliar(cmd.expressao)

        elif isinstance(cmd, Se):
            self._bloco(cmd.bloco_entao if self._logico(cmd.condicao) else cmd.senao)

        elif isinstance(cmd, Enquanto):
            repeticoes = 0
            while self._logico(cmd.condicao):
                if repeticoes == LIMITE_ITERACOES:
                    raise self.erro.em(
                        cmd,
                        f"Limite de {LIMITE_ITERACOES:_} iterações atingido no laço 'enquanto'.".replace("_", "."),
                        "Verifique se a condição do laço eventualmente se torna falsa.",
                        len("enquanto"),
                    )
                repeticoes += 1
                self._bloco(cmd.bloco)

        elif isinstance(cmd, Repetir):
            quantidade = self._avaliar(cmd.quantidade)
            if not isinstance(quantidade, float):
                raise self.erro.em(
                    cmd.quantidade,
                    f'O comando "repetir" exige um número, mas recebeu {NOMES_DE_TIPO[type(quantidade)]}.',
                )
            if quantidade < 0 or not quantidade.is_integer():
                raise self.erro.em(
                    cmd.quantidade,
                    "A quantidade de repetições deve ser um número inteiro não negativo "
                    f"(recebeu {formatar_valor(quantidade)}).",
                )
            for _ in range(int(quantidade)):
                self._bloco(cmd.bloco)

    def _logico(self, no: NoAST) -> bool:
        valor = self._avaliar(no)
        if not isinstance(valor, bool):
            raise self.erro.em(
                no,
                "A condição esperava um valor lógico (verdadeiro/falso), "
                f"mas recebeu {NOMES_DE_TIPO[type(valor)]}.",
            )
        return valor

    def _avaliar(self, no: NoAST) -> Any:
        if isinstance(no, (Numero, Texto, Logico)):
            return no.valor
        if isinstance(no, Nome):
            if no.identificador not in self.memoria:
                raise self.erro.em(
                    no,
                    f'A variável "{no.identificador}" foi acessada sem valor em tempo de execução.',
                    comprimento=len(no.identificador),
                )
            return self.memoria[no.identificador]
        if isinstance(no, Unaria):
            return self._unaria(no)
        return self._binaria(no)

    def _unaria(self, no: Unaria) -> Any:
        valor = self._avaliar(no.operando)
        if no.operador == "não":
            exigido, tipo_exigido = "um valor lógico", bool
        else:
            exigido, tipo_exigido = "um número", float
        if type(valor) is not tipo_exigido:
            raise self.erro.em(
                no,
                f'O operador "{no.operador}" exige {exigido}, mas recebeu {NOMES_DE_TIPO[type(valor)]}.',
                comprimento=len(no.operador),
            )
        return not valor if no.operador == "não" else -valor

    def _binaria(self, no: Binaria) -> Any:
        operador = no.operador
        if operador in ("e", "ou"):
            esquerda = self._logico(no.esquerda)
            if operador == "e":
                return esquerda and self._logico(no.direita)
            return esquerda or self._logico(no.direita)

        esquerda = self._avaliar(no.esquerda)
        direita = self._avaliar(no.direita)

        if operador == "igual a":
            return type(esquerda) is type(direita) and esquerda == direita
        if operador == "diferente de":
            return not (type(esquerda) is type(direita) and esquerda == direita)

        if type(esquerda) is not float or type(direita) is not float:
            tipo_esquerda, tipo_direita = NOMES_DE_TIPO[type(esquerda)], NOMES_DE_TIPO[type(direita)]
            if operador in OPERACOES_ARITMETICAS:
                raise self.erro.em(
                    no, f'Operação "{operador}" inválida entre {tipo_esquerda} e {tipo_direita}.',
                    "Operações aritméticas só aceitam números.", len(operador),
                )
            raise self.erro.em(
                no, f'Não é possível comparar {tipo_esquerda} com {tipo_direita} usando "{operador}".',
                comprimento=len(operador),
            )
        if operador == "/" and direita == 0:
            raise self.erro.em(no, "Divisão por zero não é permitida.")
        return OPERACOES[operador](esquerda, direita)
