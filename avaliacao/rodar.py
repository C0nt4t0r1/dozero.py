from pathlib import Path
from typing import List, Tuple

from beginpy.erros import ErroBeginPy
from beginpy.pipeline import ler_fonte, parsear, verificar

PROGRAMAS = Path(__file__).parent / "programas"
CATEGORIAS = ["C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8"]


def avaliar_programa(caminho: Path) -> Tuple[List[ErroBeginPy], List[ErroBeginPy]]:
    programa = parsear(ler_fonte(caminho), caminho.name)
    return verificar(programa, caminho.name, "ot"), verificar(programa, caminho.name, "ad")


def main() -> None:
    print(f"{'Cat':<4} | {'Total':<5} | {'OT Recusou':<10} | {'AD Recusou':<10} | {'Sugestões C1':<12}")
    print("-" * 55)

    for categoria in CATEGORIAS:
        arquivos = sorted((PROGRAMAS / categoria).glob("*.bpy"))
        resultados = [avaliar_programa(arquivo) for arquivo in arquivos]
        recusados_ot = sum(1 for erros_ot, _ in resultados if erros_ot)
        recusados_ad = sum(1 for _, erros_ad in resultados if erros_ad)
        com_sugestao = sum(
            1 for _, erros_ad in resultados if any(e.dica and "Você quis dizer" in e.dica for e in erros_ad)
        )
        sugestoes = f"{com_sugestao}/{len(arquivos)}" if categoria == "C1" else "-"
        print(f"{categoria:<4} | {len(arquivos):<5} | {recusados_ot:<10} | {recusados_ad:<10} | {sugestoes:<12}")


if __name__ == "__main__":
    main()
