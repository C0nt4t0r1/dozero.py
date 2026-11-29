"""Testes complementares do executor e da linha de comando do Begin.py."""

import io
from pathlib import Path

import pytest

from beginpy.__main__ import main
from beginpy.erros import ErroBeginPy
from beginpy.execucao import Executor
from beginpy.pipeline import parsear, verificar

EXEMPLOS = Path(__file__).resolve().parent.parent / "exemplos"


def executar(codigo: str, entradas=()):
    programa = parsear(codigo, "teste.bpy")
    assert verificar(programa, "teste.bpy") == []
    pendentes = iter(entradas)
    saidas = []
    Executor("teste.bpy", ler_linha=lambda: next(pendentes), escrever=saidas.append).executar(programa)
    return saidas


def erro_ao_executar(codigo: str, entradas=()) -> ErroBeginPy:
    with pytest.raises(ErroBeginPy) as exc:
        executar(codigo, entradas)
    return exc.value


# --- Executor -----------------------------------------------------------------


def test_e_nao_avalia_o_lado_direito_quando_o_esquerdo_e_falso():
    # Se o "e" avaliasse os dois lados, a divisão por zero geraria erro.
    codigo = 'x = 0\nse x diferente de 0 e 10 / x maior que 1:\n    mostrar "sim"\nsenão:\n    mostrar "não"\n'
    assert executar(codigo) == ["não"]


def test_ou_nao_avalia_o_lado_direito_quando_o_esquerdo_e_verdadeiro():
    codigo = 'x = 0\nse x igual a 0 ou 10 / x maior que 1:\n    mostrar "sim"\n'
    assert executar(codigo) == ["sim"]


@pytest.mark.parametrize("codigo, esperado", [
    ('se 1 igual a "1":\n    mostrar "igual"\nsenão:\n    mostrar "diferente"\n', ["diferente"]),
    ('se 1 diferente de "1":\n    mostrar "diferente"\n', ["diferente"]),
    ('se "a" igual a "a":\n    mostrar "igual"\n', ["igual"]),
])
def test_igualdade_entre_tipos_diferentes_nao_gera_erro(codigo, esperado):
    assert executar(codigo) == esperado


def test_repetir_zero_vezes_nao_executa_o_bloco():
    assert executar('repetir 0 vezes:\n    mostrar "nunca"\nmostrar "fim"\n') == ["fim"]


@pytest.mark.parametrize("codigo, trecho", [
    ('x = "a"\nse x:\n    mostrar 1\n', "valor lógico"),
    ('x = "a"\ny = -x\n', 'operador "-" exige um número'),
    ("x = 5\nse não x:\n    mostrar 1\n", 'operador "não" exige um valor lógico'),
    ('x = "a" + 1\n', 'Operação "+" inválida'),
    ('se "a" maior que 1:\n    mostrar 1\n', "Não é possível comparar"),
])
def test_erros_de_tipo_em_tempo_de_execucao(codigo, trecho):
    erro = erro_ao_executar(codigo)
    assert trecho in erro.mensagem


def test_erro_de_execucao_informa_a_linha_correta():
    erro = erro_ao_executar('mostrar "ok"\nx = 0\ny = 10 / x\n')
    assert erro.linha == 3


# --- Linha de comando ----------------------------------------------------------


def test_exemplo_tabuada_executa_pela_linha_de_comando(monkeypatch, capsys):
    monkeypatch.setattr("sys.stdin", io.StringIO("3\n"))
    assert main([str(EXEMPLOS / "tabuada.bpy")]) == 0
    saida = capsys.readouterr().out
    assert "3 x 1 = 3" in saida and "3 x 10 = 30" in saida


def test_exemplo_com_erro_semantico_retorna_codigo_1(capsys):
    assert main([str(EXEMPLOS / "erro_semantico.bpy")]) == 1
    assert "linha 2" in capsys.readouterr().err


def test_entrada_que_termina_antes_do_ler_mostra_mensagem_amigavel(tmp_path, monkeypatch, capsys):
    arquivo = tmp_path / "ler.bpy"
    arquivo.write_text("ler x\nmostrar x\n", encoding="utf-8")
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    assert main([str(arquivo)]) == 1
    assert "A entrada terminou" in capsys.readouterr().err


def test_analise_invalida_e_recusada():
    with pytest.raises(SystemExit) as exc:
        main(["qualquer.bpy", "--analise", "xyz"])
    assert exc.value.code == 2


def test_caminho_que_e_pasta_e_recusado(tmp_path, capsys):
    assert main([str(tmp_path)]) == 1
    assert "não é um arquivo" in capsys.readouterr().err


def test_arquivo_fora_de_utf8_mostra_mensagem_amigavel(tmp_path, capsys):
    arquivo = tmp_path / "latin1.bpy"
    arquivo.write_bytes('mostrar "ação"\n'.encode("latin-1"))
    assert main([str(arquivo)]) == 1
    assert "UTF-8" in capsys.readouterr().err
