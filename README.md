# Revisão sistemática com agentes de IA

[English](README.en.md) · [Método](METODO.md) · [O que foi testado](ESTADO_BETA.md)

Esta beta local ajuda estudantes e pesquisadores a conferir um manuscrito sem precisar programar. O exemplo parte de um CSV, calcula diferenças médias entre planadores de papel, gera um DOCX e confere o arquivo salvo. A dobra Nuvilha, as pistas, os desfechos e os estudos são fictícios.

O roteiro organiza a revisão humana com apoio de agentes. Um redator corrige o texto. Um conferente volta às fontes sem ver os valores esperados. Dois revisores simulados recebem a mesma versão em sessões separadas. A triagem devolve erros verificáveis ao redator e encaminha escolhas à equipe.

Revisores simulados não substituem revisão por pares. A IA não ratifica decisões. A conferência automática detecta divergências no formato descrito abaixo. Um CSV errado pode gerar um DOCX coerente e igualmente errado.

## Primeiro uso

Instale Python 3.11 ou posterior. Abra o terminal na pasta que contém este arquivo. Copie uma linha por vez. A instalação baixa dependências. Depois disso, o exemplo roda localmente, sem chave de API, R ou conta de IA. Ele recria `saida/resultados.csv` e `saida/manuscrito.docx`. Guarde edições manuais em outro lugar.

### Windows, no PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install ".[teste]"
.\.venv\Scripts\python.exe -m revisao exemplo
```

Se o Windows só reconhecer `py`, use `py -3 -m venv .venv` na primeira linha. Se a instalação falhar por comprimento de caminho, abra o projeto numa pasta com nome curto.

### macOS e Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install ".[teste]"
.venv/bin/python -m revisao exemplo
```

Os comandos para macOS e Linux ainda aguardam teste nesses sistemas. No Linux, pode ser preciso instalar o pacote `venv` da distribuição.

## Como interpretar o resultado

Abra `saida/manuscrito.docx`. A conferência informa a contagem do corpo, as referências e eventuais erros. Para experimentar, altere um valor no DOCX, salve, feche o documento e rode só a conferência. Rodar o exemplo de novo apaga a alteração.

Nos comandos seguintes, use o Python da pasta `.venv` indicado acima no lugar de `python`.

```text
python -m revisao conferir_manuscrito saida/manuscrito.docx saida/resultados.csv exemplo/manuscrito.txt exemplo/revista.toml
python -m revisao contar saida/manuscrito.docx
python -m revisao comparar exemplo/a.csv exemplo/b.csv saida/comparacao.csv
python -m pytest -q
```

A conferência devolve código 0 quando passa, 1 quando encontra problemas e 2 para entrada inválida ou falha de leitura. O comparador cruza estudo e item, mantém evidências lado a lado e deixa a decisão em branco. A ausência de uma chave nos dois arquivos exige comparação com o plano de coleta.

## Como adaptar

- O exercício calcula, por pista, a diferença entre as contagens da dobra e da asa plana. Cada pista tem o mesmo peso. É uma média descritiva, sem metanálise. Para outra pergunta, forneça sua própria análise e um CSV UTF-8 com cabeçalho `chave,valor`. Uma análise em R também pode gerar esse arquivo.
- Use uma chave única com letras minúsculas sem acento ou sublinhado. O valor admite sinal, ponto decimal e porcentagem opcional. O modelo usa `{{chave}}`, pode repetir chaves e deve usar todas. O gerador recusa algarismos digitados no modelo e troca o ponto decimal por vírgula.
- Copie a estrutura de `exemplo/manuscrito.txt`. Cada linha não vazia é um parágrafo. Use `# ` para o título, `## ` para seções e `## Referências` para iniciar a lista final. Cite com letras maiúsculas entre colchetes, como `[LUM]`, e inicie cada referência com a mesma chave.
- O azul `⟦texto⟧` indica etapa humana presumida. O vermelho `[[texto]]` indica nota interna. Ambos bloqueiam a conferência final. Não afirme em preto um ato humano sem comprovante.
- Ajuste `palavras` e `referencias` no TOML da revista. O contador reabre o DOCX e soma tokens separados por espaços com ao menos uma letra ou algarismo no corpo. Inclui azul e números. Exclui título, cabeçalhos de seção, chaves de citação, texto vermelho e bibliografia. A regra pode diferir da contagem do editor de texto ou da revista.

```text
python -m revisao analisar exemplo/estudos.csv saida/resultados.csv
python -m revisao gerar exemplo/manuscrito.txt saida/resultados.csv saida/manuscrito.docx
```

O conferente automático usa a posição de cada campo no parágrafo e compara sinais, casas decimais e ordem. Não interpreta o sentido da frase. Use apenas o formato simples do exemplo. Tabelas e revisões controladas ficam fora do formato. Cabeçalhos de página, rodapés, notas, estilos herdados e números escritos por extenso exigem inspeção própria.

## Quando usar os agentes

Leia [o roteiro](METODO.md) e escolha o papel em [AGENTS.md](AGENTS.md) ou em `.claude/agents/`. As instruções não iniciam agentes nem garantem isolamento. Antes de ver o resultado, registre o que a equipe já sabia, a regra e o teto. Pare quando não restar ponto maior que a IA possa resolver ou quando atingir o teto. Uma discordância de julgamento vai para a equipe e não reabre decisões por conta própria.

O exemplo usa apenas recursos locais após a instalação. Serviços de IA podem consumir franquia ou gerar cobrança. Fontes longas, sessões independentes, novas rodadas e repetições após falhas aumentam o uso. Defina um orçamento e confira as permissões antes de fornecer documentos a um serviço.

## Privacidade e licença

O [guia de contribuição](CONTRIBUTING.md) explica o teste de vazamentos com lista local e o modo público limitado. Nunca envie dados privados para a CI. Código sob MIT e textos sob CC BY 4.0, conforme [LICENSE](LICENSE). Titular e autoria ainda precisam ser preenchidos.
