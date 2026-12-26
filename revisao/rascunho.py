"""Marcas de rascunho e números que faltam, como XX%."""
import re

from .numeros import COM_NIVEL, UNIDADE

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
    r"\((?i:completar|inserir|preencher|verificar|conferir)(?: com [^()]{1,60})?\)|"
    r"(?<![\w,.])(?:X|_{2,})\s*%")
# XX no lugar de um número. XX também é numeral romano e par de cromossomos.
XX_NUMERO = re.compile(
    rf"\b(?:XX|xx)\s*%|\bX{{1,3}},X{{1,3}}\b|\bxx,x{{1,2}}\b|\b(?:XX+\.X+|X\.XX+|xx\.x+)\b|"
    rf"\b(?!(?:4[5-9]|69|92)[.,])\d+[.,]XX+\b|\b[nN]\s*=\s*(?:XX|xx)\b|{COM_NIVEL}\W*[+\-–]?XX\b|"
    rf"\bXX\s*±|±\s*XX\b|\bXX\s*\(\s*XX\b")
CONTADO = (rf"\s+(?:{UNIDADE}|(?i:metros?|met(?:er|re)s?|segundos?|seconds?|pacientes?|patients?|participantes?|participants?|casos?|cases|"
           r"eventos?|events?|estudos?|studies|ensaios|trials|artigos|articles|pessoas|people)(?!\w))")
XX_CONTADO = re.compile(rf"\b(?:XX|xx){CONTADO}")
XX_SOLTO = re.compile(r"\bXX\b(?!\s+[A-ZÀ-Ý])")
XX_SUJEITO = re.compile(r"(?:^|[,;:(]\s*)XX\s+(?i:eram|foram|tinham|were|had)\b")
CODIGO = re.compile(r"(?i)\b(?:icd|cid|c[óo]digos?|codes?)\b[^.;]{0,40}$")
# Cromossomos. As palavras soltas pesam menos que XY ou 46,X.
CARIOTIPO = re.compile(r"\bX[Y0O]\b|\b(?:4[5-9]|69|92)\s*[.,]\s*X")
CROMOSSOMO = re.compile(r"(?i:cromoss|chromos|gen[óo]tip|genotyp|cari[óo]tip|karyotyp|\balelos?\b|\balleles?\b)")
INTERSEXO = re.compile(r"(?i)adrenal hyperplasia|hiperplasia adrenal|ovotest|disorders? of sex|intersex|\bDSD\b|\bADS\b")
SEXO = re.compile(r"(?i:g[ôo]nad|gonad|\bsexos?\b|\bsex\b|\bwomen\b|\bfemales?\b|\bmulheres\b)")
ROMANO = re.compile(
    r"\b(?i:s[ée]c(?:s?\.?|ulos?)|centur(?:y|ies)|(?<!\d )anos|cap(?:[íi]tulos?|\.)|chapters?|vol(?:umes?|\.)?|"
    r"tomos?|livros?|artigos?|art\.|incisos?|anexos?|ap[êe]ndices?|appendix|fator(?:es)?|factors?|"
    r"partes?|parts?)\s+(?:(?!XX\b)[IVXLC]+\W+(?:\w{1,3}\s+){0,2})?XX\b|"
    r"\b(?=[IVXLC]{0,8}[IVLC])[IVXLC]{1,8}[\s,/–-]+(?:(?:e|a|ao|o|do|and|to|the)\s+){0,2}XX\b"
    rf"(?!{CONTADO})|"
    r"\bXX\W+(?:(?:e|a|ao|o|do|and|to|the)\s+){0,2}XX[IV]+\b|"
    r"\bXX\s+(?i:centur|congress|encontro|simp[óo]si|jornada|edi[çc]|reuni|confer|olimp)")
VERSAO = re.compile(r"(?i)(?:rascunho|draft|minuta)(?:\s+v?\d+(?:\.\d+)*)?")


def recorte(texto, inicio, fim, margem=30):
    """Mostre a marca com algumas palavras em volta, para achar no Word."""
    a, b = max(0, inicio - margem), min(len(texto), fim + margem)
    if a:
        a = texto.find(" ", a, inicio) + 1 or inicio
    if b < len(texto):
        b = max(texto.rfind(" ", fim, b), fim)
    return ("…" if a else "") + " ".join(texto[a:b].split()) + ("…" if b < len(texto) else "")


def marca(texto, interno=False):
    """Devolva (certeza, trecho). A certeza é True, False ou None, sem achado."""
    if interno and texto == "None":
        return None, ""  # Em tabelas em inglês, quer dizer nenhum.
    if not interno and VERSAO.fullmatch(texto):
        return True, texto
    cariotipo, cromossomo = CARIOTIPO.search(texto), CROMOSSOMO.search(texto)
    for m in sorted((*CERTAS.finditer(texto), *XX_NUMERO.finditer(texto)), key=lambda m: m.start()):
        antes = texto[max(0, m.start() - 60):m.start()]
        if "X" in m[0] and ((cariotipo or cromossomo) and re.fullmatch(r"X+(?:,X+)?", m[0])
                            or re.search(r"(?:4[5-9]|69|92)\s*[.,]\s*$", antes)):
            continue
        return not CODIGO.search(antes), recorte(texto, *m.span())
    limpo = ROMANO.sub(lambda m: " " * len(m[0]), texto)
    duvidas = [TALVEZ]
    if not cariotipo:
        m = XX_CONTADO.search(limpo)
        if m:
            duvida = cromossomo or SEXO.search(texto) or INTERSEXO.search(texto)
            return not duvida, recorte(texto, *m.span())
        if not cromossomo:
            duvidas.append(XX_SUJEITO if SEXO.search(texto) else XX_SOLTO)
    for padrao in duvidas:
        m = padrao.search(limpo)
        if m:
            return False, recorte(texto, *m.span())
    return None, ""
