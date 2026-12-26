# Revisão sistemática com agentes de IA

[English](README.en.md) · [Método](METODO.md) · [Testes da versão 0.3.0-beta](ESTADO_BETA.md)

Seu artigo tem um intervalo de confiança invertido? Uma porcentagem que não fecha com o n? Uma citação que ficou fora das referências? Este programa procura esses erros no arquivo do Word antes que o revisor da revista os encontre.

![À esquerda, quatro frases de um manuscrito fictício com erros em destaque. À direita, a saída do programa com dois erros e três avisos.](imagens/demonstracao.svg)

A imagem traz as mensagens que o programa devolveu para esse texto.

## O que há aqui

- Um conferidor de manuscritos em português e inglês, com janela para escolher o arquivo ou por comando. Você não precisa escrever código nem seguir um modelo de texto.
- Uma metanálise de exemplo, que vai das planilhas ao Word com gráfico de floresta. Os resultados foram comparados com os dos pacotes meta e metafor do R.
- Um comparador para as planilhas de dois avaliadores independentes.
- Um [roteiro](METODO.md) para dividir uma revisão sistemática entre a equipe e agentes do Claude Code ou do Codex. É opcional.

O programa não usa IA. Depois da instalação, funciona sem internet, e o manuscrito fica no seu computador. É gratuito e de código aberto.

Ainda é uma versão beta e deixa passar erros. Por exemplo, não percebe a troca de "a mais" por "a menos" quando os números continuam coerentes. O artigo ainda precisa de leitura humana.

Testou no seu artigo? [Conte o que ele errou ou deixou passar](../../issues/new/choose), com uma frase inventada que repita o problema. Não envie trechos do manuscrito, porque a página é pública.

## Usar no Windows sem instalar o Python

1. Abra a [página de versões](../../releases) e baixe `ConferirArtigo-Windows.zip`.
2. Extraia o arquivo e abra `ConferirArtigo.exe`.
3. Escolha o artigo em Word e clique em Conferir.

O programa não tem assinatura digital, que é paga. O Windows pode mostrar "O Windows protegeu o computador". Se preferir não abrir um programa sem assinatura, use os passos com Python abaixo. O [arquivo que monta o programa](.github/workflows/programa.yml) roda no próprio GitHub e pode ser lido.

## Sobre o exemplo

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

O documento pode estar em português ou inglês. No Windows, coloque `texto.docx` na pasta do projeto e rode:

```powershell
.\.venv\Scripts\python.exe -m revisao conferir texto.docx
```

Para abrir a janela, rode `.\.venv\Scripts\python.exe -m revisao janela`. Para guardar a lista, acrescente `--salvar achados.txt`.

Se você tiver os resultados numa planilha, acrescente o CSV e o programa avisa quais números do texto não estão nela:

```powershell
.\.venv\Scripts\python.exe -m revisao conferir texto.docx resultados.csv
```

No macOS e no Linux, comece com `.venv/bin/python`.

Salve o CSV em UTF-8 com cabeçalho. Por exemplo, use `chave;valor` na primeira linha e `media;1,25` na segunda. O programa lê a coluna `valor` ou `value`. Se nenhuma delas existir, considera as células numéricas de todas as colunas. Aceita vírgula, ponto e vírgula ou tabulação como separador. Se usar vírgula para separar colunas, ponha o decimal com vírgula entre aspas.

O conferente procura intervalos invertidos, estimativas fora do IC, porcentagens incompatíveis com n/N, citações sem referência, referências sem citação e marcas de rascunho. Também compara o valor de p com o IC, a soma dos grupos nas tabelas e os números do resumo com os do texto. `§4` é o quarto parágrafo, contando títulos e linhas vazias. ERRO indica uma contradição no próprio documento, como uma estimativa fora do seu IC. Os casos com outra leitura possível saem como AVISO, assim como os números ausentes do CSV. O código de saída é 0 se houver apenas avisos ou nenhum achado, 1 para erros encontrados e 2 para falha de leitura ou entrada inválida.

Num documento novo do Word, digite `1,5 (IC 95% 0,8 a 1,2)` e, em outra linha, `3/10 (40%)`. Salve, feche o Word e rode `conferir`. Devem aparecer dois erros.

O programa reconhece alguns formatos de citação e de intervalo. Pode deixar passar erros ou sinalizar texto correto. Um número presente na coluna errada pode passar. Ele lê notas de rodapé e de fim, mas não lê o cabeçalho e o rodapé das páginas, equações e figuras. Confira os [formatos e limites](METODO.md#conferência-dos-arquivos).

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
