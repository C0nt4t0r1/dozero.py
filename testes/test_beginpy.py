import io

import pytest

from beginpy.__main__ import main
from beginpy.erros import ErroBeginPy
from beginpy.execucao import Executor
from beginpy.pipeline import parsear, verificar


def erros_de(codigo: str, analise: str = "ad"):
    return verificar(parsear(codigo, "teste.bpy"), "teste.bpy", analise)


def executar(codigo: str, entradas=(), analise: str = "ad"):
    programa = parsear(codigo, "teste.bpy")
    assert verificar(programa, "teste.bpy", analise) == []
    pendentes = iter(entradas)
    saidas = []
    Executor("teste.bpy", ler_linha=lambda: next(pendentes), escrever=saidas.append).executar(programa)
    return saidas


def erro_ao_parsear(codigo: str) -> ErroBeginPy:
    with pytest.raises(ErroBeginPy) as exc:
        parsear(codigo, "teste.bpy")
    return exc.value


def erro_ao_executar(codigo: str, entradas=()) -> ErroBeginPy:
    with pytest.raises(ErroBeginPy) as exc:
        executar(codigo, entradas)
    return exc.value


def test_media_completa():
    codigo = """
soma = 0
repetir 3 vezes:
    ler nota
    soma = soma + nota
média = soma / 3
se média maior ou igual a 7:
    mostrar "Aprovado", média
senão:
    mostrar "Reprovado", média
"""
    assert executar(codigo, entradas=["8", "7,5", "8.5"]) == ["Aprovado 8"]


def test_senao_se_escolhe_o_ramo_certo():
    codigo = """
nota = 6
se nota maior ou igual a 7:
    mostrar "aprovado"
senão se nota maior ou igual a 5:
    mostrar "recuperação"
senão:
    mostrar "reprovado"
"""
    assert executar(codigo) == ["recuperação"]


def test_precedencia_aritmetica_e_logica():
    codigo = """
res = 2 + 3 * 4
cond = falso ou verdadeiro e verdadeiro
mostrar res, cond, -2 * 3, não falso e falso
"""
    assert executar(codigo) == ["14 verdadeiro -6 falso"]


def test_igual_e_diferente_nao_misturam_tipos():
    assert executar("mostrar 1 igual a verdadeiro, 1 diferente de verdadeiro") == ["falso verdadeiro"]


def test_decimais_nao_mostram_ruido_de_ponto_flutuante():
    assert executar("mostrar 0.1 + 0.2, 10 / 4") == ["0.3 2.5"]


def test_ler_aceita_virgula_e_guarda_o_resto_como_texto():
    codigo = """
ler preco
ler palavra
mostrar preco + 1, palavra
"""
    assert executar(codigo, entradas=["7,5", "inf"]) == ["8.5 inf"]


def test_erro_visualg_igual_aponta_o_sinal_e_ensina_igual_a():
    erro = erro_ao_parsear("\nidade = 18\nse idade = 18:\n    mostrar \"ok\"\n")
    assert (erro.linha, erro.coluna) == (3, 10)
    assert "igual a" in erro.dica


def test_ot_aceita_o_que_ad_recusa_em_bloco_condicional():
    codigo = """
x = 5
se x maior que 10:
    y = 1
mostrar y
"""
    assert erros_de(codigo, "ot") == []
    (erro,) = erros_de(codigo, "ad")
    assert 'só recebe valor dentro do "se"' in erro.mensagem
    assert (erro.linha, erro.coluna) == (5, 9)


def test_sugestao_de_nome_parecido():
    (erro,) = erros_de("temperatura = 25\nmostrar temperatra\n")
    assert 'Você quis dizer "temperatura"? Ela recebeu valor na linha 1.' in erro.dica
    assert (erro.linha, erro.coluna) == (2, 9)


def test_acumulador_sem_valor_inicial_e_recusado():
    (erro,) = erros_de("repetir 2 vezes:\n    total = total + 1\n")
    assert 'A variável "total"' in erro.mensagem
    assert (erro.linha, erro.coluna) == (2, 13)


