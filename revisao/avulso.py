"""Conferência local de manuscritos sem modelo, por padrões de texto.

ERRO fica para contradições que o próprio trecho comprova. Se houver outra
leitura possível, o achado sai como AVISO.
"""
import csv
import re
import unicodedata
from dataclasses import dataclass, field
from decimal import Decimal
from itertools import product

from .arquivos import abrir_csv, abrir_docx
from .leitor import Tabela, ler_blocos, notas_citadas, qn

# Números. Os limites de tamanho evitam lentidão com sequências enormes.
DIG = (r"(?:\d{1,3}(?:\.\d{3})+,\d{1,12}|\d{1,3}(?:,\d{3})+\.\d{1,12}|"
       r"\d{1,3}(?:\.\d{3}){2,5}|\d{1,3}(?:,\d{3}){2,5}|"
       r"\d{1,3}(?: \d{3}){1,4}(?:[.,]\d{1,12})?|\d{1,15}(?:[.,]\d{1,12})?|[.,]\d{1,12})")
FIM_N = r"(?!\d)(?![.,]\d)"
INICIO_N = r"(?<![\w^])(?<!\d[.,])"
SINAL = r"(?:[+\-–]\s?)?"
VALOR = re.compile(rf"(?:(?<![\w%)\]])[+\-–])?{INICIO_N}{DIG}{FIM_N}\s*%?")
TEMPO = (r"horas?|hours?|h|min|minutos?|minutes?|dias?|days?|semanas?|weeks?|meses|m[eê]s|"
         r"months?|anos?|years?")
UNIDADE = (r"(?:%|(?:pontos percentuais|percentage points|p\.p\.|pp|"
           r"[mkµμndp]?(?:mol|g|L|l|m|Eq|IU|UI|U)|cm|mm|mmHg|bpm|ms|kcal|pontos?|points?|"
           rf"vezes|times|fold|mil|milh[õo]es|milhão|million|{TEMPO})(?:\^?[²³23])?"
           r"(?:/(?:[mkµμd]?(?:L|l|g|mol|m)|h|min|dia|day|ano|year)(?:\^?[²³23])?){0,2}(?!\w))")

# Intervalos de confiança.
SIGLA = r"(?:ICs?|CIs?)"
NOME = r"(?i:intervalos? de confiança|confidence intervals?|confidence limits)"
NIVEL = r"(?:8|9)\d(?:[.,]\d{1,2})?\s*%"
SEPARA = r"(?:(?i:to|a|até|e|and)(?![^\W\d_])|;|,(?=\s)|[–—-])"
COM_NIVEL = (rf"(?:(?:{SIGLA}|{NOME})\s*,?\s*\(?(?:(?i:de|a|at)\s*)?{NIVEL}\)?|"
             rf"{NIVEL}\s*(?:(?i:de)\s*)?(?:{SIGLA}|{NOME})(?!\w)"
             rf"(?!\s*(?:(?i:de)\s*)?{NIVEL}(?!\s*{SEPARA})))")
ROTULO = rf"(?:(?P<nivel>{COM_NIVEL})|(?P<nome>{NOME})|(?P<sigla>{SIGLA}))(?!\w)"
FAIXA = (rf"(?P<inf>{SINAL}{DIG}){FIM_N}\s*(?P<uinf>{UNIDADE})?\s*(?P<sep>{SEPARA})\s*"
         rf"(?P<sup>{SINAL}{DIG}){FIM_N}")
CONECTIVO = (r"\s*[:=,;—]?\s*(?P<con>(?i:de|from|entre|between|of|was|were|foi(?: de)?|foram(?: de)?|"
             r"é(?: de)?|is|vari(?:ou|ando) de|rang(?:ed|ing) from)(?!\w))?\s*[\[(]?\s*")
INTERVALO = re.compile(rf"(?<!\w){ROTULO}{CONECTIVO}{FAIXA}")
SO_ROTULO = re.compile(rf"(?<!\w){COM_NIVEL}")
SEM_ROTULO = re.compile(rf"[\[(]\s*{FAIXA}\s*%?\s*[\])]")
ESTATISTICA = re.compile(
    r"(?:^|[\s;,(\[])[;,(\[\s]*(?:(?i:p(?:[\s-]*(?:valor|value))?|valor de p)|[nNkKtzZFQ]|gl|df|"
    r"I\^?[²2]?|DP|EP|SD|SE)\s*(?:[=<>≤≥]\s*[<>]?|(?<=[DS][PDE])\s|(?<=EP)\s)\s*"
    rf"{SINAL}{DIG}{FIM_N}\s*%?\s*[;,]?\s*$")
ESTIMATIVA = re.compile(
    rf"(?P<sinal>[+\-–]\s?)?{INICIO_N}(?P<est>{DIG}){FIM_N}\s*(?P<un>{UNIDADE})?\s*"
    r"(?P<abre>[,;:]?\s*[(\[]?\s*(?i:(?:com|with|e|and)\s+)?(?i:(?:um|a|o|the)\s+)?)$")
# Diferenças em palavras, como "1,5 m a mais (IC 95% ...)" e "2 days longer (95% CI ...)".
COMPARACAO = (r"(?i:a (?:mais|menos)|(?:mais|menos)(?: (?!que\b|do\b|de\b)[^\W\d_]+)?|maior(?:es)?|"
              r"menor(?:es)?|superior(?:es)?|inferior(?:es)?|(?:more|less)(?: (?!than\b)[^\W\d_]+)?|"
              r"fewer|higher|lower|greater|larger|smaller|longer|shorter|faster|slower|farther|further|"
              r"earlier|later|older|younger|heavier|lighter|better|worse)(?!\w)")
