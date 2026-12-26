# Como conduzir uma rodada

O programa prepara e confere arquivos. A equipe organiza as sessões e decide o que fazer com os achados. Para ensaiar, use os arquivos de `exemplo/`. Para um estudo real, mantenha os materiais em um espaço autorizado e restrinja o acesso de cada papel. Um arquivo ignorado pelo Git ainda pode ser lido por programas locais ou sincronizado com uma nuvem.

## Antes dos resultados

Copie `modelos/` para uma pasta privada por rodada. Registre a pergunta, a busca completa, a seleção, os desfechos e o plano de síntese em [premissas](modelos/premissas.md). Anote o que já se sabia no momento da escolha. Fixe o [critério de parada](modelos/parada.md) com um teto inteiro antes de abrir a análise.

No primeiro exercício fictício, cada pista tem o mesmo peso porque a pergunta é sobre contagens por pista. No segundo, o peso de cada diferença de médias depende da sua precisão. As duas séries são independentes. As regras foram escritas com os dados disponíveis. Não há registro prospectivo deste exercício.

Durante a busca, preserve as consultas e exportações originais. Registre duplicatas, motivos de exclusão e dúvidas na elegibilidade. Peça a dois avaliadores que preencham separadamente uma linha por estudo e item previsto. Compare as respostas e verifique também se ficaram itens ausentes nos dois arquivos. Registre a decisão sobre cada divergência antes de fechar a extração. Guarde a avaliação de risco de viés e o plano de síntese junto da versão dos dados que os fundamenta.

## Cálculos do exemplo

Nos comandos desta página, troque cada `python` pelo executável do ambiente virtual, `.\.venv\Scripts\python.exe` no Windows ou `.venv/bin/python` no macOS e no Linux.

O comando `python -m revisao exemplo` lê `exemplo/estudos.csv` para as contagens e `exemplo/voos.csv` para a metanálise. Em ambos, A representa a dobra e B, a asa plana. Cada linha da segunda planilha descreve um estudo com dois braços independentes. Use o cabeçalho do exemplo, uma chave de estudo por linha, médias na mesma unidade, desvios padrão amostrais, tamanhos dos braços e contagens de eventos. Cada n deve ser inteiro e pelo menos dois. Não repita participantes em várias linhas.

`NR` ou campo vazio exclui a linha inteira dos dois cálculos. A regra conservadora deste exercício pode descartar informações úteis em outros projetos. Uma linha com eventos zero nos dois braços entra só na diferença de médias. O relatório identifica a linha e o motivo. Um valor inválido, como mais eventos que participantes ou dois desvios padrão nulos, interrompe a leitura. A mensagem indica a linha e o campo.

As colunas podem ser separadas por vírgula, ponto e vírgula ou tabulação. Os decimais aceitam ponto ou vírgula. Não use separador de milhar. `1.200` é lido como 1,2 e aparece em "Avisos de leitura" no relatório, porque também pode ser mil e duzentos. O programa recusa valores acima de 10¹², desvios padrão positivos abaixo de 10⁻¹² e braços com mais de um bilhão de participantes.

- A diferença de médias (DM) é A menos B. Somamos as duas variâncias amostrais divididas pelos respectivos tamanhos. O efeito comum usa o inverso dessa soma como peso e o quantil normal para o IC. As linhas individuais do gráfico usam a mesma aproximação normal.
- Para efeitos aleatórios, estimamos τ² por máxima verossimilhança restrita (REML). O programa compara o valor zero com máximos encontrados por busca numérica. O peso é o inverso da variância da DM acrescida de τ². O I² é calculado a partir do Q de Cochran e limitado abaixo por zero.
- Com k estudos, a variância de Hartung-Knapp é a média ponderada dos desvios quadráticos em torno da DM combinada, dividida por k − 1. Usamos a distribuição t com k − 1 graus de liberdade. Para a predição somamos τ² a essa variância antes de tirar a raiz. Seguimos a convenção de `predict` do ajuste em `tests/referencia.R`. Todos os intervalos são bilaterais de 95%.
- O ajuste de Hartung-Knapp não tem correção adicional. Com diferenças idênticas o intervalo pode ter largura zero. Com dois estudos pode ser muito amplo. A predição só aparece com três ou mais estudos e é incerta com poucos dados.
- A razão de riscos (RR) compara A com B pelo método de Mantel-Haenszel. O IC usa a escala logarítmica. Um zero em apenas um braço de um estudo não exige somar uma constante. Se faltar evento em todo um braço do conjunto, não emitimos RR com IC.