def test_cada_nome_e_reportado_uma_vez_so():
    assert len(erros_de("mostrar a\nmostrar a\nmostrar b\n")) == 2


def test_formato_da_mensagem_tem_arquivo_linha_coluna_e_marcador():
    codigo = "idade = 20\nse idad maior que 17:\n    mostrar idade\n"
    (erro,) = erros_de(codigo)
    assert erro.formatar(codigo) == (
        "Erro em teste.bpy, linha 2, coluna 4:\n"
        "    se idad maior que 17:\n"
        "       ^^^^\n"
        'A variável "idad" está sendo usada, mas ainda não recebeu nenhum valor.\n'
        'Você quis dizer "idade"? Ela recebeu valor na linha 1.'
    )


@pytest.mark.parametrize("codigo, trecho, linha, coluna", [
    ("x = 7,5\n", "ponto decimal", 1, 5),
    ("x = 1\n\tmostrar x\n", "Tabulação", 2, 1),
    ('mostrar "oi\n', "não foi fechado", 1, 9),
    ("x = 3 @ 2\n", "Caractere inválido", 1, 7),
    ("se x maior ou igual que 3:\n    mostrar x\n", "maior ou igual a", 1, 6),
    ("se x maior 3:\n    mostrar x\n", "incompleto", 1, 6),
    ("se verdadeiro:\n    x = 1\n  y = 2\n", "Recuo inconsistente", 3, 1),
])
def test_erros_lexicos_apontam_a_posicao(codigo, trecho, linha, coluna):
    erro = erro_ao_parsear(codigo)
    assert erro.fase == "Léxico"
    assert trecho in erro.mensagem + (erro.dica or "")
    assert (erro.linha, erro.coluna) == (linha, coluna)


@pytest.mark.parametrize("codigo, linha, coluna", [
    ("se x maior que 3\n    mostrar x\n", 1, 17),
    ("mostrar (1 + 2\n", 1, 15),
    ("x = 1\n    y = 2\n", 2, 1),
    ("repetir 3:\n    mostrar 1\n", 1, 10),
    ("se verdadeiro:\nmostrar 1\n", 2, 1),
    ("mostrar 1 menor que 2 menor que 3\n", 1, 23),
])
def test_erros_sintaticos_apontam_a_posicao(codigo, linha, coluna):
    erro = erro_ao_parsear(codigo)
    assert erro.fase == "Sintático"
    assert (erro.linha, erro.coluna) == (linha, coluna)


def test_divisao_por_zero():
    erro = erro_ao_executar("x = 10 / 0\nmostrar x\n")
    assert "Divisão por zero" in erro.mensagem
    assert (erro.linha, erro.coluna) == (1, 8)


@pytest.mark.parametrize("codigo, trecho", [
    ('mostrar "a" * 2\n', 'Operação "*" inválida entre texto e número'),
    ("mostrar 1 + verdadeiro\n", 'Operação "+" inválida entre número e lógico'),
    ('mostrar "a" maior que 1\n', "comparar texto com número"),
    ("mostrar -verdadeiro\n", 'O operador "-" exige um número'),
    ("mostrar não 1\n", 'O operador "não" exige um valor lógico'),
    ("se 1:\n    mostrar 1\n", "esperava um valor lógico"),
    ("repetir -1 vezes:\n    mostrar 1\n", "inteiro não negativo"),
    ("repetir 2.5 vezes:\n    mostrar 1\n", "inteiro não negativo"),
    ('repetir "a" vezes:\n    mostrar 1\n', "exige um número"),
])
def test_erros_de_tipo_so_aparecem_na_execucao(codigo, trecho):
    erro = erro_ao_executar(codigo)
    assert erro.fase == "Execução"
    assert trecho in erro.mensagem


@pytest.mark.parametrize("digitado, esperado", [
    ("7,5", "8.5"), ("7.5", "8.5"), (".5", "1.5"), ("5.", "6"), ("-2", "-1"),
])
def test_ler_converte_decimais_finitos(digitado, esperado):
    assert executar("ler x\nmostrar x + 1\n", entradas=[digitado]) == [esperado]


