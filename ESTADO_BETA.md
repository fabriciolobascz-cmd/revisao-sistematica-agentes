# Estado da versão 0.1.0-beta

Em 26/12/2026 a beta foi testada localmente no Windows com Python 3.13.15, python-docx 1.2.0 e pytest 9.2.0. O repositório foi iniciado sem remoto. Nenhum arquivo foi publicado.

## Reprodução em cópia limpa

O Git exportou os arquivos preparados para o commit para uma pasta vazia. Um ambiente virtual novo recebeu o pacote e as dependências de teste com `python -m pip install ".[teste]"`. O cache do instalador ficou desativado. Para manter os temporários dentro da pasta do projeto e evitar o limite de comprimento de caminho do Windows, a instalação usou o prefixo de caminhos longos só no processo local.

A primeira execução limpa, antes da inclusão deste relatório, produziu a saída abaixo. O teste de privacidade leu a lista local por caminho relativo sem copiá-la para a pasta de reprodução.

```text
No broken requirements found.
Exercício fictício | saida/resultados.csv | saida/manuscrito.docx
DOCX | 88 palavras no corpo | 3 referências
Conferência automática | 0 erro(s)
2 itens | pendências humanas: 1
.............................................                            [100%]
45 passed in 5.46s
46 arquivos ou versões | 0 termos locais | 0 alertas
46 arquivos ou versões | 37 termos locais | 0 alertas
```

Os 46 arquivos incluem os 43 arquivos do projeto disponíveis naquela execução, o DOCX e os dois CSVs de saída. A verificação final inclui também este relatório. O número de alertas se refere aos padrões e à lista disponíveis. Não é garantia de anonimização.

## Cobertura

- O exemplo completo e os comandos separados de análise, geração, contagem, comparação e conferência foram executados. A conferência também rodou pelo comando instalado `conferir_manuscrito`. O DOCX fictício foi inspecionado em uma prévia gerada por Artifact Tool com Skia.
- Os testes alteram o arquivo salvo. Cobrem troca, ausência e acréscimo de números, limite excedido por uma palavra, limite de referências, citação sem referência, referência sem citação, cores residuais e campos malformados. Também exercitam dados inválidos e a comparação de respostas em ordens diferentes.
- A retomada foi testada com processos locais, trava ocupada, pausa, falha seguida de sucesso, prazo esgotado, teto persistente e etapa já concluída. Não houve chamada a serviço de IA.
- A busca de vazamentos incluiu casos positivos artificiais, metadados e texto fragmentado em DOCX, arquivo privado ausente ou vazio e uma versão ainda no índice do Git. O modelo de termos permaneceu vazio.
- Os cabeçalhos dos seis agentes, o arquivo de citação e o fluxo de CI foram lidos como YAML. As duas skills passaram na validação de estrutura. Isso não mede a qualidade dos pareceres nem garante o isolamento dos contextos.

## O que falta antes de publicar

1. Preencher titular e autoria, confirmar as licenças e completar os dados públicos da citação quando existirem. Revisar o conteúdo e o histórico por uma pessoa, inclusive a lista de arquivos e os metadados.
2. Testar macOS, Linux, Python 3.11 e o fluxo de CI. O arquivo de CI está preparado e não foi executado. Não houve validação visual no Word nem comparação da contagem com as regras de uma revista real.
3. Ensaiar o ciclo com sessões independentes de Claude Code e Codex, incluindo interrupção por limite real de uso. Conferir o isolamento, a carga de trabalho e a aplicação do teto com a equipe. Os formulários dependem de preenchimento e ratificação humanos.
4. Reavaliar o formato antes de aplicar a outros manuscritos. Esta versão só confere parágrafos simples, números por posição e referências com chaves alfabéticas. A análise fictícia não cobre metanálise, busca em bases, classificação de risco de viés nem validação científica automática.
