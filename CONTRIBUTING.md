# Como contribuir

Trabalhe com dados inventados e identifique o exemplo como fictício. Mantenha os arquivos privados fora da árvore de distribuição. Não cole trechos de fontes, pareceres reais, identificadores, nomes pessoais ou caminhos da máquina em testes, mensagens de commit ou relatórios.

Para propor uma mudança de método, descreva a regra anterior, o problema e o que muda para a equipe. Para corrigir código, inclua um teste que reproduza o erro e outro que mostre o caso válido. Se incorporar material externo, registre origem, licença e alterações. Não acrescente dependências sem explicar seu uso.

## Antes de um commit local

Na raiz, use o ambiente do README. Os comandos abaixo pressupõem que `python` é o executável desse ambiente.

1. Copie `termos.modelo.txt` para `termos.local.txt` sem sobrescrever uma lista existente. O modelo versionado deve permanecer vazio. No arquivo local, escreva um termo por linha, incluindo variantes de nomes, instituições, contas, tema, registros e expressões exclusivas do trabalho privado. Linhas vazias ou iniciadas por `#` são ignoradas.
2. Verifique se `git check-ignore termos.local.txt` devolve o nome do arquivo. Nunca use inclusão forçada. Não compartilhe a lista nem a coloque na CI.
3. Rode os comandos abaixo. Confira o conteúdo preparado com `git diff --cached` e repita a busca depois de preparar os arquivos. Revise também o histórico e os metadados antes de distribuir qualquer cópia.

```text
python -m revisao exemplo
python -m revisao comparar exemplo/a.csv exemplo/b.csv saida/comparacao.csv
python -m pytest -q
python -m revisao.privacidade saida/manuscrito.docx saida/resultados.csv saida/comparacao.csv
```

A busca usa o Git para listar arquivos rastreados e novos que não estejam ignorados. Examina também a versão do índice se for diferente. Arquivos ignorados só entram quando indicados explicitamente. O teste geral usa a lista privada quando ela existe. O comando de privacidade exige uma lista preenchida por padrão. O modo `--publico` verifica apenas padrões gerais e o modelo vazio. É o modo usado na CI.

A busca local reconhece as linhas exatas de autoria e o endereço público da citação nos arquivos indicados em `AUTORIA`, inclusive as próprias constantes. Mudanças na lista de exceções exigem revisão. Os padrões gerais continuam ativos nessas linhas.

O relatório indica o arquivo e a categoria, sem imprimir o conteúdo encontrado. O código 1 indica alerta e o 2 indica busca incompleta. Termos de até três caracteres usam limites alfanuméricos. A comparação ignora acentos e diferenças entre maiúsculas e minúsculas. Há padrões para e-mail, conta, caminho local e identificadores. A busca lê texto UTF-8, XML e relações do DOCX. Imagens embutidas não passam por reconhecimento de texto. Outros binários geram alerta. O teste não reconhece toda informação pessoal, paráfrases ou resultados isolados e não varre o histórico.

## Origem e licença

A implementação reescreve procedimentos de sete scripts locais de trabalho. Deles vieram as convenções de cor, a leitura de valores, a contagem no documento salvo, a comparação por item, o cuidado com o arredondamento, a retomada e a validação. Os exemplos, instruções e testes foram escritos para esta beta. Nenhum repositório externo foi incorporado. As dependências mantêm suas licenças.

O código segue a licença MIT. Para os textos, indique a autoria, a versão, a licença CC BY 4.0 e as mudanças feitas ao redistribuir.

O titular é Fabricio Correia Lobascz.
O método e o código foram feitos com ajuda do Claude e do Codex.
