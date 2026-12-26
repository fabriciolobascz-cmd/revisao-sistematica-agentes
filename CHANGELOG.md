# Histórico de alterações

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
