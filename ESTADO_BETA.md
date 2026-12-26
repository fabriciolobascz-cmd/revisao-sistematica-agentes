# Estado da versão 0.3.0-beta

A 0.3.0 mexe no comando `conferir`, na janela nova e nas proteções dos outros comandos. No Windows, com Python 3.13, a suíte tem 1.092 testes e todos passaram. Os cálculos da metanálise não mudaram, exceto pelo `-0,00`, que agora aparece como `0,00`.

Um revisor simulado escreveu 60 trechos corretos e 40 com erro, sem ler as regras antes. Na 0.2.1, nenhum trecho correto recebeu ERRO, e dos 40 errados 22 receberam ERRO, 10 AVISO e 8 passaram. As regras foram ajustadas depois disso. Na 0.3.0, os 60 corretos não recebem nenhum achado, 1 dos errados ainda passa e os outros recebem ERRO ou AVISO. Como o ajuste usou esses mesmos trechos, o resultado não estima o desempenho em textos novos.

Um segundo revisor simulado escreveu 80 trechos corretos e 40 com erro antes de ler as regras novas. Nenhum dos corretos recebeu ERRO. Dos errados, 12 receberam ERRO, 14 AVISO e 14 passaram. Depois de ler o código, ele montou 20 trechos corretos para confundir o programa, e 14 receberam ERRO. Corrigimos esses casos. Ainda passam, por exemplo, eduziu o risco em 38% (RR 0,72), p de tendência maior que 1 e um valor de p que contradiz o IC em colunas separadas de uma tabela.

As seções abaixo descrevem medições da 0.2.0.

## Instalação da 0.2.0

Em 26/12/2026, testamos o pacote no Windows em duas cópias extraídas de um ZIP, sem a pasta do Git. Cada cópia recebeu um ambiente virtual novo e a instalação com `python -m pip install ".[teste]"`. Rodamos o Python em modo isolado (`-I`) e conferimos que o módulo veio da instalação. O `pip check` não encontrou dependências quebradas.

| Python | NumPy | SciPy | Resultado do pytest |
| --- | --- | --- | --- |
| 3.11.17 | 2.4.6 | 1.17.1 | 728 passed, 1 skipped in 24.69s |
| 3.13.15 | 2.5.5 | 1.18.1 | 728 passed, 1 skipped in 23.09s |

O teste pulado procura dados privados nos arquivos do Git e só roda num clone. Num clone, com Python 3.13, o resultado foi `729 passed in 22.87s`.

As duas instalações usaram python-docx 1.2.0, Pillow 13.0.0 e pytest 9.2.0. Os tempos são das execuções de teste, sem instalação. Os arquivos de documentação foram atualizados depois dessas medições.

## Exemplo e conferência

```text
DOCX | 95 palavras no corpo | 4 referências
Conferência automática | 0 erro(s)
Conferência avulsa | 0 erro(s) | 0 aviso(s)
2 itens | pendências humanas: 1
```

A pendência é uma divergência proposital entre as planilhas fictícias de dois avaliadores. A busca de privacidade rodou com e sem lista local de termos nos arquivos do Git e em cinco saídas do exemplo e do comparador. Não houve alertas. O teste lê texto, SVG e XML do DOCX. Não faz reconhecimento de texto em imagens nem garante anonimização.

Inspecionamos uma página do exemplo renderizada pelo Microsoft Word no Windows. Os testes alteram números da tabela e do texto, trocam a figura, inserem marcas de rascunho e verificam limites de palavras e referências. Também cobrem entradas inválidas, falhas na retomada e divergências entre o índice do Git e os arquivos em disco.

## Conferência avulsa

Usamos três conjuntos de frases fictícias em português e inglês. Os padrões foram ajustados depois de cada rodada, por isso os resultados finais não estimam o desempenho em textos novos.

| Conjunto | Antes das correções | Versão 0.2.0 |
| --- | --- | --- |
| 55 frases com erro | 37 receberam ERRO | 46 receberam ERRO |
| 37 frases corretas | 21 receberam ERRO | nenhuma recebeu ERRO |
| 69 frases corretas, escritas por último, cada uma em oito contextos | 216 de 552 receberam ERRO | nenhuma recebeu ERRO |

Na primeira leitura do último conjunto, que tinha então 70 frases, sete ainda receberam ERRO em algum contexto. Corrigimos seis. Retiramos a outra, que começava com `TODO:`, porque essa marca continua sendo erro.

As nove frases com erro que não recebem ERRO são duas estimativas com intervalo sem a sigla IC, seis citações num documento sem lista de referências e um `(completar)`. Muitas frases dos testes automáticos vieram desses conjuntos.

Num manuscrito longo, os números ausentes do CSV podem gerar centenas de avisos. Um DOCX no limite de 3 milhões de caracteres levou até 18 segundos no computador do teste.

Introduzimos 22 defeitos no código, um por vez, para ver se os testes falhavam. Eles incluem os dez tipos de defeito que passavam na suíte anterior. Um dos 22 ainda passou e ganhou um teste. Depois disso, todos foram detectados.

## Comparação com R

Rodamos [o script de referência](tests/referencia.R) com R 4.6.1, meta 8.5.0 e metafor 5.0.1. Os seis conjuntos incluem efeitos idênticos, apenas dois estudos, zero em um braço, zero duplo, efeitos variados e o próprio exemplo. O teste Python lê [os valores de referência](tests/referencia.csv) e [as cinco retiradas](tests/retiradas.csv) sem chamar R.

- Entre os 88 valores dos seis conjuntos, a maior diferença absoluta no Python 3.13 foi 8,22 × 10⁻¹⁴ em τ² no conjunto `duplo`.
- Entre os 75 valores das retiradas, a maior diferença absoluta foi 8,06 × 10⁻¹⁴ no limite inferior de predição sem Trivelo. As referências das retiradas usam até 14 casas decimais.
- Nenhuma diferença ultrapassou a tolerância absoluta de 10⁻⁸. Com dois estudos, omitimos a predição por regra do exercício, mesmo que o R calcule limites.

Com zero em um braço, o metafor emitiu avisos sobre estimativas individuais infinitas ou ausentes. O script verifica se a contagem da RR combinada inclui todas as tabelas elegíveis. No conjunto `zero`, as três tabelas entraram, embora só uma tivesse log-RR individual finito. Não aplicamos correção de continuidade.

## Limites

A comparação cobre esses dados fictícios e as convenções descritas no [método](METODO.md). Não avalia outros estimadores, estudos com braços compartilhados, medidas pareadas ou a adequação de uma síntese a uma pergunta clínica. A busca numérica do REML pode perder máximos em casos extremos.

Os testes e o exemplo rodam no GitHub Actions a cada mudança, em Windows, macOS e Linux, com Python 3.11 e 3.13. O resultado está na aba Actions. Não comparamos contagens com as regras de uma revista real nem ensaiamos a rodada completa com agentes independentes. O conferente avulso pode errar a interpretação de citações e números. Testamos o arquivo aberto em outro programa só por simulação, sem o Word. A equipe precisa rever achados, arquivos e histórico antes de distribuir a versão.