ALVO = (r"(?i:que|do que|than|em relação|compared|versus|vs\.?|de|of|no|na|nos|nas|in|on|for|com|with|"
        r"para|entre|among)(?: [^\W\d_]+(?:-[^\W\d_]+)*){1,9}")
COMPARADA = re.compile(
    rf"(?P<sinal>[+\-–]\s?)?{INICIO_N}(?P<est>{DIG}){FIM_N}\s*(?P<un>{UNIDADE})?\s*{COMPARACAO}"
    rf"(?P<alvo> {ALVO})?\s*[,;:]?\s*[(\[]?\s*(?i:(?:com|with)\s+)?(?i:(?:um|a|o|the)\s+)?$")
# Verbos que introduzem a diferença. Sem um deles, o número pode ser outra coisa.
VERBO = re.compile(r"(?i)(?<!\w)(?:foi|foram|was|were|is|é|[^\W\d_]+(?:ou|aram|eram|iram|eu|iu|ed)|"
                   r"flew|ran|took|had|teve|spent|slept|lost|grew|fell|rose)(?: de)?\s*$")
FAIXA_ANTES = re.compile(rf"\d\s*(?:{UNIDADE})?\s*(?:{SEPARA}|(?i:ou|or))\s*$")
SIGLAS_EFEITO = r"(?:a?RR|RRa|a?OR|ORa|a?HR|HRa|RC|RP|DMP|DMS|DM|SMD|WMD|MD|RD|IRR)"
NOMES_EFEITO = (
    r"(?i:risk ratio|odds ratio|hazard ratio|rate ratio|relative risk|risco relativo|"
    r"raz[ãa]o de (?:riscos?|chances|preval[êe]ncias?|taxas|azares)|"
    r"(?:mean|risk|standardi[sz]ed mean) difference|diferença(?: m[ée]dia| (?:de|entre as) m[ée]dias)?|"
    r"difference|m[ée]dia|mean|estimativa|estimate|proporção|proportion|preval[êe]ncia|prevalence)")
EFEITO = rf"(?:{SIGLAS_EFEITO}|{NOMES_EFEITO})"
RECHEIO = (r"(?:[\s,:=()]|(?i:de|of|was|were|is|foi|foram|é|ajustad[oa]|adjusted|combinad[oa]|"
           r"pooled|global|overall)(?!\w))*")
FORTE = re.compile(rf"(?<!\w){EFEITO}(?!\w){RECHEIO}[+\-–]?\s*$|"
                   r"(?<!\w)(?i:foi|foram|was|were|is|é)(?:\s+(?i:de|of))?\s*$")
APOS_EFEITO = re.compile(rf"(?<!\w){EFEITO}(?!\w){RECHEIO}$")
TIPO_DM = re.compile(r"(?<!\w)DM\s*$")
OUTRA_ESCALA = re.compile(r"(?i)\b(?:log|ln|nnt|nnh)\b")
# Números que costumam indicar tempo, grupo ou figura, e não a estimativa.
FORA = re.compile(
    r"(?i)(?:^|\W)(?:em|in|at|ap[óo]s|after|aos?|às|por|per|para|cada|week|semana|dia|day|m[êe]s|"
    r"month|grupos?|groups?|estudos?|stud(?:y|ies)|ensaio|trial|tabela|table|figura|figure|fase|"
    r"phase|sd|se|dp|ep|tipo|type|idade|age|n)\s*$|[±/×*]\s*$")

# Frações com porcentagem.
INTEIRO = r"(?:\d{1,3}(?:[., ]\d{3}){1,3}|\d{1,9})"
PESSOAS = (r"(?:\s+(?i:pacientes?|patients?|participantes?|participants?|casos?|cases?|indivíduos|"
           r"pessoas|people|mulheres|women|homens|men|crianças|children|adultos|adults|estudos|studies))?")
FRACAO = (rf"(?<![\w/^+\-–])(?<!\d[.,])(?P<n>{INTEIRO})\s*(?P<liga>/|(?i:de|out of|of)\s)\s*"
          rf"(?P<total>{INTEIRO})(?![\w/^]|[.,]\d){PESSOAS}")
PERCENTUAL = r"(?<![\w/^+\-–])(?<!\d[.,])(?P<p>\d{1,3}(?:[.,]\d{1,6})?|[.,]\d{1,6})\s*%"
LIGACAO = r"\s*(?P<sep>[(\[,;:=])\s*"
PARES = [re.compile(a + LIGACAO + b) for a, b in ((FRACAO, PERCENTUAL), (PERCENTUAL, FRACAO))]
OUTRO_SENTIDO = re.compile(
    r"(?i)(?:\b(?:escores?|scores?|notas?|dor|pain|vis(?:ão|ion)|acuidade|acuity|pa|pas|bp|"
    r"press(?:ão|ure)|fase|phase|proporç(?:ão|ões)|proportions?|raz(?:ão|ões)|ratios?|relação|"
    r"diluiç(?:ão|ões)|dilutions?|odds|chances?|data|date|semana|week|dias?|days?|grau|grade|eva|"
    r"vas|nrs|glasgow|apgar|escalas?|scales?|parte|part|tabela|table|figura|figure|página|page|"
    r"etapa|step|estudo|study|item|estágio|stage|redução|reduziu|queda|caiu|diminui(?:u|ção)|"
    r"doses?|soluç(?:ão|ões)|solutions?|concentraç(?:ão|ões)|concentrations?|comprimidos?|tablets?|"
    r"aument(?:o|ou)|reduc(?:tion|ed)|increased?|decreased?|poder|power|cerca|aproximadamente|"
    r"quase|about|around|nearly|approximately|almost|até|over|mais|menos|more|less|least|ic|ci)\b"
    r"|I\^?[²2])(?:\W+\w+){0,2}\W*$|[<>≤≥~≈]\s*$")

