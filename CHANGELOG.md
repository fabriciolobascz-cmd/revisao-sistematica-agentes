# Histórico de alterações

## 0.3.0-beta (26/12/2026)

Novidades

- O programa ganhou uma janela, com o comando `janela`. Quem usa Windows pode baixar o `ConferirArtigo-Windows.zip` na página de versões, sem instalar o Python.
- A planilha CSV passou a ser opcional em `conferir`. Sem ela, só fica de fora a procura dos números do texto nos resultados.
- `--salvar achados.txt` grava a lista de achados num arquivo que abre certo no Bloco de Notas. O `>` do PowerShell 5.1 pode estragar os acentos.
- Contas novas. Saem como ERRO `valor de p = 1,2` e linhas de tabela em que os grupos não somam o total. Saem como AVISO p que contradiz o IC 95%, estimativa longe do centro do IC, `p = 1,2`, `70 de 60 participantes`, `p = 0,000`, porcentagem que não corresponde ao `n = 200` do cabeçalho, `Dos 120 participantes, 45 (47,5%)` e número do resumo que não aparece no texto.
- Reconhece mais diferenças em palavras, como `redução de 4,2 m (IC 95% ...)` e `0.8 cm taller at 12 months (95% CI ...)`.
- As mensagens de rascunho mostram o trecho. Os avisos de cor e de números fora do CSV ficaram agrupados.

Correções

- Menos alarmes e omissões com `XX` em códigos, séculos, volumes, cromossomos e casas decimais, como `69,XX`.
- `conferir_manuscrito` aprovava documentos com notas, cabeçalho, campos ou equações que ele não lê. Agora recusa.
- `comparar` grava como texto as respostas que o Excel executaria como fórmula.
- `retomar` encerra também os processos filhos no fim do prazo, recusa uma pasta usada com outro comando e avisa se o registro estiver danificado.
- A busca de privacidade ignorava partes internas do DOCX com extensão em maiúsculas ou binárias. Agora lê ou acusa.
- Efeitos entre −0,005 e zero apareciam como `-0,00` nas tabelas e no gráfico.
- Documentos com milhares de estilos encadeados não travam mais. Linhas vazias no fim do CSV são ignoradas.

## 0.2.1-beta (26/12/2026)

- `conferir` passou a comparar com o IC as diferenças escritas em palavras, como `1,5 m a mais (IC 95% 0,8 a 1,2)`, `2 dias menor` e `3 points higher`. Aceita `1,5 m a menos` com limites negativos. Se houver texto como "que o controle" antes do IC, ou se a diferença estiver em porcentagem, o achado sai como AVISO.
- `XX` no lugar de um número passou a ser acusado. `XX%`, `n = XX`, `XX pacientes` e `X,X` saem como ERRO, e `XX pistas` como AVISO. Século XX, XX Congresso e cromossomos XX não geram achado.
- `conferir` passou a ler as notas de rodapé e de fim. Os achados indicam o número da nota, como "nota de rodapé 2". Uma citação que só aparece numa nota também conta.
- Os READMEs ganharam uma demonstração na abertura.

## 0.2.0-beta (26/12/2026)

- O exemplo passou a calcular a diferença de médias e a razão de riscos em estudos fictícios, com relatório de exclusões e retirada de um estudo por vez. A tabela e o gráfico entram no DOCX.
- O conferente com modelo agora verifica tabelas e a figura. O comando `conferir` aceita DOCX e CSV sem modelo em português ou inglês.
- Os testes comparam seis conjuntos e cinco retiradas com referências geradas em R. A CI inclui Windows, macOS e Linux com Python 3.11 e 3.13.
- `analisar`, `metanalise`, `gerar` e `comparar` deixaram de substituir arquivos existentes. A opção `--sobrescrever` autoriza a troca. Todas as saídas são verificadas antes da primeira gravação.
- O conferente sem modelo separa contradições (ERRO) de dúvidas (AVISO). Médias com desvio padrão, escalas, anos, datas e pressão arterial não geram mais erros de citação ou de porcentagem.
- Ele passou a ler caixas de texto, controles de conteúdo, listas numeradas pelo Word e o que vem depois das referências. Reconhece mais formatos de IC, de contagem e de citação por autor.
- Arquivos DOCX danificados, com senha ou grandes demais recebem uma mensagem em português. As mensagens sobre CSV indicam a linha, o campo e o que fazer. Os CSVs aceitam ponto e vírgula e tabulação.
- A metanálise avisa quando `1.200` pode ser milhar e recusa valores extremos. O gráfico mostra o ano dos estudos com nomes longos.
- A saída redirecionada usa UTF-8 no Windows. Os testes funcionam também na pasta extraída do ZIP, sem Git.
- Os textos sob CC BY 4.0 têm um arquivo de licença próprio. As dependências têm limite superior de versão. Os agentes revisores só podem ler e buscar arquivos.
- Atualizamos autoria, licenças, citação, guias de uso e modelos de issue. O instalador Python normaliza a versão para `0.2.0b0`.

## 0.1.0-beta (26/12/2026)

A primeira versão incluiu o roteiro, formulários de decisão, modelos para Claude Code e Codex, o exercício de contagens, comparação de avaliadores, retomada com trava, testes de falhas e busca de vazamentos.
