"""Estruturas comuns do Word no conferente avulso."""
import pytest
from docx import Document
from docx.opc.packuri import PackURI
from docx.opc.part import Part
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

from revisao.avulso import conferir_avulso

W = nsdecls("w")
CORPO = "O risco foi 1,0 (IC 95% 0,8 a 1,2) [1]. Houve resposta em 3/10 (30%) [2]."
REFS = ("[1] Nuvilha A. Relato de voo. 2020.", "[2] Brumel B. Outro voo. 2021.")


@pytest.fixture
def conferir(tmp_path):
    csv = tmp_path / "r.csv"
    csv.write_text("chave;valor\na;1,0\nb;0,8\nc;1,2\nd;10\ne;3\nf;30\n", encoding="utf-8")

    def rodar(doc):
        doc.save(tmp_path / "d.docx")
        return conferir_avulso(tmp_path / "d.docx", csv)
    return rodar


def montar(corpo=CORPO, titulo="Referências", refs=REFS, estilo=None):
    doc = Document()
    doc.add_heading("Resultados", 1)
    doc.add_paragraph(corpo)
    doc.add_heading(titulo, 1)
    for ref in refs:
        doc.add_paragraph(ref, style=estilo)
    return doc


def tabela(doc, linhas):
    t = doc.add_table(rows=len(linhas), cols=len(linhas[0]))
    for linha, campos in zip(t.rows, linhas):
        for celula, campo in zip(linha.cells, campos):
            celula.text = campo


SEM_NUMERO = tuple(r[4:] for r in REFS)
AUTORES = ("NUVILHA, A.; TRIVELO, B. Relato. Revista, 2020.", "DA BRUMEL, C. et al. Outro. Revista, 2021.")


@pytest.mark.parametrize("doc", [
    montar(),
    montar("The risk was 1.0 (95% CI 0.8 to 1.2) [1]. Response in 3/10 (30%) [2].", "References",
           ("1. Nuvilha A. Flight. 2020.", "2. Brumel B. Flight. 2021.")),
    montar(titulo="6 Referências"),
    montar(titulo="6. References"),
    montar(titulo="VI. Referências bibliográficas:"),
    montar(refs=("1 Nuvilha A. Relato. 2020.", "2 Brumel B. Voo. 2021.")),
    montar(refs=("1. Nuvilha A. Relato. 2020.\n2. Brumel B. Voo. 2021.",)),
    montar(refs=(REFS[0], "Disponível no acervo da pista.", REFS[1])),
    montar(refs=SEM_NUMERO, estilo="List Number"),
    montar("Houve efeito (NUVILHA; TRIVELO, 2020) e resposta (DA BRUMEL et al., 2021).", refs=AUTORES),
    montar("As shown by Nuvilha and Trivelo (2020) and Da Brumel et al. (2021), it works.", "References", AUTORES),
    montar("Dois relatos (1, 2) concordam."),
    montar("Dois relatos [1]–[2] concordam."),
    montar("Dois relatos [1, p. 3; 2, p. 7] concordam."),
    montar("Dois relatos concordam, segundo notas de campo."),
    montar("Um relato [1].", "Bibliografia"),
], ids=lambda _: "doc")
def test_documento_correto(conferir, doc):
    assert not conferir(doc)[0]


def test_lista_automatica_acusa_ausente(conferir):
    erros, _ = conferir(montar("Relatos [1, 2] e [5].", refs=SEM_NUMERO, estilo="List Number"))
    assert erros == ["§2 citação sem referência [5]."]


def test_autor_ausente_e_referencia_sem_citacao(conferir):
    erros, avisos = conferir(montar("Relato de Alvori et al. (2019).", refs=AUTORES))
    assert erros == ["§2 citação sem referência [alvori 2019]."]
    assert sum("sem citação reconhecida" in a for a in avisos) == 2
    erros, _ = conferir(montar("Um relato [1]."))
    assert erros == ["§5 referência sem citação [2]."]


def test_sem_lista_um_unico_aviso(conferir):
    doc = Document()
    doc.add_paragraph("Relatos [1], [2] e [3].")
    erros, avisos = conferir(doc)
    assert not erros and len(avisos) == 1 and "não foi reconhecida" in avisos[0]


