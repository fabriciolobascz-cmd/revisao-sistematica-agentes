"""Leitura do corpo e das notas do DOCX, com controles de conteúdo e caixas de texto."""
from collections import Counter
from dataclasses import dataclass, field

from docx.oxml.ns import qn
from docx.oxml.parser import parse_xml

CORES = {"1F4EB4", "0000FF", "C00000", "FF0000"}
ENVELOPES = {qn("w:" + n) for n in ("sdt", "sdtContent", "ins", "moveTo", "customXml", "smartTag")}
IGNORADOS = {qn("w:" + n) for n in ("del", "moveFrom", "instrText", "delText", "pPr", "rPr",
                                   "txbxContent", "sdtPr", "sdtEndPr")}
IGNORADOS |= {"{http://schemas.openxmlformats.org/markup-compatibility/2006}Fallback",
              qn("m:oMath"), qn("m:oMathPara")}
NOTAS = {"footnote": "nota de rodapé", "endnote": "nota de fim"}
SINAIS = {qn("w:tab"): "\t", qn("w:br"): "\n", qn("w:cr"): "\n", qn("w:noBreakHyphen"): "-"}


@dataclass
class Bloco:
    local: str
    texto: str
    interno: bool  # Dentro de tabela ou caixa de texto.
    titulo: bool = False
    numero: str = ""  # Número da lista automática do Word.
    colorido: str = ""  # Descrição da cor ou do realce.
    nota: bool = False  # Nota de rodapé ou de fim.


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
        self.numeros, self.niveis, self.contagem, self.cadeias = {}, {}, Counter(), {}
        for rel in doc.part.rels.values():
            if rel.reltype.endswith("/numbering") and not rel.is_external:
                raiz = getattr(rel.target_part, "element", None)
                if raiz is not None:
                    self.numeros = {n.get(qn("w:numId")): n for n in raiz.iter(qn("w:num"))}
                    self.niveis = {n.get(qn("w:abstractNumId")): n
                                   for n in raiz.iter(qn("w:abstractNum"))}

    def herdados(self, estilo):
        """Um estilo pode partir de outro. O Word aceita poucos níveis."""
        if estilo not in self.cadeias:
            nivel, lista, vistos = estilo, [], set()
            while nivel in self.estilos and nivel not in vistos and len(lista) < 50:
                vistos.add(nivel)
                elemento = self.estilos[nivel]
                lista.append(((atributo(elemento, "name") or "").casefold(), elemento.find(qn("w:pPr"))))
                nivel = atributo(elemento, "basedOn")
            self.cadeias[estilo] = lista
        return self.cadeias[estilo]

    def cadeia(self, p):
        ppr = p.find(qn("w:pPr"))
        return ([("", ppr)] if ppr is not None else []) + self.herdados(atributo(ppr, "pStyle"))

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
    """Descreva a cor ou o realce. Links azuis são comuns e não contam como marca."""
    for run in p.iter(qn("w:r")):
        if not any((t.text or "").strip() for t in run.iter(qn("w:t"))):
            continue
        if (atributo(run, "rPr/highlight") or "none") not in ("none", "white"):
            return "com realce"
        if (atributo(run, "rPr/color") or "").upper() in CORES and not any(
                a.tag == qn("w:hyperlink") for a in run.iterancestors()):
            return "em vermelho ou azul"
    return ""


def inteiro(valor, padrao):
    return int(valor) if (valor or "").isdecimal() else padrao


def raizes_notas(doc):
    """Devolva o XML das notas de rodapé e de fim, que o Word guarda fora do corpo."""
    raizes = {}
    for rel in doc.part.rels.values():
        tipo = rel.reltype.rsplit("/", 1)[-1].removesuffix("s")
        if tipo in NOTAS and not rel.is_external:
            parte = rel.target_part
            raiz = getattr(parte, "element", None)
            raizes[tipo] = parse_xml(parte.blob) if raiz is None else raiz
    return raizes


def notas_citadas(doc):
    """Devolva (local, XML da nota) na ordem do texto. O XML é None se a nota não existir."""
    raizes = raizes_notas(doc)
    for tipo, nome in NOTAS.items():
        existentes = {n.get(qn("w:id")): n for n in raizes[tipo].iter(qn("w:" + tipo))} \
            if tipo in raizes else {}
        vistas, numero, simbolos = set(), 0, 0
        for marca in doc.element.body.iter(qn(f"w:{tipo}Reference")):
            chave = marca.get(qn("w:id"))
            if chave in vistas or any(a.tag in (qn("w:del"), qn("w:moveFrom")) or a.tag.endswith(
                    "}Fallback") for a in marca.iterancestors()):
                continue
            vistas.add(chave)
            if marca.get(qn("w:customMarkFollows")) in ("1", "true", "on"):
                simbolos += 1  # O Word não numera esta nota.
                local = f"{nome} com símbolo próprio" + (f" ({simbolos}ª)" if simbolos > 1 else "")
            else:
                numero += 1
                local = f"{nome} {numero}"
            yield local, existentes.get(chave)


def ler_blocos(doc):
    """Percorra parágrafos e tabelas na ordem do documento e, no fim, as notas citadas."""
    estilos = Estilos(doc)

    def percorrer(elemento, prefixo, interno):
        i = tabelas = 0
        for bloco in filhos(elemento):
            if bloco.tag == qn("w:p"):
                i += 1
                titulo = estilos.titulo(bloco)
                yield Bloco(f"{prefixo}§{i}", texto_de(bloco), interno, titulo,
                            estilos.numero(bloco), "" if titulo else colorido(bloco))
                for caixa in bloco.iter(qn("w:txbxContent")):
                    acima = [a.tag for a in caixa.iterancestors()]
                    dono = next(a for a in caixa.iterancestors() if a.tag == qn("w:p"))
                    if dono is bloco and not any(t.endswith("}Fallback") for t in acima):
                        yield from percorrer(caixa, f"{prefixo}§{i}, caixa de texto, ", True)
            elif bloco.tag == qn("w:tbl"):
                tabelas += 1
                tabela, celulas = Tabela(f"{prefixo}tabela {tabelas}"), []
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
    for local, nota in notas_citadas(doc):
        for bloco in percorrer(nota, f"{local}, ", False) if nota is not None else ():
            if isinstance(bloco, Bloco):
                bloco.nota = True
            yield bloco