Cada medida exige ao menos dois estudos elegíveis. O relatório repete os cálculos sem uma linha por vez, inclusive quando a retirada impede a síntese. A retirada de um estudo com zero duplo deixa a RR inalterada. O CSV usa duas casas decimais nas estimativas. Um efeito muito pequeno pode aparecer nele como 0.00. O relatório guarda até dez algarismos significativos. A comparação com R usa os números antes do arredondamento.

Para calcular apenas a metanálise, use `python -m revisao metanalise exemplo/voos.csv saida/voos/resultados.csv`. Escolha uma pasta nova. O comando escreve também `relatorio.txt` e, se houver estudos, `floresta.svg` e `floresta.png` na mesma pasta. Se um desses quatro nomes já existir, nada é gravado, a não ser que você acrescente `--sobrescrever`. A regra vale também para `analisar`, `gerar` e `comparar`. Só `exemplo` substitui os próprios arquivos em `saida/`. O SVG guarda os textos do gráfico. O PNG permite inserir a figura no DOCX. Para repetir só as contagens do exercício original, use os dois comandos abaixo.

```text
python -m revisao analisar exemplo/estudos.csv saida/contagens.csv
python -m revisao gerar exemplo/manuscrito.txt saida/contagens.csv saida/contagens.docx
```

## Conferência dos arquivos

Com modelo, o gerador usa CSV UTF-8 com cabeçalho `chave,valor`. Use chaves únicas com letras minúsculas sem acento ou sublinhado. Escreva os números com ponto decimal e sinal ou porcentagem quando necessários. O modelo usa `{{chave}}`, admite repetições e deve usar todas as chaves. O programa recusa algarismos digitados no modelo e troca ponto por vírgula no DOCX.

Em `exemplo/sintese.txt`, cada linha não vazia corresponde a um parágrafo, uma linha de tabela delimitada por `|` ou à figura `!floresta`. A figura exige `floresta.png` ao lado do CSV. Use `# ` para o título e `## ` para seções. Termine com `## Referências` e uma entrada por linha, com chaves como `[LUM]`. O conferente compara números por posição, linhas da tabela e bytes do PNG. Não recalcula a figura a partir dos estudos nem percebe mudanças de palavras.

Ajuste `palavras` e `referencias` no TOML da revista. O contador reabre o DOCX e soma palavras separadas por espaços com ao menos uma letra ou algarismo no corpo. Inclui números e texto azul. Exclui títulos, tabelas, chaves de citação, texto vermelho e referências. A contagem pode diferir da adotada pela revista.

Sem modelo, `conferir` lê parágrafos, tabelas, caixas de texto e controles de conteúdo. ERRO indica uma contradição que o próprio trecho comprova. AVISO indica um ponto a conferir. O programa tenta outras leituras antes de acusar um erro. Em `1.234`, por exemplo, considera o ponto como decimal e como milhar.

