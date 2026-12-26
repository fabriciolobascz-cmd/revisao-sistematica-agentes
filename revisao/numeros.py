"""Leitura de números e unidades escritos em português ou inglês."""
import re
import unicodedata
from decimal import Decimal
from itertools import product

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
INTEIRO = r"(?:\d{1,3}(?:[., ]\d{3}){1,3}|\d{1,9})"
PESSOAS = (r"(?:\s+(?i:pacientes?|patients?|participantes?|participants?|casos?|cases?|indivíduos|"
           r"pessoas|people|mulheres|women|homens|men|crianças|children|adultos|adults|estudos|studies))?")
ANO = r"(?:19|20)\d{2}"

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

# Medidas de efeito.
SIGLAS_EFEITO = r"(?:a?RR|RRa|a?OR|ORa|a?HR|HRa|RC|RP|DMP|DMS|DM|SMD|WMD|MD|RD|IRR)"
NOMES_EFEITO = (
    r"(?i:risk ratio|odds ratio|hazard ratio|rate ratio|relative risk|risco relativo|"
    r"raz[ãa]o de (?:riscos?|chances|preval[êe]ncias?|taxas|azares)|"
    r"(?:mean|risk|standardi[sz]ed mean) difference|diferença(?: m[ée]dia| (?:de|entre as) m[ée]dias)?|"
    r"difference|m[ée]dia|mean|estimativa|estimate|proporção|proportion|preval[êe]ncia|prevalence)")
EFEITO = rf"(?:{SIGLAS_EFEITO}|{NOMES_EFEITO})"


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
