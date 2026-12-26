"""Modelo de texto, geração e inspeção do arquivo salvo."""
import re
import tomllib
from collections import Counter
from itertools import zip_longest
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml.parser import parse_xml
from docx.shared import Inches, Pt, RGBColor
from docx.table import Table

from .arquivos import abrir_docx, ler_texto
from .dados import numeros

AZUL = "1F4EB4"
VERMELHO = "C00000"
CAMPO = re.compile(r"{{([a-z_]+)}}")
NUMERO = re.compile(r"[+−-]?\d+(?:[.,]\d+)*%?")
CITACAO = re.compile(r"\[([A-Z]+)\]")
MARCAS = re.compile(r"(\[\[|\]\]|⟦|⟧)")
FIM = "Referências"


def modelo(arquivo, valores):
    linhas = []
    usadas = set()
    for n, linha in enumerate(ler_texto(arquivo).splitlines(), 1):
        linha = linha.strip()
        if not linha:
            continue
        estilo = "Normal"
        if linha.startswith("|"):
            estilo = "Tabela"
            if not linha.endswith("|") or linha.count("|") < 3:
                raise ValueError(f"Linha {n} de tabela incompleta.")
            if linhas and linhas[-1][0] == estilo and linhas[-1][1].count("|") != linha.count("|"):
                raise ValueError(f"Linha {n} de tabela com número diferente de colunas.")
            linha = "|" + "|".join(c.strip() for c in linha[1:-1].split("|")) + "|"
        elif linha == "!floresta":
            estilo = "Figura"
        for prefixo, nome in (("# ", "Title"), ("## ", "Heading 1")):
            if linha.startswith(prefixo):
                estilo, linha = nome, linha[len(prefixo):].strip()
                break
        if re.search(r"\d", linha):
            raise ValueError(f"Linha {n}: substitua o número digitado por um campo do CSV.")
        chaves = CAMPO.findall(linha)
        for chave in chaves:
            if chave not in valores:
                raise ValueError(f"Linha {n}: falta {chave} no CSV.")
            usadas.add(chave)
        texto = CAMPO.sub(lambda m: valores[m[1]], linha)
        if "{" in texto or "}" in texto or NUMERO.findall(texto) != [valores[c] for c in chaves]:
            raise ValueError(f"Linha {n}: confira campos, sinais, separadores e porcentagens.")
        list(trechos(texto))  # Valide os delimitadores também na conferência independente.
        linhas.append((estilo, texto, chaves))
    if not linhas or linhas[0][0] != "Title" or not any(t == FIM for _, t, _ in linhas):
        raise ValueError("O modelo precisa de título e seção Referências.")
    if usadas != set(valores):
        raise ValueError("Há chaves do CSV sem uso no modelo.")
    return linhas


def trechos(texto):
    fechar, cor = None, "000000"
    for parte in MARCAS.split(texto):
        if not parte:
            continue
        if parte == fechar:
            fechar, cor = None, "000000"
        elif parte in ("[[", "⟦") and not fechar:
            fechar, cor = ("]]", VERMELHO) if parte == "[[" else ("⟧", AZUL)
        elif MARCAS.fullmatch(parte):
            raise ValueError("Marcação fora de ordem ou aninhada.")
        else:
            yield parte, cor
    if fechar:
        raise ValueError("Marcação sem fechamento.")