# Palavras e pontuação que costumam anteceder uma contagem de pessoas ou eventos.
CONTAGEM = re.compile(
    r"(?i)(?:^|[.;:,(\[]|\b(?:em|in|houve|foi|foram|eram|was|were|had|tiveram|pacientes|patients|"
    r"participantes|participants|casos|cases|eventos|events|pessoas|people))\s*$")
CONTAGEM_DE = re.compile(r"(?i)\b(?:de|of)\s*$")
INICIO_DATA = re.compile(r"(?:^|[.;]\s*)(?:Em|On|In)\s*$")

# Citações e lista de referências.
TITULO_LISTA = re.compile(
    r"(?i)(?:(?:\d+(?:\.\d+)*|[ivx]+)\s*[.):–-]?\s+)?(?P<nome>refer[êe]ncias(?: bibliográficas)?|"
    r"references|bibliography|bibliografia)\s*:?")
FIM_LISTA = re.compile(
    r"(?i)(?:(?:tabela|table|quadro|figura|figure|fig\.|anexo|ap[êe]ndice|appendix|annex)\s*[\dA-Z]*\b|"
    r"legendas?\b|(?:supplementary|supporting|material suplementar|agradecimentos|acknowledg|"
    r"financiamento|funding|conflitos? de interesse|conflicts? of interest))")
NUMERADA = re.compile(r"(?:\[(\d{1,4})\]|\((\d{1,4})\)|(\d{1,4})[.)](?!\d)|(\d{1,3})\s+(?=[A-ZÀ-Ý]))\s*(?=\S)")
COM_SIGLA = re.compile(r"\[([A-Z][A-Z0-9_]*)\]\s*(?=\S)")
ANO = r"(?:19|20)\d{2}"
FAIXA_REF = r"\d{1,4}(?:\s*[-–—]\s*\d{1,4})?"
CHAVE = rf"(?:[A-Z][A-Z0-9_]*|{FAIXA_REF})"
COLCHETES = re.compile(rf"\[\s*({CHAVE}(?:\s*[,;]\s*{CHAVE})*)\s*\]")
PARENTESES = re.compile(rf"\(\s*({FAIXA_REF}(?:\s*[,;]\s*{FAIXA_REF})*)\s*\)")
ELEVADO = re.compile(r"\^(\d{1,3}(?:\s*[,;–—-]\s*\d{1,3})*)")
SOLTAS = re.compile(r"[\[(^][^\[\]()^]{1,200}|\b(?i:ref(?:s|er[êe]ncias?|erences?)?)\.?\s*\d[\d\s,;–e-]*")
SOBRENOME = r"[A-ZÀ-Ý][^\W\d_]*(?:[-'’][^\W\d_]+)*"
AUTOR = re.compile(
    rf"(?<!\w)(?P<nomes>{SOBRENOME}(?:(?:\s*[;,&]\s*|,?\s+(?:e|and|&)\s+){SOBRENOME}){{0,7}})"
    rf"(?:(?P<etal>\s*[,;]?\s*(?:(?i:et al)\.?|e col\.|e colaboradores))\s*(?:,\s*|\(\s*)?|"
    rf"\s*(?:,\s*|\(\s*))(?P<ano>{ANO})[a-z]?(?!\w)")
OBRA = re.compile(r"(?i)\bdoi\b|https?://|\b\d+\s*\(\d+\)\s*:|\b(?:19|20)\d{2};\s*\d|\bpp?\.\s*\d")
ABREVIATURAS = set("DP SD SE EP IC CI IIQ IQR OR RR HR MD DM N K NA NR SIC ECR RCT".split())
CONTEXTO = re.compile(
    r"(?i)(?:\b(?:iiq|iqr|dp|sd|range|faixa|escalas?|scales?|escores?|scores?|variação|variando|"
    r"amplitude|intervalo|interval|m[íi]n|m[áa]x|dor|pain|notas?|grau|grade|itens|item|items|"
    r"equaç(?:ão|ões)|equations?|eq|quest(?:ão|ion)|passo|step|fórmula|mediana|median|likert|"
    r"concentração|concentration|dose|nível|level|idades?|ages?|aged|etári[ao]s?|exceto|except|"
    r"entre|between|anos|years|cap[íi]tulos?|chapters?|seç(?:ão|ões)|sections?|salas?|rooms?|"
    r"códigos?|codes?|lotes?|lots?|siglas?|abreviaturas?|abbreviations?|notas?|notes?|vers(?:ão|ion)|"
    r"figuras?|figures?|tabelas?|tables?|quadros?|anexos?|apêndices?|appendix)\b(?:\W+\w+){0,4}\W*|"
    rf"\d\s*(?:{UNIDADE})?\s*)$")

# Marcas de rascunho.
CERTAS = re.compile(
    r"\[\[(?!\s*[\d+\-–])|⟦|⟧|\{\{\s*\w|�|\?{3}|\bFIXME\b|\bXXXX+\b|"
    r"\[(?i:inserir|preencher|revisar|citar|pendente|citation needed)\b|"
    r"\[(?i:insert)\b(?!\s+(?:size|length))|"
    r"(?:^|[.;:!?(\[\])]\s*)TODO\s*(?::|[.!)\]]*\s*$)|"
    r"(?:^|[=:(]\s*|(?i:valor|value)\s+)(?:TBD|NaN)\s*[.)]*\s*$|"
    r"^XXX$|\bXXX\s*(?:%|(?i:pacientes|patients|participantes|participants|casos|estudos|studies)\b)")
TALVEZ = re.compile(
    r"\b(?:TODO|TBD|NaN|XXX)\b|^None$|"
    r"\b(?i:a preencher|to be filled|placeholder|inserir aqui)\b|"
    r"\((?i:completar|inserir|preencher|verificar|conferir)\)")