@pytest.mark.parametrize("digitado", ["inf", "nan", "1e3", "1_0", "abc", ""])
def test_ler_mantem_como_texto_o_que_nao_e_decimal_simples(digitado):
    erro = erro_ao_executar("ler x\nmostrar x + 1\n", entradas=[digitado])
    assert "inválida entre texto e número" in erro.mensagem


def test_linha_em_branco_com_tabulacao_e_ignorada():
    assert executar("x = 1\n\t\n  \t\n\t# comentário\nmostrar x\n") == ["1"]


def test_limite_de_iteracoes_do_enquanto():
    assert "100.000 iterações" in erro_ao_executar("enquanto verdadeiro:\n    x = 1\n").mensagem
    codigo = "n = 0\nenquanto n menor que 100000:\n    n = n + 1\nmostrar n\n"
    assert executar(codigo) == ["100000"]


def test_laco_infinito_e_interrompido_com_erro():
    erro = erro_ao_executar("enquanto verdadeiro:\n    x = 1\n")
    assert "Limite" in erro.mensagem and erro.linha == 1


def test_ot_deixa_passar_uso_sem_valor_e_a_execucao_acusa():
    codigo = "se falso:\n    y = 1\nmostrar y\n"
    assert erros_de(codigo, "ot") == []
    assert 'foi acessada sem valor' in erro_ao_executar_sem_verificar(codigo).mensagem


def erro_ao_executar_sem_verificar(codigo: str) -> ErroBeginPy:
    with pytest.raises(ErroBeginPy) as exc:
        Executor("teste.bpy", escrever=lambda _: None).executar(parsear(codigo, "teste.bpy"))
    return exc.value


def test_linha_de_comando_executa_arquivo_com_bom_e_crlf(tmp_path, capsys):
    arquivo = tmp_path / "ola.bpy"
    arquivo.write_bytes('﻿mostrar "olá"\r\n'.encode("utf-8"))
    assert main([str(arquivo)]) == 0
    assert capsys.readouterr().out == "olá\n"


def test_linha_de_comando_recusa_programa_com_erro_semantico(tmp_path, capsys):
    arquivo = tmp_path / "idade.bpy"
    arquivo.write_text("idade = 20\nse idad maior que 17:\n    mostrar idade\n", encoding="utf-8")
    assert main([str(arquivo)]) == 1
    saida = capsys.readouterr()
    assert saida.out == ""
    assert "Erro em idade.bpy, linha 2, coluna 4:" in saida.err


def test_linha_de_comando_imprime_a_arvore(tmp_path, capsys):
    arquivo = tmp_path / "a.bpy"
    arquivo.write_text("x = 1 + 2\n", encoding="utf-8")
    assert main([str(arquivo), "--arvore"]) == 0
    assert capsys.readouterr().out.splitlines()[:5] == [
        "Programa",
        "  Atribuicao(x) (L1:C1)",
        "    Binaria(+)",
        "      Numero(1.0)",
        "      Numero(2.0)",
    ]


def test_linha_de_comando_avisa_arquivo_inexistente(tmp_path, capsys):
    assert main([str(tmp_path / "nao_existe.bpy")]) == 1
    assert "não encontrado" in capsys.readouterr().err


def test_linha_de_comando_com_analise_ot_deixa_a_execucao_acusar(tmp_path, capsys):
    arquivo = tmp_path / "ot.bpy"
    arquivo.write_text("se falso:\n    y = 1\nmostrar y\n", encoding="utf-8")
    assert main([str(arquivo), "--analise", "ad"]) == 1
    assert main([str(arquivo), "--analise", "ot"]) == 1
    assert "foi acessada sem valor" in capsys.readouterr().err


def test_linha_de_comando_avisa_quando_a_entrada_acaba(tmp_path, capsys, monkeypatch):
    arquivo = tmp_path / "le.bpy"
    arquivo.write_text("ler x\n", encoding="utf-8")
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    assert main([str(arquivo)]) == 1
    assert "entrada terminou" in capsys.readouterr().err
