"""Conferência local de manuscritos sem modelo, por padrões de texto."""
import csv
import re
from decimal import Decimal
from pathlib import Path

from docx import Document
from docx.table import Table

from .manuscrito import AZUL, VERMELHO, cor_direta

NUM = r"[+−-]?(?:\d+(?:[.,]\d+)?|[.,]\d+)"
VALOR = re.compile(rf"(?<!\w){NUM}\s*%?")
NIVEL = r"\d{1,3}(?:[.,]\d+)?\s*%"
ROTULO = rf"(?:{NIVEL}\s*)?(?:IC|CI|intervalo de confiança|confidence interval)(?:\s*(?:de\s*)?{NIVEL})?"
FAIXA = rf"(?P<inf>{NUM})\s*(?:to|até|a|;|,|–|—|−|-)\s*(?P<sup>{NUM})"
INTERVALO = re.compile(
    rf"(?<!\w){ROTULO}\s*[:=,;]?\s*[\[(]?\s*{FAIXA}", re.I)
ENTRE_COLCHETES = re.compile(rf"\[\s*{FAIXA}\s*\]")
ANTES = re.compile(rf"(?P<est>{NUM})\s*%?\s*[,;:(\[]*\s*$")
FRACAO = r"(?P<n>\d+)\s*/\s*(?P<total>\d+)"
PERCENTUAL = rf"(?P<p>{NUM})\s*%"
PARES = [re.compile(rf"{a}\s*[(,;:=\[]?\s*{b}") for a, b in
         ((FRACAO, PERCENTUAL), (PERCENTUAL, FRACAO))]
MARCA = re.compile(
    r"\[\[|\]\]|⟦|⟧|{{|}}|�|\?{3}|\b(?:TODO|TBD|FIXME|XXX+|NaN|None)\b|"
    r"\b(?i:rascunho|draft|placeholder|a preencher|to be filled|inserir aqui)\b|"
    r"\[(?i:inserir|preencher|insert|pendente|revisar|citar|citation needed)\b")
LISTA = re.compile(r"(?i)(?:referências(?: bibliográficas)?|referencias|references|bibliography|bibliografia)\s*:?")
CHAVE = r"(?:[A-Z][A-Z0-9_]*|\d+(?:\s*[-–]\s*\d+)?)"
CITACAO = re.compile(rf"\[({CHAVE}(?:\s*[,;]\s*{CHAVE})*)\]|\((\d+(?:\s*[,;–-]\s*\d+)*)\)")
REF = re.compile(r"^(?:\[([\w-]+)\]|\((\d+)\)|(\d+)[.)])\s*(?=\S)")
ANO = r"(?:19|20)\d{2}[a-z]?"
SOBRENOME = r"[A-ZÀ-Ý][^\W\d_]*(?:[-'][^\W\d_]+)*"
AUTOR = re.compile(rf"\b({SOBRENOME})(?: et al\.?)?\s*(?:,\s*|\()({ANO})\b")


def decimal(texto):
    return Decimal(texto.strip().replace("−", "-").replace(",", ".").rstrip("%").strip())


def ler_resultados(caminho):
    """Aceite CSVs com cabeçalho. Em chave/valor, só a coluna valor é numérica."""
    with Path(caminho).open(encoding="utf-8-sig", newline="") as arquivo:
        cab = arquivo.readline()
        sep = ";" if ";" in cab else "\t" if "\t" in cab else ","
        arquivo.seek(0)
        leitor = csv.reader(arquivo, delimiter=sep, strict=True)
        nomes = [x.strip().casefold() for x in next(leitor, [])]
        colunas = [i for i, nome in enumerate(nomes) if nome in ("valor", "value")]
        valores = set()
        for linha in leitor:
            if not linha:
                continue
            if len(linha) != len(nomes):
                raise ValueError(f"Confira o separador e a linha {leitor.line_num} do CSV.")
            for i in colunas or range(len(linha)):
                campo = linha[i].strip()
                if VALOR.fullmatch(campo):
                    valores.add(decimal(campo))
    if not valores:
        raise ValueError("CSV sem valores numéricos. Use cabeçalho e dados em UTF-8.")
    return valores


def intervalos(texto):
    """Aceite um IC identificado ou limites entre colchetes após uma estimativa."""
    ocupados = []
    for padrao in (INTERVALO, ENTRE_COLCHETES):
        for m in padrao.finditer(texto):
            if any(a <= m.start() < b for a, b in ocupados):
                continue
            anterior = ANTES.search(texto[:m.start()])
            if padrao is ENTRE_COLCHETES and not anterior:
                continue
            ocupados.append(m.span())
            inf, sup = decimal(m["inf"]), decimal(m["sup"])
            if inf > sup:
                yield f"intervalo invertido ({m['inf']} a {m['sup']})"
            elif anterior and not inf <= decimal(anterior["est"]) <= sup:
                yield f"estimativa {anterior['est']} fora do intervalo ({m['inf']} a {m['sup']})"