# XX no lugar de um número. XX também é numeral romano e par de cromossomos.
XX_NUMERO = re.compile(
    rf"\bXX\s*%|\bX{{1,3}},X{{1,3}}\b|\b(?:XX+\.X+|X\.XX+)\b|\b(?!4[5-9],)\d+[.,]XX+\b|"
    rf"\b[nN]\s*=\s*XX\b|{COM_NIVEL}\W*[+\-–]?XX\b|\bXX\s*±|±\s*XX\b|\bXX\s*\(\s*XX\b")
XX_CONTADO = re.compile(
    rf"\bXX\s+(?:{UNIDADE}|(?i:pacientes?|patients?|participantes?|participants?|casos?|cases|"
    r"eventos?|events?|estudos?|studies|ensaios|trials|artigos|articles|pessoas|people)(?!\w))")
XX_SOLTO = re.compile(r"\bXX\b(?!\s+[A-ZÀ-Ý])")
GENETICA = re.compile(
    r"\bX[Y0O]\b|\b4[5-9]\s*,\s*X|(?i:cromoss|chromos|gen[óo]tip|genotyp|cari[óo]tip|karyotyp|"
    r"g[ôo]nad|gonad|\bsexos?\b|\bsex\b)")
ROMANO = re.compile(
    r"\b(?i:s[ée]c(?:s?\.|ulos?)|centur(?:y|ies)|anos|cap(?:[íi]tulos?|\.)|chapters?|vol(?:umes?|\.)|"
    r"tomos?|livros?|artigos?|art\.|incisos?|anexos?|ap[êe]ndices?|appendix|tabelas?|"
    r"tables?|quadros?|figuras?|figures?|partes?|parts?)\s+(?:(?!XX\b)[IVXLC]+\W+(?:\w{1,3}\s+){0,2})?XX\b|"
    r"\b[IVXLC]*[IVLC][IVXLC]*\W+(?:(?:e|a|ao|o|do|and|to|the)\s+){0,2}XX\b|"
    r"\bXX\W+(?:(?:e|a|ao|o|do|and|to|the)\s+){0,2}XX[IV]+\b|"
    r"\bXX\s+(?i:centur|congress|encontro|simp[óo]si|jornada|edi[çc]|reuni|confer|olimp)")
VERSAO = re.compile(r"(?i)(?:rascunho|draft|minuta)(?:\s+v?\d+(?:\.\d+)*)?")


def normalizar(texto):
    """Unifique espaços, hifens e o sinal de menos. A meia-risca continua distinta."""
    texto = texto.translate({0x2212: "-", 0x2010: "-", 0x2011: "-", 0x200b: None, 0xad: None})
    return re.sub(r"\s*\n\s*", "\n", re.sub(r"[ \t\u00a0\u2000-\u200a\u202f]+", " ", texto))


def sem_acento(texto):
    texto = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(c for c in texto if not unicodedata.combining(c))


def converter(texto, modo):
    """No modo milhar, 1.234 e 1,234 valem 1234. Outros formatos têm uma só leitura."""
    if "." in texto and "," in texto:
        decimal_ = max(".,", key=texto.rfind)
        texto = texto.replace("," if decimal_ == "." else ".", "")
    elif len(re.findall("[.,]", texto)) > 1 or (
            modo == "milhar" and re.fullmatch(r"[1-9]\d{0,2}[.,]\d{3}", texto)):
        texto = re.sub("[.,]", "", texto)
    return Decimal(texto.replace(",", "."))


def leituras(texto, modo="decimal", lado=""):
    """Devolva os valores possíveis. Em 'grupo 3 120', o número pode ser 3120 ou 120."""
    texto = texto.strip().rstrip("%").strip()
    negativo = texto[0] in "-–"
    texto = texto.lstrip("+-–").strip()
    partes = texto.split(" ")
    opcoes = ["".join(partes)]
    if len(partes) > 1 and lado:
        opcoes.append(partes[-1] if lado == "antes" else partes[0])
    return [-converter(t, modo) if negativo else converter(t, modo) for t in opcoes]


def todas(texto):
    return {v for modo in ("decimal", "milhar") for v in leituras(texto, modo, "antes")}


def ler_resultados(caminho):
    """Aceite CSVs com cabeçalho. Em chave/valor, só a coluna valor é numérica."""
    entrada, separador = abrir_csv(caminho)
    leitor = csv.reader(entrada, delimiter=separador, strict=True)
    nomes = [x.strip().casefold() for x in next(leitor, [])]
    colunas = [i for i, nome in enumerate(nomes) if nome in ("valor", "value")]
    valores = set()
    for linha in leitor:
        if not linha:
            continue
        if len(linha) != len(nomes):
            raise ValueError(f"Confira o separador e a linha {leitor.line_num} do CSV.")
        for i in colunas or range(len(linha)):
            campo = normalizar(linha[i]).strip()
            if VALOR.fullmatch(campo):
                valores |= todas(campo)
    if not valores:
        raise ValueError("CSV sem valores numéricos. Use cabeçalho e dados em UTF-8.")
    return valores


def avaliar(est, inf, sup, dois_sinais=False):
    """Só há contradição se todas as leituras coerentes falharem."""
    invertido = fora = True
    for modo in ("decimal", "milhar"):
        baixos, altos = leituras(inf, modo), leituras(sup, modo, "depois")
        centros = leituras(est, modo, "antes") if est else []
        if dois_sinais:
            centros += [-c for c in centros]
        for a, b in product(baixos, altos):
            invertido &= a > b
            fora &= bool(centros) and not any(a <= c <= b for c in centros)
    if invertido:
        return f"intervalo invertido ({inf} a {sup})"
    if fora:
        return f"estimativa {est} fora do intervalo ({inf} a {sup})"


