import pytest

from avaliacao.rodar import CATEGORIAS, PROGRAMAS, avaliar_programa

# categoria -> (OT recusa, AD recusa), conforme o plano de avaliação do artigo
ESPERADO = {
    "C1": (True, True),
    "C2": (True, True),
    "C3": (True, True),
    "C4": (False, True),
    "C5": (False, False),
    "C6": (True, True),
    "C7": (False, False),
    "C8": (False, True),
}

PROGRAMAS_DE_AVALIACAO = sorted(PROGRAMAS.glob("C*/*.bpy"))


def test_sao_41_programas_em_oito_categorias():
    assert len(PROGRAMAS_DE_AVALIACAO) == 41
    assert {p.parent.name for p in PROGRAMAS_DE_AVALIACAO} == set(CATEGORIAS)


@pytest.mark.parametrize("programa", PROGRAMAS_DE_AVALIACAO, ids=lambda p: p.name)
def test_cada_programa_tem_o_resultado_previsto_para_a_sua_categoria(programa):
    erros_ot, erros_ad = avaliar_programa(programa)
    assert (bool(erros_ot), bool(erros_ad)) == ESPERADO[programa.parent.name]


def test_c1_todas_as_recusas_trazem_sugestao_de_nome():
    for programa in sorted((PROGRAMAS / "C1").glob("*.bpy")):
        _, erros_ad = avaliar_programa(programa)
        assert any("Você quis dizer" in (e.dica or "") for e in erros_ad), programa.name