| O que é conferido | Exemplos que geram erro | Quando vira aviso |
| --- | --- | --- |
| Estimativa e IC com nível | `DM −3,1 (IC 95% −2,3 a 0,4)`, `RR 1.5 (95% CI from 0.8 to 1.2)`, `foi 1,5 m a mais (IC 95% 0,8 a 1,2)` | Falta a sigla ou o nível do IC, a unidade muda, há vários intervalos ou não está claro qual número é a estimativa |
| Limites do IC | `IC 95% 1,2 a 0,8` | O trecho seguinte muda o sentido do intervalo |
| Contagem e porcentagem | `3/10 (40%)`, `3 de 10 (40%)`, `40% (3/10)` | n maior que N, porcentagem truncada, escore, dose, razão ou possível data |
| Colunas de tabela | `RR (IC 95%)` com `1,5 (0,8 a 1,2)`, `Estimativa` ao lado de `IC 95%`, `n/N` ao lado de `%` | O cabeçalho não diz qual é a medida |
| Citação sem referência | `[9]`, `[2–4]`, `[LUM]` e `Souza et al. (2021)` ausentes da lista | `(9)`, `(Souza, 2021)`, `[9]` no meio da frase ou lista com linhas não reconhecidas |
| Referência sem citação | Entrada com número ou sigla nunca citada | Entrada por autor e ano, documento com notas de rodapé, título Bibliografia |
| Valor de p | `valor de p = 1,2` | `p = 0,000`, `p = 1,2`, ou p que contradiz o IC 95% de uma medida nomeada |
| Soma dos grupos na tabela | `20 (38,5%)`, `25 (52,1%)` e total `47 (47,0%)`, se os n do cabeçalho somam o total | Células sem o sinal de porcentagem |
| Contagem e total | | `70 de 60 participantes`, `Dos 120 participantes, 45 (47,5%)`, célula que não corresponde ao `n = 200` do cabeçalho |
| Centro do IC | | `RR 2,40 (IC 95% 1,20 a 2,70)`, com a estimativa longe do meio do intervalo |
| Resumo e texto | | Número com casa decimal ou porcentagem que só aparece no resumo |
| Revisões e comentários | Controle de alterações ou comentário ainda aberto | |
| Marcas de rascunho | `[[rever]]`, `[inserir valor]`, `TODO:`, `???`, `XXX pacientes`, `XX%`, `n = XX`, `X,X` | `XX pistas`, texto em vermelho ou azul, `None`, `placeholder`, `(completar)` |

A porcentagem pode diferir da fração em até meia unidade da última casa. Uma data escrita como `3/10` e seguida de uma porcentagem entre parênteses pode ser tomada por contagem. O aviso de número ausente compara valores sem distinguir unidade, sinal de porcentagem ou zeros finais.

Separe a bibliografia com o título Referências ou References. O título pode ter número. A lista pode usar `[1]`, `1.`, `(1)`, `[LUM]`, a numeração automática do Word ou autor e ano. Ela termina em outro título, numa tabela ou numa legenda, e o que vem depois é conferido normalmente. Citações por autor são ligadas à entrada que contém o sobrenome e o ano. Sem uma lista reconhecida, sai um único aviso.

O programa lê as notas de rodapé e de fim que têm chamada no texto e conta as notas pela ordem das chamadas. Se a numeração do Word recomeçar a cada página ou seção, o número do achado será diferente. Quando a nota traz uma referência completa, com ano e páginas ou DOI, os números dela não são procurados no CSV. O programa não lê o cabeçalho e o rodapé das páginas, equações nem imagens. O texto com realce sai como aviso, como o colorido. Frases divididas entre parágrafos exigem revisão humana. Ele recusa arquivos com mais de 3 milhões de caracteres, 30 MB de XML ou 500 MB no total depois de descompactados. Para guardar a lista de achados, acrescente `--salvar achados.txt` ao comando.

Nos achados, `§` indica a posição do parágrafo no documento, contando títulos e linhas vazias. Nas razões, o centro do IC é calculado na escala logarítmica. Intervalos exatos, por bootstrap ou por perfil podem ser assimétricos sem erro. O valor de p também pode vir de um teste diferente do que gerou o IC. Por isso essas duas contas nunca geram ERRO.

## Entrega de arquivos por papel

No Claude Code, os modelos ficam em `.claude/agents/`. As skills `preparar-rodada` e `fechar-rodada` orientam a coordenação. No Codex, use a tabela de `AGENTS.md`. Para trabalhar manualmente, copie apenas a instrução do papel, sem o cabeçalho de configuração, para uma sessão nova. Um pedido possível é "Atue como conferente. Use apenas os arquivos deste pacote e devolva a planilha preenchida."