def estimativa(antes, inicio_do_texto):
    """Ache o número a que o intervalo se refere e diga se a ligação é segura."""
    corte = ESTATISTICA.search(antes)
    while corte:
        antes = antes[:corte.start()].rstrip(" ;,([") + " "
        corte = ESTATISTICA.search(antes)
    m = ESTIMATIVA.search(antes)
    if not m:
        return None
    prefixo, sinal = antes[:m.start()], (m["sinal"] or "")
    anterior = prefixo.rstrip()
    if sinal and anterior[-1:] and (anterior[-1].isdigit() or anterior[-1] == "%"):
        return None  # Faixa como 2–5, sem estimativa única.
    if FORA.search(prefixo) or (sinal and prefixo[-1:].isalpha() and not FORTE.search(prefixo)):
        return None
    un = (m["un"] or "").strip()
    sozinha = (inicio_do_texto and not anterior and not re.fullmatch(TEMPO, un)
               and ("(" in m["abre"] or "[" in m["abre"]))
    segura = bool(sozinha or FORTE.search(prefixo)) and not OUTRA_ESCALA.search(prefixo[-60:])
    if TIPO_DM.search(prefixo) and not sinal and m["est"] in "12":
        segura = False
    dois = bool(sinal) and (sinal != sinal.strip() or bool(prefixo) and not prefixo[-1].isspace()
                            and prefixo[-1] not in "([:=")
    return sinal.strip() + m["est"], un, segura, dois


def comparada(antes):
    """Ache a diferença escrita com "a mais", "menor", "longer" e semelhantes."""
    m = COMPARADA.search(antes)
    if not m:
        return None
    prefixo, un = antes[:m.start()], (m["un"] or "").strip()
    if FORA.search(prefixo) or FAIXA_ANTES.search(prefixo):
        return None
    # Com porcentagem ou "vezes", o intervalo pode ser o da razão. Depois de "que o
    # controle", pode ser o do controle. Nesses casos a contradição fica como dúvida.
    segura = bool(VERBO.search(prefixo)) and not m["alvo"] and un not in (
        "%", "vezes", "times", "fold") and not OUTRA_ESCALA.search(prefixo[-60:])
    return (m["sinal"] or "").strip() + m["est"], un, segura, True


def intervalos(texto, interno=False):
    """Devolva pares (é erro, descrição)."""
    texto = normalizar(texto)
    ocupados = []
    for m in INTERVALO.finditer(texto):
        entre = (m["con"] or "").casefold() in ("entre", "between")
        if m["sep"].casefold() in ("e", "and") and not entre:
            continue
        ocupados.append(m.span())
        resto = texto[m.end():m.end() + 80]
        if re.match(rf"\s*(?:{UNIDADE})?\s*[×x*]\s*10", resto) or (
                resto.startswith("^") and m["sup"].strip("+-– ") == "10"):
            continue  # Potência de dez.
        final = re.match(rf"\s*({UNIDADE})?", resto)
        usup, depois = (final[1] or "").strip(), resto[final.end():]
        certo = bool(m["nivel"] or m["nome"])
        if re.match(rf"\s*(?:[,;/]|(?i:e|and|vs\.?|versus|ou|or)\s)\s*{SINAL}{DIG}\s*%?\s*{SEPARA}\s*"
                    rf"{SINAL}{DIG}", depois):
            certo = False  # Vários intervalos na mesma expressão.
        if re.match(r"\s*,?\s*(?i:para|for|da|do|das|dos|of|in|na|no|em|por|per)(?!\w)", depois):
            certo = False  # O trecho seguinte pode mudar a que o intervalo se refere.
        if m["sep"] == "," and not (re.match(r"\s*(?:[)\].;:]|,(?!\s*\d)|$)", depois)):
            certo = False
        antes = texto[max(0, m.start() - 160):m.start()]
        achado = estimativa(antes, m.start() <= 160)
        em_palavras = None if achado else comparada(antes)
        achado = achado or em_palavras
        problema = avaliar(None, m["inf"], m["sup"])
        if problema:
            yield certo, problema
            continue
        if not achado:
            continue
        est, un, segura, dois = achado
        problema = avaliar(est, m["inf"], m["sup"], dois)
        porcento = "%" in (m["uinf"] or "") or usup == "%"
        combina = (un == "%") == porcento and (not usup or usup in ("%", un))
        if em_palavras and un in ("%", "vezes", "times", "fold") and not porcento:
            continue  # "25% menor (IC 95% 0,6 a 0,9)" traz o IC da razão.
        if problema:
            yield certo and segura and combina, problema
    if interno:
        return
    for m in SEM_ROTULO.finditer(texto):
        # Sem a sigla do IC, os limites podem ser quartis ou valores de referência.
        if any(a < m.end() and m.start() < b for a, b in ocupados) or not all(
                re.search(r"[.,]", m[g]) for g in ("inf", "sup")) or m["sep"] in ("e", "and"):
            continue
        antes = texto[max(0, m.start() - 160):m.start()]
        e = ESTIMATIVA.search(antes)
        if e and APOS_EFEITO.search(antes[:e.start()]):
            problema = avaliar((e["sinal"] or "").strip() + e["est"], m["inf"], m["sup"], bool(e["sinal"]))
            if problema:
                yield False, problema


def comparar_fracao(n, total, p):
    """Devolva ok, truncada, maior ou diferente, na leitura mais favorável."""
    ordem = ["ok", "truncada", "maior", "diferente"]
    melhor = 3
    valor = converter(p, "decimal")
    unidade = Decimal(1).scaleb(valor.as_tuple().exponent)
    for modo in ("decimal", "milhar"):
        for a, b in product(leituras(n, modo, "antes"), leituras(total, modo, "depois")):
            if a != int(a) or b != int(b):
                continue
            if b == 0 or a > b:
                melhor = min(melhor, 2)
            elif abs(valor * b - 100 * a) <= unidade / 2 * b:
                return "ok"
            elif 0 <= 100 * a - valor * b < unidade * b:
                melhor = min(melhor, 1)
    return ordem[melhor]


