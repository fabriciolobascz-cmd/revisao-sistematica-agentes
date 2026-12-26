import pytest
from docx import Document
from docx.shared import RGBColor

from revisao.avulso import conferir_avulso, intervalos, ler_resultados, porcentagens
from revisao.cli import main


@pytest.fixture
def arquivos(tmp_path):
    docx, csv = tmp_path / "ensaio.docx", tmp_path / "dados.csv"
    csv.write_text("key;value\nx;−1,2\ny;0,5\nz;1\nw;2,5\n", encoding="utf-8-sig")
    return docx, csv


@pytest.mark.parametrize("texto,esperado", [
    ("DM −3,1 (IC 95%: −2,3 a 0,42)", "fora do intervalo"),
    ("RR 1.5 (95% CI, 0.6–1.4)", "fora do intervalo"),
    ("IC de 95%: 1,2 até −3,0", "invertido"),
    ("CI 95% [2.0, -3.0]", "invertido"),
    ("intervalo de confiança de 95% 0,3 a 0,1", "invertido"),
    ("MD 0 (95% confidence interval -3 to -1)", "fora do intervalo"),
    ("DM −2 (IC95% −3–−2)", None),
    ("RR 0.8 (95% CI 0.7-0.9)", None),
    ("IC 95%: 0,1 a 0,2", None),
    ("Estudos [1, 2] e [3–6].", None),
])
def test_intervalos(texto, esperado):
    erros = list(intervalos(texto))
    if esperado:
        assert len(erros) == 1 and erros[0][0] and esperado in erros[0][1]
    else:
        assert not erros


@pytest.mark.parametrize("texto,falha", [
    ("1/3 (33,3%)", False), ("2/3 (66.7%)", False), ("33% (1 / 3)", False),
    ("50.1% (1/2)", True), ("1/3 = 33.0%", True), ("0/0 (0%)", False),
    ("3/2 (150%)", False), ("1/8 (13%)", False), ("1/8 (12,4%)", True),
])
def test_percentuais(texto, falha):
    assert any(certo for certo, _ in porcentagens(texto)) == falha


def test_aviso_sozinho(arquivos, capsys):
    docx, csv = arquivos
    doc = Document()
    doc.add_paragraph("MD −1.20 (95% CI −1.2 to 0.5). Score 73 [1, 3–4].")
    doc.add_paragraph("References")
    for n in (1, 3, 4):
        doc.add_paragraph(f"{n}. Glider report. 2024.")
    doc.save(docx)
    assert main(["conferir", str(docx), str(csv)]) == 0
    saida = capsys.readouterr().out
    assert "AVISO" in saida and "73 ausente" in saida and "1 aviso" in saida
    assert "2024" not in saida


def test_citacoes_e_rascunho(arquivos, capsys):
    docx, csv = arquivos
    doc = Document()
    doc.add_paragraph("Segundo Nuvilha (2020) e (Brumel et al., 2022) [LUM] [2].")
    doc.add_paragraph("Referências bibliográficas:")
    doc.add_paragraph("Nuvilha A. Relato de voo, 2020.")
    doc.add_paragraph("[LUM] Estudo fictício.")
    doc.add_paragraph("(1) Texto provisório. TODO")
    doc.save(docx)
    assert main(["conferir", str(docx), str(csv)]) == 1
    s = capsys.readouterr().out
    assert "citação sem referência [2]" in s and "referência sem citação [1]" in s
    assert "[brumel 2022]" in s and "marca de rascunho" in s
    assert "4 erro(s)" in s


def test_tabelas(arquivos):
    docx, csv = arquivos
    doc = Document()
    t = doc.add_table(rows=3, cols=4)
    for linha, valores in zip(t.rows, [
        ["Estimate", "95% CI", "n/N", "%"],
        ["1", "−1.2 to 0.5", "1/3", "32%"],
        ["0,5", "2,5 a 1", "2/3", "67"],
    ]):
        for c, valor in zip(linha.cells, valores):
            c.text = valor
    nota = t.cell(2, 0).add_table(rows=1, cols=2)
    nota.cell(0, 0).merge(nota.cell(0, 1)).text = "[[editar]] [ZUN]"
    doc.add_paragraph("Voos [LUM] [TRI].")
    doc.add_paragraph("Referências")
    doc.add_paragraph("[LUM] Relato fictício.")
    doc.add_paragraph("[TRI] Outro relato fictício.")
    doc.save(docx)
    erros, avisos = conferir_avulso(docx, csv)
    assert len(erros) == 5
    assert all("tabela" in e for e in erros)
    for trecho in ("fora do intervalo", "invertido", "incompatível", "rascunho", "[ZUN]"):
        assert any(trecho in e for e in erros)
    assert any("32%" in a for a in avisos)


def test_cores_e_csv_largo(arquivos):
    """A cor em só parte do parágrafo basta, mas vermelho e azul têm usos legítimos."""
    docx, csv = arquivos
    csv.write_text("study,mean,low,high\nA,1.5,1,2\n")
    doc = Document()
    doc.add_paragraph("1,50 (IC 95% 1 a 2).")
    p = doc.add_paragraph("Texto comum. ")
    p.add_run("Conferir").font.color.rgb = RGBColor.from_string("C00000")
    doc.save(docx)
    erros, avisos = conferir_avulso(docx, csv)
    assert not erros and len(avisos) == 1 and "§2 texto em vermelho" in avisos[0]


@pytest.mark.parametrize("dados", ["", "nome,valor\nx,NR\n", "x,y\n1,2,3\n"])
def test_entradas_invalidas(arquivos, dados):
    docx, csv = arquivos
    docx.write_bytes(b"defeito")
    assert main(["conferir", str(docx), str(csv)]) == 2
    csv.write_text(dados)
    with pytest.raises(ValueError):
        ler_resultados(csv)


def test_faixa_impossivel(arquivos, capsys):
    """Uma faixa estranha não interrompe a conferência do restante."""
    docx, csv = arquivos
    doc = Document()
    doc.add_paragraph("Fontes [4-1]. Escala (100-0). Data (2020-10-15).")
    doc.add_paragraph("RR 1,5 (IC 95% 0,8 a 1,2).")
    doc.save(docx)
    assert main(["conferir", str(docx), str(csv)]) == 1
    saida = capsys.readouterr().out
    assert "1 erro(s)" in saida and "fora do intervalo" in saida