def gerar(arquivo, csv, destino):
    doc = Document()
    doc.core_properties.author = ""
    doc.core_properties.last_modified_by = ""
    doc.core_properties.comments = ""
    secao = doc.sections[0]
    secao.left_margin = secao.right_margin = Inches(1)
    for nome, tamanho in (("Normal", 12), ("Title", 18), ("Heading 1", 15)):
        estilo = doc.styles[nome]
        estilo.font.name = "Times New Roman"
        estilo.font.size = Pt(tamanho)
        estilo.font.bold = nome != "Normal"
        estilo.paragraph_format.space_after = Pt(6)
        estilo.paragraph_format.space_before = Pt(12 if nome == "Heading 1" else 0)
        estilo.paragraph_format.line_spacing = 1.1
        for fontes in estilo.element.xpath("./w:rPr/w:rFonts"):
            for atributo in list(fontes.attrib):
                if atributo.lower().endswith("theme"):
                    del fontes.attrib[atributo]
    for borda in doc.styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
        borda.set(qn("w:val"), "nil")
    tabela = None
    for estilo, texto, _ in modelo(arquivo, numeros(csv)):
        if estilo == "Tabela":
            campos = texto[1:-1].split("|")
            cabecalho = tabela is None
            if cabecalho:
                tabela = doc.add_table(rows=0, cols=len(campos))
                tabela.style = "Light Shading Accent 1"
                if len(campos) == 4:
                    tabela.autofit = False
                    for coluna, largura in zip(tabela.columns, (2.55, .85, 1.25, 1.85)):
                        coluna.width = Inches(largura)
            for j, (celula, campo) in enumerate(zip(tabela.add_row().cells, campos)):
                p = celula.paragraphs[0]
                p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if j else WD_ALIGN_PARAGRAPH.LEFT
                p.paragraph_format.space_before = Pt(3)
                p.paragraph_format.space_after = Pt(3)
                for trecho, cor in trechos(campo):
                    run = p.add_run(trecho)
                    run.bold = cabecalho
                    if not cabecalho or cor != "000000":
                        run.font.color.rgb = RGBColor.from_string(cor)
            continue
        depois_da_tabela = tabela is not None
        tabela = None
        if estilo == "Figura":
            doc.add_picture(str(Path(csv).with_name("floresta.png")), width=Inches(6.5))
            continue
        p = doc.add_paragraph(style=estilo)
        if depois_da_tabela:
            p.paragraph_format.space_before = Pt(6)
        for trecho, cor in trechos(texto):
            p.add_run(trecho).font.color.rgb = RGBColor.from_string(cor)
    Path(destino).parent.mkdir(parents=True, exist_ok=True)
    doc.save(destino)


def cor_direta(run):
    valores = run._r.xpath("./w:rPr/w:color/@w:val")
    return valores[0].upper() if valores else ""


def conteudo(doc, csv, erros):
    """Percorra parágrafos, linhas de tabela e figura na ordem em que foram salvos."""
    for bloco in doc.iter_inner_content():
        if isinstance(bloco, Table):
            for linha in bloco.rows:
                celulas = linha.cells
                if any(len(c.paragraphs) != 1 or c.tables for c in celulas):
                    erros.append("Tabela com parágrafos extras ou tabela interna.")
                texto = "|" + "|".join(c.text.strip() for c in celulas) + "|"
                runs = [r for c in celulas for p in c.paragraphs for r in p.runs]
                yield "Tabela", texto, runs
        elif bloco._p.xpath(".//w:drawing"):
            ids = bloco._p.xpath(".//a:blip/@r:embed")
            if (len(ids) != 1 or bloco.text.strip()
                    or ids[0] not in doc.part.related_parts
                    or doc.part.related_parts[ids[0]].blob != Path(csv).with_name("floresta.png").read_bytes()):
                erros.append("Figura diferente de floresta.png ou com texto extra.")
            yield "Figura", "", bloco.runs
        else:
            yield bloco.style.name, bloco.text.strip(), bloco.runs


def contar(doc):
    """Corpo até Referências, sem títulos, chaves bibliográficas e notas vermelhas."""
    total = 0
    for p in doc.paragraphs:
        if p.text.strip() == FIM:
            break
        if p.style.name in ("Title", "Heading 1"):
            continue
        texto = "".join(r.text for r in p.runs if cor_direta(r) not in (VERMELHO, "FF0000"))
        total += sum(any(c.isalnum() for c in token) for token in CITACAO.sub("", texto).split())
    return total


