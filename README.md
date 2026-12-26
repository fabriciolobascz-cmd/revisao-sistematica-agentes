# Revisão sistemática com agentes de IA

[English](README.en.md) · [Método](METODO.md) · [Testes da versão 0.2.0-beta](ESTADO_BETA.md)

Para estudantes e pesquisadores da saúde que querem conferir um manuscrito sem programar. O exemplo mostra como passar de planilhas de estudos a um documento do Word com metanálise. Você também pode conferir um DOCX próprio, sem adaptar o texto a um modelo.

Todos os estudos são fictícios. Usamos planadores de papel para mostrar o que acontece quando falta um dado, um estudo não registra eventos ou os resultados variam de uma pista para outra.

## Primeiro uso

Instale Python 3.11 ou 3.13. Extraia a pasta do projeto e abra o terminal onde está este arquivo. Copie uma linha de cada vez. A instalação baixa pacotes. Depois disso, o exemplo e os conferentes rodam sem internet, R, chave de API ou conta de IA.

### Windows, no PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install ".[teste]"
.\.venv\Scripts\python.exe -m revisao exemplo
```

Se o Windows só reconhecer `py`, use `py -3 -m venv .venv` na primeira linha. Se o caminho ficar longo demais, extraia o projeto numa pasta com nome curto.

### macOS e Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install ".[teste]"
.venv/bin/python -m revisao exemplo
```

No Linux, pode ser necessário instalar o pacote `venv` da distribuição.

## O que abrir

Abra `saida/manuscrito.docx`. A primeira série compara contagens por pista. A segunda compara a distância em metros e a proporção de planadores que acertaram o alvo. Na figura, cada quadrado indica a diferença média de uma pista e a linha mostra o intervalo de confiança. Os losangos mostram as duas estimativas combinadas.

![Gráfico de floresta com cinco pistas e duas estimativas da diferença média em metros](exemplo/floresta.svg)

A tabela usa cinco estudos para a distância e quatro para a razão de riscos. Brumel não teve acertos em nenhum dos braços. Veja as exclusões por linha e o resultado da retirada de cada estudo em `saida/relatorio.txt`. A pasta também contém `resultados.csv`, `floresta.svg` e `floresta.png`. O exemplo substitui esses arquivos e o DOCX a cada execução. Guarde edições em outra pasta.

## Conferir um manuscrito próprio

Nos próximos comandos, troque `python` pelo executável da segunda linha da instalação. Use arquivos locais. Para um DOCX em português ou inglês, informe o documento e o CSV de resultados.

```text
python -m revisao conferir texto.docx resultados.csv
```

Salve o CSV em UTF-8 com cabeçalho. Por exemplo, use `chave;valor` na primeira linha e `media;1,25` na segunda. O programa lê a coluna `valor` ou `value`. Se nenhuma delas existir, considera as células numéricas de todas as colunas. Aceita vírgula, ponto e vírgula ou tabulação como separador. Se usar vírgula para separar colunas, ponha o decimal com vírgula entre aspas.

O conferente procura intervalos invertidos, estimativas fora do IC, porcentagens incompatíveis com n/N, citações sem referência, referências sem citação e marcas de rascunho. Indica a posição no corpo ou na tabela. Um número ausente do CSV gera aviso. O código de saída é 0 se houver apenas avisos ou nenhum achado, 1 para erros encontrados e 2 para falha de leitura ou entrada inválida.

Experimente `1,5 (IC 95% 0,8 a 1,2)` e `3/10 (40%)`. Os dois devem gerar erro. O programa reconhece alguns formatos de citação e de intervalo. Pode deixar passar erros ou sinalizar texto correto. Um número presente na coluna errada pode passar. Confira os [formatos e limites](METODO.md#conferência-dos-arquivos).

## Repetir etapas do exemplo

```text
python -m revisao conferir_manuscrito saida/manuscrito.docx saida/resultados.csv exemplo/sintese.txt exemplo/revista.toml
python -m revisao contar saida/manuscrito.docx
python -m revisao comparar exemplo/a.csv exemplo/b.csv saida/comparacao.csv
python -m revisao metanalise exemplo/voos.csv saida/voos/resultados.csv
python -m pytest -q
```

Para testar a conferência com modelo, troque um limite do IC na tabela, salve e feche o Word. Rode só o primeiro comando. Ele compara os números por posição e confere a figura com o PNG salvo. O comparador reúne respostas por estudo e item e deixa a decisão em branco. O [método](METODO.md) explica como adaptar as planilhas e repetir o exercício de contagens.

## Trabalho da equipe

O [roteiro](METODO.md) divide o trabalho entre redação, conferência independente, dois pareceres simulados e triagem. A equipe escolhe o papel em [AGENTS.md](AGENTS.md), restringe os arquivos de cada sessão e registra as decisões. As instruções não iniciam agentes nem garantem isolamento. Serviços de IA podem cobrar pelo uso. Verifique as permissões antes de fornecer documentos.

Pareceres simulados não substituem a revisão por pares. Um erro na fonte pode aparecer igual no CSV e no DOCX. A comparação com R usa apenas dados inventados. Confira a adequação dos métodos antes de analisar estudos reais.

## Autoria e licença

Autor e titular do código e dos textos: Fabricio Correia Lobascz.
O método e o código foram feitos com ajuda do Claude e do Codex.

[Código sob MIT e textos sob CC BY 4.0](LICENSE). Consulte a [citação](CITATION.cff) e o [guia de privacidade e contribuição](CONTRIBUTING.md).
