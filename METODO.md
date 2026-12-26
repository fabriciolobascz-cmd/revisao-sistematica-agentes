# Como conduzir uma rodada

O programa prepara e confere arquivos. A equipe organiza as sessões e decide o que fazer com os achados. Para ensaiar, use os arquivos de `exemplo/`. Para um estudo real, mantenha os materiais em um espaço autorizado e restrinja o acesso de cada papel. Um arquivo ignorado pelo Git ainda pode ser lido por programas locais ou sincronizado com uma nuvem.

## Antes dos resultados

Copie `modelos/` para uma pasta privada por rodada. Registre a pergunta, a busca completa, a seleção, os desfechos e o plano de síntese em [premissas](modelos/premissas.md). Anote o que já se sabia no momento da escolha. Fixe o [critério de parada](modelos/parada.md) com um teto inteiro antes de abrir a análise.

Por exemplo, no exercício fictício, cada pista recebe o mesmo peso e a diferença segue a ordem dobra menos asa plana. A justificativa é que a unidade de interesse é a pista. Essa é uma ilustração escrita com os dados disponíveis. Não há registro prospectivo deste exercício.

Durante a busca, preserve as consultas e exportações originais. Registre duplicatas, motivos de exclusão e dúvidas na elegibilidade. Peça a dois avaliadores que preencham separadamente uma linha por estudo e item previsto. Compare as respostas e verifique também se ficaram itens ausentes nos dois arquivos. Registre a decisão sobre cada divergência antes de fechar a extração. Guarde a avaliação de risco de viés e o plano de síntese junto da versão dos dados que os fundamenta.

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

`⟦A seleção foi confirmada pela equipe.⟧` fica em azul. O exemplo representa uma etapa presumida. Só retire os delimitadores e mantenha a afirmação se houver registro de que ocorreu. Se necessário, retire a frase e mantenha a tarefa pendente. `[[Verificar a fonte antes de circular.]]` fica em vermelho. Resolva a nota e remova-a. A conferência final bloqueia as duas cores. Nenhum teste pode confirmar por si só que uma ação humana ocorreu.

## Retomada depois de uma interrupção

Use uma pasta inédita por rodada e etapa. No exemplo abaixo o comando filho só conta palavras. Nos comandos dos guias, troque `python` pelo executável do ambiente virtual.

```text
python -m revisao retomar --pasta .trabalho/rodada-a/contagem --tentativas 3 --espera 60 --prazo 1800 -- python -m revisao contar saida/manuscrito.docx
```

O processo cria `execucao.lock` com seu identificador e registra início, falha, tempo esgotado ou conclusão em `log.jsonl`. O limite de tentativas persiste entre execuções. A espera e o prazo de cada tentativa são em segundos. Código zero marca a etapa como concluída. Outra chamada na mesma pasta não executa o comando de novo.

Para um agente, escolha um comando local autorizado que releia o diário do papel e devolva zero somente após validar o produto. O laço repete falhas, inclusive limites de uso comunicados com código diferente de zero. Não interpreta mensagens do provedor nem recupera uma sessão por conta própria. Não o use com comandos que fazem envios, cobranças ou alterações irreversíveis ao serem repetidos.

Crie o arquivo vazio `PARAR` na pasta da etapa para impedir a próxima tentativa. A execução em curso segue até terminar ou atingir o prazo. Após uma queda abrupta, confira o identificador da trava, os processos filhos e o último produto. Só remova a trava se não houver processo ativo. Retire `PARAR` quando for seguro continuar. Reutilize a mesma pasta e comando para a mesma etapa.