def conferir_manuscrito(docx, csv, arquivo, revista):
    try:
        limites = tomllib.loads(ler_texto(revista))
    except tomllib.TOMLDecodeError:
        raise ValueError(f"Confira a escrita de {Path(revista).name}. "
                         "Use linhas como palavras = 130.") from None
    if set(limites) != {"palavras", "referencias"} or any(
        type(n) is not int or n < 0 for n in limites.values()
    ):
        raise ValueError("Defina palavras e referencias como inteiros não negativos.")
    valores = numeros(csv)
    linhas = modelo(arquivo, valores)
    doc = abrir_docx(docx)
    erros = []
    if doc.element.body.xpath(".//w:ins|.//w:del|.//w:tbl//w:drawing|.//w:hyperlink|.//w:sdt"):
        erros.append("Formato fora do modelo. Use parágrafos simples sem revisões pendentes.")
    if doc.element.body.xpath(".//w:footnoteReference|.//w:endnoteReference|.//w:fldSimple|.//w:fldChar|"
                              ".//m:oMath|.//w:txbxContent|.//w:altChunk"):
        erros.append("Notas, campos, equações ou caixas de texto fora do modelo. O programa não os confere.")
    if any(r.reltype.rsplit("/", 1)[-1] in ("header", "footer") and not r.is_external
           and "".join(t.text or "" for t in parse_xml(r.target_part.blob).iter(qn("w:t"))).strip()
           for r in doc.part.rels.values()):
        erros.append("Cabeçalho ou rodapé com texto fora do modelo.")
    citadas, referencias = set(), Counter()
    na_lista = False
    for i, (bloco, linha) in enumerate(zip_longest(conteudo(doc, csv, erros), linhas), 1):
        if bloco is None:
            erros.append(f"§{i} ausente no DOCX.")
            continue
        estilo, texto, runs = bloco
        if linha is None or estilo != linha[0]:
            erros.append(f"§{i} fora da estrutura do modelo.")
        elif estilo == "Tabela" and texto != linha[1]:
            erros.append(f"§{i} linha da tabela diferente do modelo e do CSV.")
        chaves = linha[2] if linha else []
        for chave, obtido in zip_longest(chaves, NUMERO.findall(texto)):
            if chave is None or valores[chave] != obtido:
                erros.append(f"§{i} número {chave or 'extra'}: CSV {valores.get(chave, '—')}, "
                             f"DOCX {obtido or 'ausente'}.")
        cores = {cor_direta(r) for r in runs if r.text.strip()}
        if cores & {VERMELHO, "FF0000"}:
            erros.append(f"§{i} nota vermelha.")
        if cores & {AZUL, "0000FF"}:
            erros.append(f"§{i} etapa humana em azul.")
        if linha and MARCAS.search(linha[1]):
            erros.append(f"§{i} pendência ainda aberta no modelo.")
        if MARCAS.search(texto) or re.search(r"[{}]|\b(?:None|NaN)\b|�", texto):
            erros.append(f"§{i} marcação residual.")
        if re.search(r"[\[\]]", CITACAO.sub("", texto)):
            erros.append(f"§{i} chave bibliográfica inválida.")
        if texto == FIM:
            if na_lista or estilo != "Heading 1":
                erros.append(f"§{i} seção de referências inválida.")
            na_lista = True
        elif na_lista:
            ref = CITACAO.match(texto)
            if not ref or not texto[ref.end():].strip() or len(CITACAO.findall(texto)) != 1:
                erros.append(f"§{i} referência sem chave ou descrição.")
            else:
                referencias[ref[1]] += 1
        else:
            citadas.update(CITACAO.findall(texto))
    if not na_lista:
        erros.append("Falta a seção Referências.")
    for chave in sorted(citadas - referencias.keys()):
        erros.append(f"Citação sem referência [{chave}].")
    for chave in sorted(referencias.keys() - citadas):
        erros.append(f"Referência sem citação [{chave}].")
    for chave, vezes in referencias.items():
        if vezes > 1:
            erros.append(f"Referência repetida [{chave}].")
    medidas = {"palavras": contar(doc), "referencias": sum(referencias.values())}
    for nome, quantidade in medidas.items():
        if quantidade > limites[nome]:
            erros.append(f"Limite de {nome} excedido ({quantidade} > {limites[nome]}).")
    return medidas, erros
