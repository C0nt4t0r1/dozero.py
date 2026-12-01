"""Testes da opção --verificar, do Ctrl+C e da execução com `python -m beginpy`."""

import os
import subprocess
import sys
from pathlib import Path

import pytest

import beginpy.__main__ as cli
from beginpy.__main__ import main

RAIZ = Path(__file__).resolve().parent.parent


def escrever(tmp_path: Path, codigo: str, nome: str = "programa.bpy") -> str:
    arquivo = tmp_path / nome
    arquivo.write_text(codigo, encoding="utf-8")
    return str(arquivo)


# --- --verificar -----------------------------------------------------------


def test_verificar_nao_executa_o_programa(tmp_path, capsys):
    arquivo = escrever(tmp_path, 'mostrar "isto nao deve aparecer"\n')
    assert main([arquivo, "--verificar"]) == 0
    saida = capsys.readouterr()
    assert saida.out == "Nenhum erro encontrado.\n"
    assert saida.err == ""


def test_verificar_nao_pede_entrada_ao_usuario(tmp_path, capsys):
    # Se o programa fosse executado, "ler" falharia: não há teclado nos testes.
    arquivo = escrever(tmp_path, "ler x\nmostrar x\n")
    assert main([arquivo, "--verificar"]) == 0
    assert capsys.readouterr().out == "Nenhum erro encontrado.\n"


def test_verificar_nao_detecta_erros_que_so_aparecem_na_execucao(tmp_path, capsys):
    # Divisão por zero só é percebida com os valores reais, então --verificar aceita.
    arquivo = escrever(tmp_path, "x = 10 / 0\n")
    assert main([arquivo, "--verificar"]) == 0
    assert capsys.readouterr().err == ""
    assert main([arquivo]) == 1
    assert "Divisão por zero" in capsys.readouterr().err


def test_verificar_acusa_erro_semantico(tmp_path, capsys):
    arquivo = escrever(tmp_path, "idade = 20\nse idad maior que 17:\n    mostrar idade\n", "idade.bpy")
    assert main([arquivo, "--verificar"]) == 1
    saida = capsys.readouterr()
    assert "Nenhum erro encontrado" not in saida.out
    assert "Erro em idade.bpy, linha 2, coluna 4:" in saida.err


def test_verificar_acusa_erro_de_sintaxe(tmp_path, capsys):
    arquivo = escrever(tmp_path, "x =\n")
    assert main([arquivo, "--verificar"]) == 1
    saida = capsys.readouterr()
    assert saida.out == ""
    assert "Erro em programa.bpy" in saida.err


def test_verificar_funciona_com_arvore_e_analise_ot(tmp_path, capsys):
    arquivo = escrever(tmp_path, "x = 1 + 2\n")
    assert main([arquivo, "--verificar", "--arvore", "--analise", "ot"]) == 0
    linhas = capsys.readouterr().out.splitlines()
    assert linhas[0] == "Programa"
    assert linhas[-1] == "Nenhum erro encontrado."


# --- Ctrl+C ----------------------------------------------------------------


def test_ctrl_c_encerra_sem_traceback(tmp_path, capsys, monkeypatch):
    class ExecutorInterrompido:
        def __init__(self, *args, **kwargs):
            pass

        def executar(self, programa):
            raise KeyboardInterrupt

    monkeypatch.setattr(cli, "Executor", ExecutorInterrompido)
    arquivo = escrever(tmp_path, 'mostrar "oi"\n')
    assert main([arquivo]) == 130
    saida = capsys.readouterr()
    assert "interrompida" in saida.err
    assert "Traceback" not in saida.err


# --- python -m beginpy -----------------------------------------------------


def rodar_modulo(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "beginpy", *args],
        cwd=RAIZ,
        capture_output=True,
        text=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONUTF8": "1"},
        timeout=30,
    )


def test_modulo_executa_programa_pela_linha_de_comando(tmp_path):
    arquivo = escrever(tmp_path, 'mostrar "olá", 2 + 3\n')
    resultado = rodar_modulo(arquivo)
    assert resultado.returncode == 0
    assert resultado.stdout.strip() == "olá 5"
    assert resultado.stderr == ""


def test_modulo_devolve_codigo_1_quando_ha_erro(tmp_path):
    arquivo = escrever(tmp_path, "mostrar x\n")
    resultado = rodar_modulo(arquivo)
    assert resultado.returncode == 1
    assert "Erro em programa.bpy" in resultado.stderr


def test_modulo_aceita_verificar(tmp_path):
    arquivo = escrever(tmp_path, 'mostrar "oi"\n')
    resultado = rodar_modulo(arquivo, "--verificar")
    assert resultado.returncode == 0
    assert resultado.stdout.strip() == "Nenhum erro encontrado."


@pytest.mark.parametrize("exemplo", sorted((RAIZ / "exemplos").glob("*.bpy")), ids=lambda p: p.name)
def test_verificar_nos_exemplos_do_projeto(exemplo, capsys):
    esperado = 1 if exemplo.name == "erro_semantico.bpy" else 0
    assert main([str(exemplo), "--verificar"]) == esperado
