"""Modelo de texto, geração e inspeção do arquivo salvo."""
import re
import tomllib
from collections import Counter
from itertools import zip_longest
from pathlib import Path

from docx import Document
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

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
    for n, linha in enumerate(Path(arquivo).read_text(encoding="utf-8-sig").splitlines(), 1):
        linha = linha.strip()
        if not linha:
            continue
        estilo = "Normal"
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
    for estilo, texto, _ in modelo(arquivo, numeros(csv)):
        p = doc.add_paragraph(style=estilo)
        for trecho, cor in trechos(texto):
            p.add_run(trecho).font.color.rgb = RGBColor.from_string(cor)
    doc.save(destino)


def cor_direta(run):
    return str(run.font.color.rgb)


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
    limites = tomllib.loads(Path(revista).read_text(encoding="utf-8-sig"))
    if set(limites) != {"palavras", "referencias"} or any(
        type(n) is not int or n < 0 for n in limites.values()
    ):
        raise ValueError("Defina palavras e referencias como inteiros não negativos.")
    valores = numeros(csv)
    linhas = modelo(arquivo, valores)
    doc = Document(docx)
    erros = []
    if doc.element.body.xpath(".//w:tbl|.//w:ins|.//w:del|.//w:drawing|.//w:hyperlink|.//w:sdt"):
        erros.append("Formato fora do modelo. Use parágrafos simples sem revisões pendentes.")
    citadas, referencias = set(), Counter()
    na_lista = False
    for i, (p, linha) in enumerate(zip_longest(doc.paragraphs, linhas), 1):
        if p is None:
            erros.append(f"§{i} ausente no DOCX.")
            continue
        texto = p.text.strip()
        if linha is None or p.style.name != linha[0]:
            erros.append(f"§{i} fora da estrutura do modelo.")
        chaves = linha[2] if linha else []
        for chave, obtido in zip_longest(chaves, NUMERO.findall(texto)):
            if chave is None or valores[chave] != obtido:
                erros.append(f"§{i} número {chave or 'extra'}: CSV {valores.get(chave, '—')}, "
                             f"DOCX {obtido or 'ausente'}.")
        cores = {cor_direta(r) for r in p.runs if r.text.strip()}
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
            if na_lista or p.style.name != "Heading 1":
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
