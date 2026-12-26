# Revisão sistemática com agentes de IA

[English](README.en.md) · [Método](METODO.md) · [Testes da versão 0.2.0-beta](ESTADO_BETA.md)

Para estudantes e pesquisadores da saúde que querem conferir um manuscrito sem programar. O exemplo mostra como passar de planilhas de estudos a um documento do Word com metanálise. Você também pode conferir um DOCX próprio, sem adaptar o texto a um modelo. O programa não usa IA. Os agentes são instruções opcionais para o Claude Code e o Codex.

Todos os estudos são fictícios. Usamos planadores de papel para mostrar o que acontece quando falta um dado, um estudo não registra eventos ou os resultados variam de uma pista para outra.

## Primeiro uso

1. Baixe o Python 3.13 em https://www.python.org/downloads/. No Windows, marque "Add python.exe to PATH" na instalação.
2. No GitHub, clique em Code e em Download ZIP. Extraia o arquivo.
3. Abra a pasta que contém este README. No Windows, clique com o botão direito num espaço vazio e escolha "Abrir no Terminal".

O projeto aceita Python 3.11 ou posterior. Testamos com 3.11 e 3.13. Copie uma linha de cada vez. A instalação baixa pacotes. Depois disso, o exemplo e os conferentes rodam sem internet, R, chave de API ou conta de IA.

### Windows, no PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install ".[teste]"
.\.venv\Scripts\python.exe -m revisao exemplo
```

Se o Windows só reconhecer `py`, use `py -3 -m venv .venv` na primeira linha. Se o caminho ficar longo demais, extraia o projeto numa pasta com nome curto.

### macOS e Linux

Os testes automáticos passam no macOS e no Linux. Ninguém seguiu estes passos à mão nesses sistemas ainda.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install ".[teste]"
.venv/bin/python -m revisao exemplo
```

No Linux, pode ser necessário instalar o pacote `venv` da distribuição.

## O que abrir

Abra `saida/manuscrito.docx`. A primeira série compara contagens por pista. A segunda compara a distância em metros e a proporção de planadores que acertaram o alvo. Na figura, cada quadrado indica a diferença média de uma pista e a linha mostra o intervalo de confiança. Os losangos mostram as duas estimativas combinadas.

![Gráfico de floresta com cinco pistas e duas estimativas da diferença média em metros](exemplo/floresta.svg)

A tabela usa cinco estudos para a distância e quatro para a razão de riscos. Brumel não teve acertos em nenhum dos braços. Veja as exclusões por linha e o resultado da retirada de cada estudo em `saida/relatorio.txt`. A pasta também contém `resultados.csv`, `floresta.svg` e `floresta.png`. O exemplo substitui esses arquivos e o DOCX a cada execução. Guarde edições em outra pasta. Feche o Word antes de rodar o exemplo de novo.

## Conferir um manuscrito próprio

O documento pode estar em português ou inglês. No Windows, coloque `texto.docx` e `resultados.csv` na pasta do projeto e rode:

```powershell
.\.venv\Scripts\python.exe -m revisao conferir texto.docx resultados.csv
```

No macOS e no Linux, comece com `.venv/bin/python`.

Salve o CSV em UTF-8 com cabeçalho. Por exemplo, use `chave;valor` na primeira linha e `media;1,25` na segunda. O programa lê a coluna `valor` ou `value`. Se nenhuma delas existir, considera as células numéricas de todas as colunas. Aceita vírgula, ponto e vírgula ou tabulação como separador. Se usar vírgula para separar colunas, ponha o decimal com vírgula entre aspas.

O conferente procura intervalos invertidos, estimativas fora do IC, porcentagens incompatíveis com n/N, citações sem referência, referências sem citação e marcas de rascunho. Indica a posição no corpo ou na tabela. ERRO indica uma contradição no próprio documento, como uma estimativa fora do seu IC. Os casos com outra leitura possível saem como AVISO, assim como os números ausentes do CSV. O código de saída é 0 se houver apenas avisos ou nenhum achado, 1 para erros encontrados e 2 para falha de leitura ou entrada inválida.

Num documento novo do Word, digite `1,5 (IC 95% 0,8 a 1,2)` e, em outra linha, `3/10 (40%)`. Salve, feche o Word e rode `conferir`. Devem aparecer dois erros. Os avisos indicam números que não estão no seu CSV.

O programa reconhece alguns formatos de citação e de intervalo. Pode deixar passar erros ou sinalizar texto correto. Um número presente na coluna errada pode passar. Notas de rodapé, cabeçalhos, rodapés, equações e figuras não são lidos. Confira os [formatos e limites](METODO.md#conferência-dos-arquivos).

## Repetir etapas do exemplo

No Windows:

```powershell
.\.venv\Scripts\python.exe -m revisao conferir_manuscrito saida/manuscrito.docx saida/resultados.csv exemplo/sintese.txt exemplo/revista.toml
.\.venv\Scripts\python.exe -m revisao contar saida/manuscrito.docx
.\.venv\Scripts\python.exe -m revisao comparar exemplo/a.csv exemplo/b.csv saida/comparacao.csv
.\.venv\Scripts\python.exe -m revisao metanalise exemplo/voos.csv saida/voos/resultados.csv
.\.venv\Scripts\python.exe -m pytest -q
```

No macOS e no Linux, troque `.\.venv\Scripts\python.exe` por `.venv/bin/python`.

`analisar`, `metanalise`, `gerar` e `comparar` param sem gravar nada se um arquivo de saída já existir. Escolha outro nome ou acrescente `--sobrescrever` ao fim do comando. Com essa opção, `comparar` apaga as decisões já preenchidas na planilha.

Para testar a conferência com modelo, troque um limite do IC na tabela, salve e feche o Word. Rode só o primeiro comando. Ele compara os números por posição, as linhas das tabelas e a figura com o PNG salvo. Não percebe mudanças de palavras, como trocar "a mais" por "a menos". O comparador reúne respostas por estudo e item e deixa a decisão em branco. O [método](METODO.md) explica como adaptar as planilhas e repetir o exercício de contagens.

## Trabalho da equipe

O [roteiro](METODO.md) divide o trabalho entre redação, conferência independente, dois pareceres simulados e triagem. A equipe escolhe o papel em [AGENTS.md](AGENTS.md), restringe os arquivos de cada sessão e registra as decisões. As instruções não iniciam agentes nem garantem isolamento. Serviços de IA podem cobrar pelo uso. Verifique as permissões antes de fornecer documentos.

Pareceres simulados não substituem a revisão por pares. Um erro na fonte pode aparecer igual no CSV e no DOCX. A comparação com R usa apenas dados inventados. Confira a adequação dos métodos antes de analisar estudos reais.

## Autoria e licença

Autor e titular do código e dos textos: Fabricio Correia Lobascz.
O método e o código foram feitos com ajuda do Claude e do Codex.

Código sob [MIT](LICENSE) e textos sob [CC BY 4.0](LICENSE-TEXTOS.md). Consulte a [citação](CITATION.cff) e o [guia de privacidade e contribuição](CONTRIBUTING.md).