1. O orquestrador registra o inventário e a versão de cada pacote no [diário](modelos/diario.md). O redator recebe o modelo, as regras e as correções autorizadas. Gera o DOCX e confere os arquivos.
2. O conferente recebe fontes, regras, uma lista de ocorrências sem valores e [a planilha vazia](modelos/conferencia.csv). Para ensaiar, entregue apenas o CSV de estudos fictícios, a regra da média e a lista de campos estudos, aros e alvos. Oculte o CSV de resultados, o código do cálculo, os testes, o DOCX e as conversas. Cada ocorrência precisa de origem, unidade e cálculo independente.
3. Depois de fechar a extração, a coordenação confronta cada ocorrência com a fonte, o CSV e o DOCX. Registra a comparação, inclusive ausências e sinais trocados. Em caso de erro demonstrável, pede correção e repete a parte afetada. Concordância entre DOCX e CSV não detecta erro comum na origem.
4. Entregue a mesma versão corrigida e os mesmos materiais de apoio a A e B. Use sessões novas, diretórios separados e sem acesso aos pareceres ou ao histórico. Cada um devolve um parecer fechado. Se o isolamento falhar, documente a ocorrência e refaça a etapa em outro contexto.
5. A triagem abre os dois pareceres, reúne duplicatas e aplica [as regras de classificação](modelos/triagem.md). Se A e B preferem critérios diferentes e ambos são defensáveis, encaminhe a escolha à equipe. Preserve a regra vigente no [registro de decisões](modelos/decisoes.md). Uma preferência nova de um agente não revoga o que já foi decidido.
6. Aplique o critério escrito antes da análise. Mesmo depois da parada, confira [as pendências](modelos/pendencias.md), o texto e o arquivo de entrega. Um parecer simulado pode continuar sugerindo mudanças em todas as rodadas.

A separação é operacional. Uma instrução de papel não bloqueia acesso a arquivos. Se um serviço compartilhar memória ou se a equipe não puder limitar o acesso, declare essa limitação e não descreva a conferência como cega.

## Marcações no rascunho

`⟦A seleção foi confirmada pela equipe.⟧` fica em azul. O exemplo representa uma etapa presumida. Só retire os delimitadores e mantenha a afirmação se houver registro de que ocorreu. Se necessário, retire a frase e mantenha a tarefa pendente. `[[Verificar a fonte antes de circular.]]` fica em vermelho. Resolva a nota e remova-a. A conferência final bloqueia as duas cores. Nenhum teste confirma que uma ação humana ocorreu.

## Retomada depois de uma interrupção

Use uma pasta inédita por rodada e etapa. No exemplo abaixo o comando filho só conta palavras. Troque os dois `python` pelo executável do ambiente virtual, inclusive o que vem depois de `--`.

```text
python -m revisao retomar --pasta .trabalho/rodada-a/contagem --tentativas 3 --espera 60 --prazo 1800 -- python -m revisao contar saida/manuscrito.docx
```

O processo cria `execucao.lock` com seu identificador e registra início, falha, tempo esgotado ou conclusão em `log.jsonl`. O limite de tentativas persiste entre execuções. A espera e o prazo de cada tentativa são em segundos. Código zero marca a etapa como concluída. Outra chamada na mesma pasta não executa o comando de novo.

Para um agente, escolha um comando local autorizado que releia o diário do papel e devolva zero somente após validar o produto. O laço repete falhas, inclusive limites de uso comunicados com código diferente de zero. Não interpreta mensagens do provedor nem recupera uma sessão por conta própria. Não o use com comandos que fazem envios, cobranças ou alterações irreversíveis ao serem repetidos.

Crie o arquivo vazio `PARAR` na pasta da etapa para impedir a próxima tentativa. A execução em curso segue até terminar ou atingir o prazo. Após uma queda abrupta, confira o identificador da trava, os processos filhos e o último produto. Só remova a trava se não houver processo ativo. Retire `PARAR` quando for seguro continuar. Reutilize a mesma pasta e comando para a mesma etapa.
