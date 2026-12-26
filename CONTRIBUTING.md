# Como contribuir

Trabalhe com dados inventados e identifique o exemplo como fictício. Mantenha os arquivos privados fora da árvore de distribuição. Não cole trechos de fontes, pareceres reais, identificadores, nomes pessoais ou caminhos da máquina em testes, mensagens de commit ou relatórios.

Para propor uma mudança de método, descreva a regra anterior, o problema e o que muda para a equipe. Para corrigir código, inclua um teste que reproduza o erro e outro que mostre o caso válido. Se incorporar material externo, registre origem, licença e alterações. Não acrescente dependências sem explicar seu uso.

No conferente avulso, um texto correto nunca pode gerar ERRO. Se mudar um padrão, acrescente frases corretas e erradas em `tests/test_frases.py`, em português e em inglês. Na dúvida, use AVISO.

## Antes de um commit local

Na raiz, use o ambiente do README. Os comandos abaixo pressupõem que `python` é o executável desse ambiente. Se for mudar o código, instale com `python -m pip install -e ".[teste]"`. Sem o `-e`, os testes podem usar a cópia instalada, e não a sua.

1. Copie `termos.modelo.txt` para `termos.local.txt` sem sobrescrever uma lista existente. O modelo versionado deve permanecer vazio. No arquivo local, escreva um termo por linha, incluindo variantes de nomes, instituições, contas, tema, registros e expressões exclusivas do trabalho privado. Linhas vazias ou iniciadas por `#` são ignoradas.
2. Verifique se `git check-ignore termos.local.txt` devolve o nome do arquivo. Nunca use inclusão forçada. Não compartilhe a lista nem a coloque na CI.
3. Rode os comandos abaixo. Confira o conteúdo preparado com `git diff --cached` e repita a busca depois de preparar os arquivos. Revise também o histórico e os metadados antes de distribuir qualquer cópia.

```text
python -m revisao exemplo
python -m revisao comparar exemplo/a.csv exemplo/b.csv saida/comparacao.csv --sobrescrever
python -m pytest -q
python -m revisao conferir saida/manuscrito.docx saida/resultados.csv
python -m revisao.privacidade saida/manuscrito.docx saida/resultados.csv saida/comparacao.csv saida/relatorio.txt saida/floresta.svg
```

A busca usa o Git para listar arquivos rastreados e novos que não estejam ignorados. Examina também a versão do índice se for diferente. Arquivos ignorados só entram quando indicados explicitamente. O teste geral usa a lista privada quando ela existe. O comando de privacidade exige uma lista preenchida por padrão. O modo `--publico` verifica apenas padrões gerais e o modelo vazio. É o modo usado na CI.

A busca local reconhece as linhas exatas de autoria e o endereço público da citação nos arquivos indicados em `AUTORIA`, inclusive as próprias constantes. Mudanças na lista de exceções exigem revisão. Os padrões gerais continuam ativos nessas linhas.

O relatório indica o arquivo e a categoria, sem imprimir o conteúdo encontrado. O código 1 indica alerta e o 2 indica busca incompleta. Termos de até três caracteres usam limites alfanuméricos. A comparação ignora acentos e diferenças entre maiúsculas e minúsculas. Há padrões para e-mail, conta, caminho local e identificadores. A busca lê texto UTF-8, XML e relações do DOCX. Imagens embutidas não passam por reconhecimento de texto. Outros binários, inclusive dentro do DOCX, geram alerta. O teste não reconhece toda informação pessoal, paráfrases ou resultados isolados e não varre o histórico.

## Origem e licença

O projeto usa NumPy e SciPy nos cálculos. O python-docx já fazia a leitura e a geração de documentos. O Pillow desenha o PNG que o Word recebe e permite usar uma fonte local com acentos. O SVG usa a biblioteca padrão. As dependências mantêm suas licenças.

Os testes numéricos leem as referências salvas, sem exigir R. Para refazê-las, execute `Rscript --vanilla tests/referencia.R` na raiz, com as versões de `tests/versoes.txt`. Confira as mudanças em `tests/referencia.csv` e `tests/retiradas.csv` antes de incorporá-las. Se mudar o gráfico, compare o SVG gerado com `exemplo/floresta.svg` e inspecione o PNG no DOCX.

O código segue a licença [MIT](LICENSE). Para os textos, sob a licença descrita em [LICENSE-TEXTOS.md](LICENSE-TEXTOS.md), indique a autoria, a versão, a licença CC BY 4.0 e as mudanças feitas ao redistribuir.

O titular é Fabricio Correia Lobascz.
O método e o código foram feitos com ajuda do Claude e do Codex.