def porcentagens(texto):
    for padrao in PARES:
        for m in padrao.finditer(texto):
            n, total, p = int(m["n"]), int(m["total"]), decimal(m["p"])
            if not 0 <= n <= total or total == 0:
                yield f"fração inválida {n}/{total}"
                continue
            margem = Decimal("0.5").scaleb(p.as_tuple().exponent)
            if not 0 <= p <= 100 or abs(p * total - 100 * n) > margem * total:
                yield f"porcentagem {m['p']}% incompatível com {n}/{total}"


def citacoes(m):
    for grupo in re.split(r"[,;]", m[1] or m[2]):
        partes = re.split(r"[-–]", grupo.strip())
        if len(partes) == 1:
            yield partes[0]
        else:
            a, b = map(int, partes)
            if not 0 <= b - a <= 1000:
                raise ValueError("Confira a faixa de citações.")
            yield from map(str, range(a, b + 1))


def referencia(texto):
    m = REF.match(texto)
    if m:
        return next(x for x in m.groups() if x)
    nome, ano = re.match(SOBRENOME, texto), re.search(rf"\b{ANO}\b", texto)
    if nome and ano:
        return f"{nome[0].casefold()} {ano[0]}"


def blocos(doc, prefixo=""):
    """Inclua as tabelas internas. Uma célula mesclada só é lida uma vez."""
    for i, bloco in enumerate(doc.iter_inner_content(), 1):
        if not isinstance(bloco, Table):
            yield f"{prefixo}§{i}", bloco
            continue
        vistas = set()
        for j, linha in enumerate(bloco.rows, 1):
            for k, celula in enumerate(linha.cells, 1):
                if celula._tc not in vistas:
                    vistas.add(celula._tc)
                    yield from blocos(celula, f"{prefixo}tabela {i}, linha {j}, coluna {k}, ")


def conferir_colunas(doc):
    """Ligue campos de uma linha só quando os cabeçalhos indicarem a dupla."""
    for i, tabela in enumerate(doc.iter_inner_content(), 1):
        if not isinstance(tabela, Table) or not tabela.rows:
            continue
        titulos = [c.text.strip().casefold() for c in tabela.rows[0].cells]
        for j, linha in enumerate(tabela.rows[1:], 2):
            campos = [c.text.strip() for c in linha.cells]
            if len(campos) != len(titulos):
                continue
            for k, titulo in enumerate(titulos):
                if re.fullmatch(ROTULO, titulo, re.I):
                    est = ""
                    if k and titulos[k-1] in ("estimativa", "estimate", "dm", "md", "rr", "or"):
                        est = campos[k-1]
                    problemas = intervalos(f"{est} IC {campos[k]}")
                elif k and titulo in ("%", "porcentagem", "percent") and titulos[k-1] == "n/n":
                    problemas = porcentagens(f"{campos[k-1]} ({campos[k].rstrip('%')}%)")
                else:
                    continue
                for problema in problemas:
                    yield f"tabela {i}, linha {j}, coluna {k+1}, {problema}."


def conferir_avulso(docx, csv_resultados):
    valores = ler_resultados(csv_resultados)
    doc = Document(docx)
    erros, avisos = list(conferir_colunas(doc)), []
    if doc.element.body.xpath(".//w:ins|.//w:del|.//w:commentRangeStart"):
        erros.append("Documento com revisões ou comentários pendentes.")
    citadas, referencias = {}, {}
    na_lista = False
    for local, p in blocos(doc):
        texto = p.text.strip()
        if not texto:
            continue
        if MARCA.search(texto) or any(cor_direta(r) in (AZUL, VERMELHO, "FF0000", "0000FF")
                                     for r in p.runs if r.text.strip()):
            erros.append(f"{local} marca de rascunho.")
        if LISTA.fullmatch(texto):
            na_lista = True
            continue
        if na_lista:
            chave = referencia(texto)
            if chave:
                referencias[chave] = local
            else:
                avisos.append(f"{local} referência sem chave reconhecida.")
            continue
        for problema in (*intervalos(texto), *porcentagens(texto)):
            erros.append(f"{local} {problema}.")
        for autor, ano in AUTOR.findall(texto):
            citadas[f"{autor.casefold()} {ano}"] = local
        texto = AUTOR.sub("", texto)
        # Não tome [1, 2] por duas citações quando acompanha a sigla do IC.
        texto = INTERVALO.sub(lambda m: " " + m["inf"] + " " + m["sup"] + " ", texto)
        texto = ENTRE_COLCHETES.sub(
            lambda m: " " + m["inf"] + " " + m["sup"] + " "
            if ANTES.search(texto[:m.start()]) else m[0], texto)
        for m in CITACAO.finditer(texto):
            for chave in citacoes(m):
                citadas[chave] = local
        texto = CITACAO.sub("", texto)
        for numero in dict.fromkeys(m[0].strip() for m in VALOR.finditer(texto)):
            if decimal(numero) not in valores:
                avisos.append(f"{local} número {numero} ausente do CSV.")
    for chave in sorted(citadas.keys() - referencias.keys()):
        erros.append(f"{citadas[chave]} citação sem referência [{chave}].")
    for chave in sorted(referencias.keys() - citadas.keys()):
        erros.append(f"{referencias[chave]} referência sem citação [{chave}].")
    return erros, avisos
