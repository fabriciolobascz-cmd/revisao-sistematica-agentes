"""Leitura do corpo do DOCX, inclusive controles de conteúdo e caixas de texto."""
from collections import Counter
from dataclasses import dataclass, field

from docx.oxml.ns import qn

CORES = {"1F4EB4", "0000FF", "C00000", "FF0000"}
ENVELOPES = {qn("w:" + n) for n in ("sdt", "sdtContent", "ins", "moveTo", "customXml", "smartTag")}
IGNORADOS = {qn("w:" + n) for n in ("del", "moveFrom", "instrText", "delText", "pPr", "rPr",
                                   "txbxContent", "sdtPr", "sdtEndPr")}
IGNORADOS |= {"{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback",
              qn("m:oMath"), qn("m:oMathPara")}
SINAIS = {qn("w:tab"): "\t", qn("w:br"): "\n", qn("w:cr"): "\n", qn("w:noBreakHyphen"): "-"}


@dataclass
class Bloco:
    local: str
    texto: str
    interno: bool  # Dentro de tabela ou caixa de texto.
    titulo: bool = False
    numero: str = ""  # Número da lista automática do Word.
    colorido: bool = False


@dataclass
class Tabela:
    local: str
    linhas: list = field(default_factory=list)  # Cada célula é (coluna, colunas ocupadas, texto).


def atributo(elemento, caminho):
    achado = elemento.find("/".join(qn("w:" + n) for n in caminho.split("/"))) \
        if elemento is not None else None
    return achado.get(qn("w:val")) if achado is not None else None


def filhos(elemento):
    """Trate o conteúdo de controles e revisões como parte do texto em volta."""
    for filho in elemento:
        if filho.tag in ENVELOPES:
            yield from filhos(filho)
        else:
            yield filho


def texto_de(paragrafo):
    """Marque o sobrescrito com ^ para separar 10^3 e citações do número anterior."""
    partes, sobrescrito = [], False

    def andar(elemento, alto):
        nonlocal sobrescrito
        for filho in elemento:
            if filho.tag in IGNORADOS:
                continue
            if filho.tag == qn("w:r"):
                andar(filho, atributo(filho, "rPr/vertAlign") == "superscript")
                continue
            trecho = filho.text if filho.tag == qn("w:t") else SINAIS.get(filho.tag)
            if trecho is None:
                andar(filho, alto)
                continue
            if alto != sobrescrito and trecho.strip():
                if alto:
                    partes.append("^")
                elif trecho[0].isalnum():
                    partes.append(" ")
                sobrescrito = alto
            partes.append(trecho)

    andar(paragrafo, False)
    return "".join(partes).strip()


class Estilos:
    """Só o necessário para reconhecer títulos e listas numeradas."""

    def __init__(self, doc):
        self.estilos = {e.get(qn("w:styleId")): e for e in doc.styles.element.iter(qn("w:style"))}
        self.numeros, self.niveis, self.contagem = {}, {}, Counter()
        for rel in doc.part.rels.values():
            if rel.reltype.endswith("/numbering") and not rel.is_external:
                raiz = getattr(rel.target_part, "element", None)
                if raiz is not None:
                    self.numeros = {n.get(qn("w:numId")): n for n in raiz.iter(qn("w:num"))}
                    self.niveis = {n.get(qn("w:abstractNumId")): n
                                   for n in raiz.iter(qn("w:abstractNum"))}

    def cadeia(self, p):
        ppr = p.find(qn("w:pPr"))
        if ppr is not None:
            yield "", ppr
        estilo, vistos = atributo(ppr, "pStyle"), set()
        while estilo in self.estilos and estilo not in vistos:
            vistos.add(estilo)
            elemento = self.estilos[estilo]
            yield (atributo(elemento, "name") or "").casefold(), elemento.find(qn("w:pPr"))
            estilo = atributo(elemento, "basedOn")

    def titulo(self, p):
        return any(nome.startswith(("heading", "título")) or nome == "title"
                   or atributo(ppr, "outlineLvl") in list("012345678") for nome, ppr in self.cadeia(p))

    def numero(self, p):
        for _, ppr in self.cadeia(p):
            num = atributo(ppr, "numPr/numId")
            if num is not None:
                break
        else:
            return ""
        if num not in self.numeros or (atributo(ppr, "numPr/ilvl") or "0") != "0":
            return ""
        abstrato = atributo(self.numeros[num], "abstractNumId")
        nivel = next((n for n in self.niveis.get(abstrato, ()) if n.get(qn("w:ilvl")) == "0"), None)
        if nivel is None or atributo(nivel, "numFmt") != "decimal":
            return ""
        novo = atributo(self.numeros[num], "lvlOverride/startOverride")
        chave = num if novo else "abs" + abstrato
        self.contagem[chave] += 1
        inicio = novo or atributo(nivel, "start") or "1"
        return str(int(inicio) + self.contagem[chave] - 1) if inicio.isdecimal() else ""


def colorido(p):
    """Links azuis são comuns e não contam como marca."""
    for run in p.iter(qn("w:r")):
        if (atributo(run, "rPr/color") or "").upper() in CORES and any(
                (t.text or "").strip() for t in run.iter(qn("w:t"))) and not any(
                a.tag == qn("w:hyperlink") for a in run.iterancestors()):
            return True
    return False


def inteiro(valor, padrao):
    return int(valor) if (valor or "").isdecimal() else padrao


def ler_blocos(doc):
    """Percorra parágrafos e tabelas na ordem do documento."""
    estilos = Estilos(doc)

    def percorrer(elemento, prefixo, interno):
        i = 0
        for bloco in filhos(elemento):
            if bloco.tag == qn("w:p"):
                i += 1
                titulo = estilos.titulo(bloco)
                yield Bloco(f"{prefixo}§{i}", texto_de(bloco), interno, titulo,
                            estilos.numero(bloco), not titulo and colorido(bloco))
                for caixa in bloco.iter(qn("w:txbxContent")):
                    acima = [a.tag for a in caixa.iterancestors()]
                    dono = next(a for a in caixa.iterancestors() if a.tag == qn("w:p"))
                    if dono is bloco and not any(t.endswith("}Fallback") for t in acima):
                        yield from percorrer(caixa, f"{prefixo}§{i}, caixa de texto, ", True)
            elif bloco.tag == qn("w:tbl"):
                i += 1
                tabela, celulas = Tabela(f"{prefixo}tabela {i}"), []
                linhas = (f for f in filhos(bloco) if f.tag == qn("w:tr"))
                for j, linha in enumerate(linhas, 1):
                    coluna, campos = 1 + inteiro(atributo(linha, "trPr/gridBefore"), 0), []
                    for celula in (f for f in filhos(linha) if f.tag == qn("w:tc")):
                        largura = inteiro(atributo(celula, "tcPr/gridSpan"), 1)
                        paragrafos = [f for f in filhos(celula) if f.tag == qn("w:p")]
                        campos.append((coluna, largura, " ".join(map(texto_de, paragrafos)).strip()))
                        celulas.append((celula, f"{tabela.local}, linha {j}, coluna {coluna}, "))
                        coluna += largura
                    tabela.linhas.append(campos)
                yield tabela
                for celula, local in celulas:
                    yield from percorrer(celula, local, True)

    yield from percorrer(doc.element.body, "", False)