def test_confere_depois_das_referencias(conferir):
    doc = montar()
    doc.add_heading("Tabela 1. Desfechos", 1)
    doc.add_paragraph("RR 1,5 (IC 95% 0,8 a 1,2), 3/10 (40%), IC 95% 1,2 a 0,8.")
    tabela(doc, [["Desfecho", "RR (IC 95%)"], ["Queda", "1,5 (0,8 a 1,2)"], ["Giro", "1,0 (1,2 a 0,8)"]])
    doc.add_paragraph("Relato ausente [7].")
    erros, _ = conferir(doc)
    assert len(erros) == 6
    assert sum("tabela" in e for e in erros) == 2 and any("[7]" in e for e in erros)


def test_erro_dentro_da_lista(conferir):
    erros, _ = conferir(montar(refs=(*REFS, "RR 1,5 (IC 95% 0,8 a 1,2).")))
    assert len(erros) == 1 and "fora do intervalo" in erros[0]


def test_tabela_de_caracteristicas(conferir):
    doc = montar()
    tabela(doc, [["Característica", "Grupo A (n = 50)", "Grupo B (n = 50)"],
                 ["Idade, média (DP)", "45,2 (12)", "44,8 (11)"], ["Homens, n (%)", "25 (50)", "20 (40)"],
                 ["Mediana [IIQ]", "5 [3–7]", "6 [2, 9]"]])
    assert not conferir(doc)[0]


def test_medida_de_outra_escala_na_tabela(conferir):
    doc = Document()
    tabela(doc, [["Eventos, n (IC 95%)", "Mortalidade (IC 95%)"], ["12 (0,8 a 1,6)", "12 (8% a 11%)"]])
    erros, avisos = conferir(doc)
    assert not erros and sum("fora do intervalo" in a for a in avisos) == 2


def test_colunas_vizinhas(conferir):
    doc = Document()
    tabela(doc, [["RR", "IC 95%", "n/N", "%"], ["1,5", "0,8 a 1,2", "3/10", "40"], ["1", "0,8 a 1,2", "3/10", "30"]])
    erros, _ = conferir(doc)
    assert len(erros) == 2 and all("linha 2" in e for e in erros)


def test_controle_de_conteudo(conferir):
    doc = montar("O risco foi 1,0 (IC 95% 0,8 a 1,2) ")
    doc.paragraphs[1]._p.append(parse_xml(
        f"<w:sdt {W}><w:sdtContent><w:r><w:t>[1], [2]</w:t></w:r></w:sdtContent></w:sdt>"))
    assert conferir(doc) == ([], [])
    doc.element.body.insert(1, parse_xml(
        f"<w:sdt {W}><w:sdtContent><w:p><w:r><w:t>RR 1,5 (IC 95% 0,8 a 1,2). TODO</w:t></w:r></w:p>"
        "</w:sdtContent></w:sdt>"))
    erros, _ = conferir(doc)
    assert len(erros) == 2 and all("§2" in e for e in erros)


def test_caixa_de_texto(conferir):
    doc = montar()
    doc.paragraphs[1].add_run()._r.append(parse_xml(
        f"<w:pict {W}><w:txbxContent><w:p><w:r><w:t>3/10 (40%)</w:t></w:r></w:p></w:txbxContent></w:pict>"))
    erros, _ = conferir(doc)
    assert len(erros) == 1 and "caixa de texto" in erros[0]


def test_sobrescrito(conferir):
    doc = montar("Risco de 1,0 (IC 95% 0,8 a 1,2)")
    doc.paragraphs[1].add_run("1,2").font.superscript = True
    assert conferir(doc) == ([], [])


@pytest.mark.parametrize("xml", [
    '<w:ins w:id="1" w:author="x"><w:r><w:t>novo</w:t></w:r></w:ins>',
    '<w:del w:id="1" w:author="x"><w:r><w:delText>velho</w:delText></w:r></w:del>',
    '<w:commentRangeStart w:id="0"/>',
])
def test_revisao_pendente(conferir, xml):
    doc = montar()
    doc.paragraphs[1]._p.append(parse_xml(xml.replace(" ", f" {W} ", 1)))
    erros, _ = conferir(doc)
    assert erros == ["Documento com revisões ou comentários pendentes."]