def porcentagens(texto):
    texto = normalizar(texto)
    usadas = set()
    for ordem, padrao in enumerate(PARES):
        for m in padrao.finditer(texto):
            if m.start("p") in usadas:
                continue
            usadas.add(m.start("p"))
            resultado = comparar_fracao(m["n"], m["total"], m["p"])
            if resultado == "ok":
                continue
            antes, depois = texto[max(0, m.start() - 60):m.start()], texto[m.end():m.end() + 20]
            fecha = re.match(r"\s*(?:[)\]]|[;,](?!\s*\d))", depois)
            if m["sep"] in "([":
                certo = bool(fecha)
            elif m["sep"] == "=":
                certo = bool(fecha or re.match(r"\s*\.?\s*$", depois))
            else:
                certo = bool(re.match(r"\s*[)\]]", depois) and re.search(r"[(\[]\s*$", antes))
            if m["liga"] != "/" and re.fullmatch(ANO, m["total"]):
                certo = False
            if OUTRO_SENTIDO.search(antes) or not (
                    CONTAGEM.search(antes) or (ordem == 1 and CONTAGEM_DE.search(antes))):
                certo = False
            if re.match(rf"\s*[)\]]\s*(?:{UNIDADE})", depois):
                certo = False
            if re.fullmatch(r"\d{1,2}/(?:0?[1-9]|1[0-2])", m["n"] + "/" + m["total"]) and (
                    INICIO_DATA.search(antes) or "0" in (m["n"][0], m["total"][0])):
                certo = False  # Pode ser dia e mês.
            fracao = f"{m['n']}/{m['total']}"
            if resultado == "maior":
                yield False, f"{fracao} com {m['p']}% não parece uma proporção. Confira"
            elif resultado == "truncada":
                yield False, f"porcentagem {m['p']}% truncada para {fracao}"
            else:
                yield certo, f"porcentagem {m['p']}% incompatível com {fracao}"


def rascunho(texto, interno):
    """Devolva True para marca certa, False para suspeita e None sem achado."""
    if CERTAS.search(texto) or XX_NUMERO.search(texto) or (not interno and VERSAO.fullmatch(texto)):
        return True
    solto = not GENETICA.search(texto)
    if solto:
        texto = ROMANO.sub(" ", texto)
        if XX_CONTADO.search(texto):
            return True
    return False if TALVEZ.search(texto) or (solto and XX_SOLTO.search(texto)) else None


CABECALHO = re.compile(
    rf"(?P<medida>.*?)[\s,;(\[]*(?:(?:e|and|com|with)\s+)?[(\[]*{ROTULO}\s*[)\]]*\s*[*†‡§]*")
MEDIDA = re.compile(rf"(?i:{EFEITO})(?:\s+(?i:ajustad[oa]|adjusted|combinad[oa]|pooled))?")
SO_FAIXA = re.compile(rf"[\[(]?\s*{FAIXA}\s*(?P<usup>{UNIDADE})?\s*[\])]?")
SO_NUMERO = re.compile(rf"(?P<est>{SINAL}{DIG})\s*(?P<un>{UNIDADE})?")
COMBINADA = re.compile(rf"{SO_NUMERO.pattern}\s*[\[(]\s*{FAIXA}\s*(?P<usup>{UNIDADE})?\s*[\])]")


def conferir_colunas(tabela):
    """Ligue campos de uma linha só quando os cabeçalhos indicarem a dupla."""
    topo = next((i for i, l in enumerate(tabela.linhas[:3])
                 if any(CABECALHO.fullmatch(normalizar(t)) or t.casefold() == "n/n" for _, _, t in l)), None)
    if topo is None:
        return
    titulos = {c: normalizar(t) for c, largura, t in tabela.linhas[topo] if largura == 1}
    for j, linha in enumerate(tabela.linhas[topo + 1:], topo + 2):
        campos = {c: normalizar(t) for c, largura, t in linha if largura == 1}
        for k, titulo in titulos.items():
            campo, antes = campos.get(k, ""), campos.get(k - 1, "")
            vizinho = titulos.get(k - 1, "")
            cab = CABECALHO.fullmatch(titulo)
            problema, certo = None, False
            if cab:
                junta, faixa = COMBINADA.fullmatch(campo), SO_FAIXA.fullmatch(campo)
                m = junta or faixa
                if not m or m["sep"].casefold() in ("e", "and"):
                    continue
                numero = junta if junta else (
                    SO_NUMERO.fullmatch(antes) if not cab["medida"] and MEDIDA.fullmatch(vizinho) else None)
                est, un = (numero["est"], numero["un"] or "") if numero else (None, "")
                problema = avaliar(est, m["inf"], m["sup"])
                certo = bool(cab["nivel"] or cab["nome"] or numero and not junta)
                if problema and "fora" in problema:
                    porcento = "%" in ((m["uinf"] or "") + (m["usup"] or ""))
                    certo &= (un == "%") == porcento and bool(
                        not junta or not cab["medida"] or MEDIDA.fullmatch(cab["medida"].strip()))
            elif titulo.casefold() in ("%", "porcentagem", "percent") and vizinho.casefold() == "n/n":
                fracao, p = re.fullmatch(FRACAO, antes), re.fullmatch(PERCENTUAL, campo.rstrip("% ") + "%")
                if fracao and p:
                    resultado = comparar_fracao(fracao["n"], fracao["total"], p["p"])
                    if resultado != "ok":
                        problema = f"porcentagem {p['p']}% incompatível com {fracao['n']}/{fracao['total']}"
                        certo = resultado == "diferente" and titulos.get(k - 2, "").casefold() != "n/n"
            if problema:
                yield certo, f"{tabela.local}, linha {j}, coluna {k}, {problema}."


