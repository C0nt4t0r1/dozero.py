# DoZero.py

Interpretador da linguagem educacional **Begin.py**, desenvolvido para a disciplina **Projeto e Implementação de Compiladores (G00274.1)** — Ciência da Computação, UNASP-SP (2026/2).

## Como executar

Requisitos: Python 3.10+ (sem dependências externas para o interpretador; `pytest` para os testes).

```bash
# Executar um programa (análise semântica padrão: Atribuição Definida - AD)
python -m beginpy exemplos/media.bpy

# Imprimir a árvore sintática e executar
python -m beginpy exemplos/media.bpy --arvore

# Usar a análise por Ordem do Texto (OT)
python -m beginpy exemplos/media.bpy --analise ot

# Rodar a avaliação comparativa (41 programas C1..C8)
python -m avaliacao.rodar

# Rodar os testes automatizados
pytest
```

## Estrutura

```
beginpy/
  lexico.py           texto -> tokens (com INDENTA/DEDENTA)
  sintatico.py        tokens -> árvore, descida recursiva escrita à mão
  arvore.py           nós da árvore, impressão da árvore e percursos comuns
  semantico_comum.py  Levenshtein, sugestão de nome e registro de erros das duas análises
  semantico_ot.py     análise por Ordem do Texto
  semantico_ad.py     análise por Atribuição Definida
  execucao.py         executor da árvore
  pipeline.py         leitura do arquivo, análise sintática e verificação semântica
  erros.py            ErroBeginPy e formatação com arquivo, linha, coluna e marcador
  __main__.py         linha de comando
testes/               pytest (comportamento da linguagem, CLI e os 41 programas de avaliação)
avaliacao/            programas C1..C8 e rodar.py
exemplos/             programas de exemplo
```

Na árvore, `Se.senao` é sempre uma lista: vazia quando não há `senão`, e com um único `Se` no caso de `senão se`.

## Divisão de Frentes

- **Richard Contatori:** Analisador léxico (`beginpy/lexico.py`), estrutura do repositório e programas de teste C1–C4.
- **Leticia Carvalho:** Analisador sintático descendente recursivo (`beginpy/sintatico.py`), árvore (`beginpy/arvore.py`) e programas de teste C5–C8.
- **Christian Tezza:** Formatação de erros (`beginpy/erros.py`), distância de Levenshtein e análise por Ordem do Texto (`beginpy/semantico_comum.py`, `beginpy/semantico_ot.py`).
- **Rafael Amorim:** Análise por Atribuição Definida (`beginpy/semantico_ad.py`) e script de avaliação comparativa (`avaliacao/rodar.py`).
- **Murilo Manfredini:** Executor (`beginpy/execucao.py`), linha de comando (`beginpy/__main__.py`, `beginpy/pipeline.py`) e testes (`testes/`).

## Limitações conhecidas

- Não há funções definidas pelo usuário, listas, declaração de tipos, closures, módulos nem exceções.
- Escopo único e global: blocos não criam escopo.
- Erros de tipo (por exemplo `"a" * 2`) só são detectados na execução.
- A análise AD é conservadora: recusa programas corretos em que o valor só existe por causa de uma ordem de execução que ela não avalia (categorias C6 e C8 da avaliação). `repetir N vezes` só é tratado como "sempre executa" quando `N` é um número escrito no código e maior que zero.
- A tabulação na indentação é erro; palavras-chave diferenciam maiúsculas de minúsculas.
- Um `enquanto` é interrompido após 100000 repetições.
- A avaliação usa 41 programas escritos pela própria equipe: os números mostram o comportamento das duas análises nesses programas e não permitem concluir nada sobre aprendizagem.
