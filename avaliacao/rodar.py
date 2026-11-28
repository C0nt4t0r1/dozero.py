from pathlib import Path
from typing import List, Tuple

from beginpy.erros import ErroBeginPy
from beginpy.pipeline import ler_fonte, parsear, verificar

# Pasta que contém os programas usados na avaliação.
PROGRAMAS = Path(__file__).parent / "programas"

# Categorias de programas avaliados, de C1 até C8.
CATEGORIAS = ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8"]


# Analisa um programa nas duas abordagens semânticas:
# Ordem do Texto (OT) e Atribuição Definida (AD).
# Retorna os erros encontrados em cada análise.
def avaliar_programa(caminho: Path) -> Tuple[List[ErroBeginPy], List[ErroBeginPy]]:
    programa = parsear(ler_fonte(caminho), caminho.name)
    return verificar(programa, caminho.name, "ot"), verificar(programa, caminho.name, "ad")


# Executa a avaliação comparativa dos programas.
# Para cada categoria, conta quantos programas foram recusados
# por cada análise e quantas sugestões de nome a análise AD gerou.
def main() -> None:
    print(f"{'Cat':<4} | {'Total':<5} | {'OT Recusou':<10} | {'AD Recusou':<10} | {'Sugestões C1':<12}")
    print("-" * 55)

    for categoria in CATEGORIAS:
        # Busca todos os arquivos .bpy da categoria atual.
        arquivos = sorted((PROGRAMAS / categoria).glob("*.bpy"))
        resultados = [avaliar_programa(arquivo) for arquivo in arquivos]

        # Conta quantos programas foram recusados pela análise OT.
        recusados_ot = sum(1 for erros_ot, _ in resultados if erros_ot)

        # Conta quantos programas foram recusados pela análise AD.
        recusados_ad = sum(1 for _, erros_ad in resultados if erros_ad)

        # Conta quantos programas da categoria C1 receberam sugestão de nome.
        com_sugestao = sum(
            1 for _, erros_ad in resultados if any(e.dica and "Você quis dizer" in e.dica for e in erros_ad)
        )
        sugestoes = f"{com_sugestao}/{len(arquivos)}" if categoria == "C1" else "-"

        # Mostra os resultados da categoria em forma de tabela.
        print(f"{categoria:<4} | {len(arquivos):<5} | {recusados_ot:<10} | {recusados_ad:<10} | {sugestoes:<12}")


# Executa a avaliação quando o script é rodado diretamente.
if __name__ == "__main__":
    main()