@dataclass
class Entrada:
    local: str
    chave: str = ""
    palavras: set = field(default_factory=set)
    anos: set = field(default_factory=set)
    citada: bool = False


@dataclass
class Referencias:
    """A lista pode ter números, siglas ou nome e ano."""
    entradas: list = field(default_factory=list)
    extras: set = field(default_factory=set)
    dispensa: bool = False  # Bibliografia pode conter obras não citadas.
    duvidas: list = field(default_factory=list)

    def entrada(self, local, texto, automatico):
        m = NUMERADA.match(texto) or COM_SIGLA.match(texto)
        chave = next(g for g in m.groups() if g) if m else automatico
        anos = set(re.findall(rf"(?<!\d){ANO}(?!\d)", texto))
        palavras = set(re.findall(r"[^\W\d_]+", sem_acento(texto)))
        if not chave and self.entradas and self.entradas[-1].chave:
            ultima = self.entradas[-1]  # Continuação da referência numerada anterior.
            ultima.anos |= anos
            ultima.palavras |= palavras
            self.duvidas.append(None)
        elif chave or (anos and re.match(r"[^\W\d_]", texto)):
            self.entradas.append(Entrada(local, chave, palavras, anos))
        else:
            self.duvidas.append(local)

    def chaves(self, numericas):
        return {e.chave for e in self.entradas if e.chave and e.chave.isdecimal() == numericas}

    def completa(self, numericas):
        numeros = self.chaves(True)
        seguidos = numeros == {str(i) for i in range(1, len(numeros) + 1)}
        return not self.duvidas or (numericas and seguidos)


def expandir(grupo):
    """Devolva os números e siglas de um grupo e se a leitura como citação é segura."""
    chaves, segura = [], True
    for item in re.split(r"[,;]", grupo):
        item = item.strip()
        partes = re.split(r"\s*[-–—]\s*", item)
        if len(partes) == 1:
            chaves.append(item)
            segura &= not item.isdecimal() or (item != "0" and not re.fullmatch(ANO, item))
            continue
        a, b = map(int, partes)
        if not 0 < b - a <= 30 or re.fullmatch(ANO, partes[0]):
            return None, False
        segura &= a > 1  # [1–10] também pode ser uma escala.
        chaves.extend(map(str, range(a, b + 1)))
    return chaves, segura


def soltas(texto):
    """Ache referências citadas em formatos menos comuns, como [1, p. 3] ou [ver 2]."""
    achadas = set(re.findall(r"\b[A-Z][A-Z0-9_]*\b", texto))
    for m in SOLTAS.finditer(texto):
        for a, b in re.findall(r"(\d{1,4})(?:\s*(?:[-–—]|a|to|até)\s*(\d{1,4}))?", m[0]):
            a, b = int(a), int(b or a)
            achadas.update(map(str, range(a, b + 1)) if 0 <= b - a <= 500 else (str(a), str(b)))
    return achadas


def conferir_avulso(docx, csv_resultados):
    valores = ler_resultados(csv_resultados)
    doc = abrir_docx(docx)
    erros, avisos = [], []

    def anotar(certo, mensagem):
        (erros if certo else avisos).append(mensagem)

    corpo = doc.element.body
    if corpo.xpath(".//w:ins|.//w:del|.//w:moveFrom|.//w:commentRangeStart|.//w:commentReference"):
        erros.append("Documento com revisões ou comentários pendentes.")
    notas = [nota for _, nota in notas_citadas(doc)]
    if None in notas:
        avisos.append(f"{notas.count(None)} nota(s) de rodapé ou de fim não puderam ser lidas. "
                      "Confira à mão.")
    lidas = [nota for nota in notas if nota is not None]
    if any(next(nota.iter(*(qn("w:" + n) for n in ("ins", "del", "moveFrom", "commentRangeStart",
                                                   "commentReference"))), None) is not None for nota in lidas):
        erros.append("Notas com revisões ou comentários pendentes.")
    if corpo.xpath(".//w:altChunk") or any(next(nota.iter(qn("w:altChunk")), None) is not None
                                           for nota in lidas):
        avisos.append("Há conteúdo incorporado que não foi lido. Confira à mão.")

    refs, textos, na_lista, houve_lista = Referencias(), [], False, False
    for bloco in ler_blocos(doc):
        if isinstance(bloco, Tabela):
            na_lista = na_lista and "," in bloco.local
            for certo, mensagem in conferir_colunas(bloco):
                anotar(certo, mensagem)
            continue
        texto = normalizar(bloco.texto)
        if not texto:
            continue
        marca = rascunho(texto, bloco.interno)
        if marca is not None:
            anotar(marca, f"{bloco.local} {'marca' if marca else 'possível marca'} de rascunho.")
        elif bloco.colorido:
            avisos.append(f"{bloco.local} texto em vermelho ou azul. Confira se é marca de rascunho.")
        for certo, problema in (*intervalos(texto, bloco.interno), *porcentagens(texto)):
            anotar(certo, f"{bloco.local} {problema}.")
        if bloco.nota:
            textos.append((bloco, texto))
            continue
        lista = not bloco.interno and TITULO_LISTA.fullmatch(texto)
        if lista:
            na_lista = houve_lista = True
            refs.dispensa |= lista["nome"].casefold().startswith("bibliogra")
            continue
        if na_lista and not bloco.interno and (bloco.titulo or FIM_LISTA.match(texto)):
            na_lista = False
        if na_lista and not bloco.interno:
            for linha in filter(None, map(str.strip, texto.split("\n"))):
                refs.entrada(bloco.local, linha, bloco.numero)
            continue
        inicio = NUMERADA.match(texto)
        if houve_lista and not bloco.interno and (inicio or bloco.numero) and re.search(ANO, texto):
            # Lista retomada depois de um subtítulo.
            refs.extras.add(next(g for g in inicio.groups() if g) if inicio else bloco.numero)
            texto = texto[inicio.end():] if inicio else texto
        textos.append((bloco, texto))

    conferir_textos(textos, refs, valores, anotar, bool(notas))
    return list(dict.fromkeys(erros)), list(dict.fromkeys(avisos))