def com_notas(doc, notas, tipo="footnote", marca="", paragrafo=1):
    """Monte a parte de notas como o Word: separador, depois uma nota por item."""
    corpo = "".join(f'<w:{tipo} w:id="{i}">{x if x.startswith("<") else f"<w:p><w:r><w:{tipo}Ref/></w:r><w:r><w:t> {x}</w:t></w:r></w:p>"}</w:{tipo}>'
                    for i, x in enumerate(notas, 1))
    xml = (f'<w:{tipo}s {W}><w:{tipo} w:type="separator" w:id="-1"><w:p><w:r><w:t>XX%</w:t></w:r></w:p>'
           f'</w:{tipo}>{corpo}</w:{tipo}s>').encode()
    parte = Part(PackURI(f"/word/{tipo}s.xml"),
                 f"application/vnd.openxmlformats-officedocument.wordprocessingml.{tipo}s+xml", xml, doc.part.package)
    doc.part.relate_to(parte, f"http://schemas.openxmlformats.org/officeDocument/2006/relationships/{tipo}s")
    for i in range(1, len(notas) + 1):
        doc.paragraphs[paragrafo].add_run()._r.append(
            parse_xml(f'<w:{tipo}Reference {W} {marca} w:id="{i}"/>'))
    return doc


@pytest.mark.parametrize("tipo,nome", [("footnote", "nota de rodapé"), ("endnote", "nota de fim")])
def test_erros_nas_notas(conferir, tipo, nome):
    erros, avisos = conferir(com_notas(montar(), [
        "Sem problema: 3/10 (30%).", "RR 1,5 (IC 95% 0,8 a 1,2).", "Faltam XX% dos dados.", "Ver relato [7]."], tipo))
    assert erros == [f"{nome} 2, §1 estimativa 1,5 fora do intervalo (0,8 a 1,2).",
                     f'{nome} 3, §1 marca de rascunho em "Faltam XX% dos dados.".', f"{nome} 4, §1 citação sem referência [7]."]
    assert not any("lida" in a for a in avisos)


def test_nota_limpa_nao_gera_achado(conferir):
    assert conferir(com_notas(montar(), ["O risco foi 1,0 (IC 95% 0,8 a 1,2) [1]."])) == ([], [])


def test_citacao_so_na_nota(conferir):
    erros, avisos = conferir(com_notas(montar("Um relato [1]."), ["Outro relato [2]."]))
    assert (erros, avisos) == ([], [])


def test_obra_completa_na_nota(conferir):
    doc = com_notas(montar(), ["Trivelo C, et al. Dobras. Revista de Papel. 2019;12(3):45-9. doi:x"])
    assert conferir(doc) == ([], [])


def test_nota_depois_das_referencias_nao_vira_referencia(conferir):
    doc = com_notas(montar(), ["Referências", "1. Nota comum de 2020."])
    erros, _ = conferir(doc)
    assert erros == []


def test_tabela_e_revisao_na_nota(conferir):
    celula = '<w:tc><w:p><w:r><w:t>{}</w:t></w:r></w:p></w:tc>'
    tabela_xml = "<w:tbl><w:tr>" + celula.format("IC 95% 1,2 a 0,8") + "</w:tr></w:tbl><w:p/>"
    revisao = '<w:p><w:ins w:id="1" w:author="x"><w:r><w:t>novo</w:t></w:r></w:ins></w:p>'
    erros, _ = conferir(com_notas(montar(), [tabela_xml, revisao]))
    assert erros == ["Notas com revisões ou comentários pendentes.",
                     "nota de rodapé 1, tabela 1, linha 1, coluna 1, §1 intervalo invertido (1,2 a 0,8)."]


def test_ordem_simbolo_e_nota_sem_chamada(conferir):
    doc = com_notas(montar(), ["XX%"], marca='w:customMarkFollows="1"')
    assert conferir(doc)[0] == ['nota de rodapé com símbolo próprio, §1 marca de rascunho em "XX%".']
    doc = com_notas(montar(), ["Primeira.", "XX%"])
    chamadas = [r for r in doc.paragraphs[1]._p.iter(f"{{{doc.element.nsmap['w']}}}footnoteReference")]
    chamadas[0].set(f"{{{doc.element.nsmap['w']}}}id", "2")
    chamadas[1].getparent().remove(chamadas[1])
    assert conferir(doc)[0] == ['nota de rodapé 1, §1 marca de rascunho em "XX%".']


def test_nota_ausente(conferir):
    doc = montar("Um relato [1].")
    doc.paragraphs[1].add_run()._r.append(parse_xml(f'<w:footnoteReference {W} w:id="2"/>'))
    erros, avisos = conferir(doc)
    assert not erros and any("1 nota(s)" in a for a in avisos) and any("[2]" in a for a in avisos)


def test_notas_danificadas(conferir):
    doc = com_notas(montar(), ["Nota."])
    parte = next(r.target_part for r in doc.part.rels.values() if r.reltype.endswith("/footnotes"))
    parte._blob = parte.blob[:-20]
    with pytest.raises(ValueError, match="notas de rodapé ou de fim danificadas"):
        conferir(doc)
