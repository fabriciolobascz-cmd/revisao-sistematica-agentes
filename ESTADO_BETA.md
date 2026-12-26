# Estado da versão 0.2.0-beta

Em 26/12/2026, testamos o pacote no Windows em duas cópias limpas dos arquivos do Git. Cada cópia recebeu um ambiente virtual novo e a instalação com `python -m pip install ".[teste]"`. Rodamos o Python em modo isolado (`-I`) e conferimos que o módulo veio da instalação. O `pip check` não encontrou dependências quebradas.

| Python | NumPy | SciPy | Resultado do pytest |
| --- | --- | --- | --- |
| 3.11.17 | 2.4.6 | 1.17.1 | 100 passed in 17.22s |
| 3.13.15 | 2.5.5 | 1.18.1 | 100 passed in 10.26s |

As duas instalações usaram python-docx 1.2.0, Pillow 13.0.0 e pytest 9.2.0. Os tempos são das execuções de teste, sem instalação. Os arquivos de documentação foram atualizados depois dessas medições.

## Exemplo e conferência

```text
DOCX | 95 palavras no corpo | 4 referências
Conferência automática | 0 erro(s)
Conferência avulsa | 0 erro(s) | 0 aviso(s)
2 itens | pendências humanas: 1
66 arquivos ou versões | 0 termos locais | 0 alertas
66 arquivos ou versões | 37 termos locais | 0 alertas
```

A pendência é uma divergência proposital entre as planilhas fictícias de dois avaliadores. A busca pública rodou sem lista local. A segunda busca leu uma lista externa à cópia. Cada busca incluiu 61 arquivos do Git e cinco saídas do exemplo e do comparador. O teste lê texto, SVG e XML do DOCX. Não faz reconhecimento de texto em imagens nem garante anonimização.

Inspecionamos uma página do exemplo renderizada pelo Microsoft Word no Windows. Os testes alteram números da tabela e do texto, trocam a figura, inserem marcas de rascunho e verificam limites de palavras e referências. Também cobrem entradas inválidas, falhas na retomada e divergências entre o índice do Git e os arquivos em disco.

## Comparação com R

Rodamos [o script de referência](tests/referencia.R) com R 4.6.1, meta 8.5.0 e metafor 5.0.1. Os seis conjuntos incluem efeitos idênticos, apenas dois estudos, zero em um braço, zero duplo, efeitos variados e o próprio exemplo. O teste Python lê [os valores de referência](tests/referencia.csv) e [as cinco retiradas](tests/retiradas.csv) sem chamar R.

- Entre os 88 valores dos seis conjuntos, a maior diferença absoluta no Python 3.13 foi 8,22 × 10⁻¹⁴ em τ² no conjunto `duplo`.
- Entre os 75 valores das retiradas, a maior diferença absoluta foi 8,06 × 10⁻¹⁴ no limite inferior de predição sem Trivelo. As referências das retiradas usam até 14 casas decimais.
- Nenhuma diferença ultrapassou a tolerância absoluta de 10⁻⁸. Com dois estudos, omitimos a predição por regra do exercício, mesmo que o R calcule limites.

Com zero em um braço, o metafor emitiu avisos sobre estimativas individuais infinitas ou ausentes. O script verifica se a contagem da RR combinada inclui todas as tabelas elegíveis. No conjunto `zero`, as três tabelas entraram, embora só uma tivesse log-RR individual finito. Não aplicamos correção de continuidade.

## Limites

A comparação cobre esses dados fictícios e as convenções descritas no [método](METODO.md). Não avalia outros estimadores, estudos com braços compartilhados, medidas pareadas ou a adequação de uma síntese a uma pergunta clínica. A busca numérica do REML pode perder máximos em casos extremos.

A CI prevê seis combinações de sistema e Python. Ainda faltam execuções no GitHub Actions, no macOS e no Linux. Não comparamos contagens com as regras de uma revista real nem ensaiamos a rodada completa com agentes independentes. O conferente avulso pode errar a interpretação de citações e números. A equipe precisa rever achados, arquivos e histórico antes de distribuir a versão.