def conferir_textos(textos, refs, valores, anotar, notas):
    numericas, siglas = refs.chaves(True), refs.chaves(False)
    por_autor = [e for e in refs.entradas if not e.chave]
    conhecidas = numericas | siglas | refs.extras
    formais, vagas = set(), set()
    citacoes = False
    for bloco, texto in textos:
        local = bloco.local
        vagas |= soltas(texto)
        matriz = bool(re.search(r"\[\[\s*\d", texto))
        texto = re.sub(r"(?<=\d)\]\s*[-–—]\s*\[(?=\d)", "-", texto)

        def autor(m):
            nonlocal citacoes
            nomes = {p for n in re.findall(SOBRENOME, m["nomes"]) for p in re.split(r"[-'’]", sem_acento(n))}
            achadas = [e for e in refs.entradas if m["ano"] in e.anos and nomes & e.palavras]
            for e in achadas:
                e.citada = True
            citacoes |= bool(m["etal"])
            if por_autor and not achadas:
                primeiro = re.match(SOBRENOME, m["nomes"])[0].casefold()
                # A própria nota pode trazer a referência completa.
                anotar(bool(m["etal"]) and refs.completa(False) and not bloco.nota,
                       f"{local} citação sem referência [{primeiro} {m['ano']}].")
            return " " if m["etal"] or achadas or por_autor else m[0]

        def colchetes(m):
            nonlocal citacoes
            chaves, segura = expandir(m[1])
            if chaves is None:
                if numericas:
                    anotar(False, f"{local} faixa [{m[1]}] não reconhecida como citação.")
                return m[0]
            antes, depois = m.string[max(0, m.start() - 80):m.start()], m.string[m.end():m.end() + 12]
            segura &= not re.search(r"(?<!\w)[A-Z][A-Za-z]?\d*$", m.string[max(0, m.start() - 6):m.start()])
            if len(chaves) > 1 and "," not in m[1] and ";" not in m[1]:
                segura &= chaves[0] in conhecidas  # [65–80] pode ser uma faixa de idade.
            segura &= not matriz
            segura &= not CONTEXTO.search(antes) and not re.match(rf"\s*(?:{UNIDADE})", depois)
            if set(chaves) <= conhecidas:
                formais.update(chaves)
                return " "
            if not segura and not set(chaves) & conhecidas:
                return m[0] if chaves[0].isdecimal() else " "
            # No meio da frase, [12] pode ser um código. No fim, ou após et al., é citação.
            segura &= bool(re.match(r"\s*(?:[.,;:)\[]|(?:e|and)\s*\[|$)", m.string[m.end():m.end() + 8])
                           or re.search(r"et al\.?\s*$", antes))
            citacoes = True
            formais.update(chaves)
            for chave in chaves:
                numero = chave.isdecimal()
                if chave in conhecidas or not (numericas if numero else siglas):
                    continue
                certo = segura and refs.completa(numero)
                certo &= not bloco.interno if numero else chave not in ABREVIATURAS
                anotar(certo, f"{local} citação sem referência [{chave}].")
            return " "

        def parenteses(m):
            chaves, _ = expandir(m[1])
            if chaves is None or bloco.interno or not set(chaves) <= numericas or re.search(
                    rf"\d\s*(?:{UNIDADE})?\s*$", m.string[max(0, m.start() - 30):m.start()]):
                return m[0]
            formais.update(chaves)
            return " "

        def elevado(m):
            antes = m.string[max(0, m.start() - 12):m.start()]
            chaves, _ = expandir(m[1])
            if chaves and set(chaves) <= numericas and not re.search(
                    rf"\d$|(?<![^\W\d_])(?:{UNIDADE})$", antes):
                formais.update(chaves)
            return " "

        referencia = bloco.nota and OBRA.search(texto) and re.search(ANO, texto)
        texto = AUTOR.sub(autor, texto)
        texto = SO_ROTULO.sub(" ", texto)
        for padrao, funcao in ((COLCHETES, colchetes), (PARENTESES, parenteses), (ELEVADO, elevado)):
            texto = padrao.sub(funcao, texto)
        if referencia:
            continue  # Ano, volume e páginas da obra não vêm do CSV.
        for numero in dict.fromkeys(m[0].strip() for m in VALOR.finditer(texto)):
            if not todas(numero) & valores:
                anotar(False, f"{local} número {numero} ausente do CSV.")

    if not refs.entradas:
        if citacoes:
            anotar(False, "Há citações, mas a lista de referências não foi reconhecida. "
                          "Confira as citações à mão.")
        return
    for local in filter(None, refs.duvidas):
        anotar(False, f"{local} referência sem chave reconhecida.")
    com_chave = [e for e in refs.entradas if e.chave]
    if com_chave and not formais & (numericas | siglas) and not any(e.citada for e in com_chave):
        anotar(False, "Nenhuma citação da lista de referências foi reconhecida no texto. "
                      "Confira as citações à mão.")
    else:
        for e in com_chave:
            if e.chave not in formais and not e.citada:
                certo = e.chave not in vagas and not notas and not refs.dispensa
                anotar(certo, f"{e.local} referência sem citação [{e.chave}].")
    for e in por_autor:
        if not e.citada:
            anotar(False, f"{e.local} referência sem citação reconhecida.")
