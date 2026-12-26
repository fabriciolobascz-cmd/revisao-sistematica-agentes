import shutil
from pathlib import Path

import pytest
from docx import Document
from docx.shared import RGBColor

from revisao.cli import main
from revisao.dados import numeros
from revisao.manuscrito import AZUL, VERMELHO, contar, gerar

DOC = Path("saida/manuscrito.docx")
CSV = Path("saida/resultados.csv")
MODELO = Path("exemplo/manuscrito.txt")
LIMITES = Path("exemplo/revista.toml")


@pytest.fixture
def exemplo(tmp_path, monkeypatch):
    shutil.copytree("exemplo", tmp_path / "exemplo")
    monkeypatch.chdir(tmp_path)
    DOC.parent.mkdir()
    assert main(["analisar", "exemplo/estudos.csv", str(CSV)]) == 0
    assert main(["gerar", str(MODELO), str(CSV), str(DOC)]) == 0
    return Document(DOC)


def conferir():
    return main(["conferir_manuscrito", str(DOC), str(CSV), str(MODELO), str(LIMITES)])


def test_calculo_e_contagem(exemplo):
    assert numeros(CSV) == {"estudos": "3", "aros": "4,33", "alvos": "2,33"}
    assert contar(exemplo) == 88
    assert conferir() == 0


@pytest.mark.parametrize(("antes", "depois", "alerta"), [
    ("4,33", "2,33", "número aros"),
    ("4,33 aros e 2,33", "2,33 aros e 4,33", "número alvos"),
    ("2,33", "", "ausente"),
    ("2,33", "2,33%", "número alvos"),
    ("por pista", "por pista 77", "número extra"),
    ("[LUM]", "[XYZ]", "Citação sem referência"),
    ("[LUM]", "[lum]", "chave bibliográfica inválida"),
    ("[LUM]", "", "Referência sem citação"),
    ("por pista", "[[editar]]", "marcação residual"),
])
def test_edicao_docx(exemplo, capsys, antes, depois, alerta):
    p = next(p for p in exemplo.paragraphs if "Nos " in p.text)
    assert antes in p.text
    p.text = p.text.replace(antes, depois)
    exemplo.save(DOC)
    assert conferir() == 1
    assert alerta in capsys.readouterr().out


def test_uma_palavra_acima(exemplo, capsys):
    LIM = contar(exemplo)
    LIMITES.write_text(f"palavras = {LIM}\nreferencias = 3\n", encoding="utf-8")
    assert conferir() == 0
    p = exemplo.paragraphs[2]
    p.add_run(" Extra")
    exemplo.save(DOC)
    assert conferir() == 1
    assert f"{LIM + 1} > {LIM}" in capsys.readouterr().out


def test_limite_de_referencias(exemplo, capsys):
    LIMITES.write_text("palavras = 130\nreferencias = 2", encoding="utf-8")
    assert conferir() == 1
    assert "Limite de referencias" in capsys.readouterr().out


@pytest.mark.parametrize(("cor", "alerta"), [
    (VERMELHO, "nota vermelha"), ("FF0000", "nota vermelha"), (AZUL, "etapa humana"),
])
def test_cor_sem_delimitador(exemplo, capsys, cor, alerta):
    exemplo.paragraphs[-1].runs[0].font.color.rgb = RGBColor.from_string(cor)
    exemplo.save(DOC)
    assert conferir() == 1
    assert alerta in capsys.readouterr().out


def test_cores_e_contagem(exemplo):
    texto = MODELO.read_text(encoding="utf-8")
    MODELO.write_text(texto.replace("Nos ", "[[nota interna]] ⟦etapa pendente⟧ Nos "), encoding="utf-8")
    gerar(MODELO, CSV, DOC)
    doc = Document(DOC)
    cores = {r.text: str(r.font.color.rgb) for p in doc.paragraphs for r in p.runs}
    assert cores["nota interna"] == VERMELHO
    assert cores["etapa pendente"] == AZUL
    assert contar(doc) == contar(exemplo) + 2
    assert conferir() == 1
    for p in doc.paragraphs:
        p.text = p.text
    doc.save(DOC)
    assert conferir() == 1


@pytest.mark.parametrize("trecho", ["[[nota", "⟦nota]]", "50", "{{ausente}}", "{{aros}}%"])
def test_modelo_invalido(exemplo, trecho):
    MODELO.write_text(MODELO.read_text(encoding="utf-8") + "\n" + trecho, encoding="utf-8")
    assert conferir() == 2


@pytest.mark.parametrize("extra", ["aros,5", "extra,NaN", "extra,", "extra,3,2"])
def test_csv_invalido(exemplo, extra):
    with CSV.open("a", encoding="utf-8") as f:
        f.write(extra + "\n")
    assert conferir() == 2


def test_sinal_e_percentual(exemplo):
    CSV.write_text("chave,valor\nestudos,3\naros,-2.50\nalvos,+0.02%\n", encoding="utf-8")
    gerar(MODELO, CSV, DOC)
    assert conferir() == 0
    assert "-2,50" in Document(DOC).paragraphs[6].text


def test_documento_fora_do_formato(exemplo):
    exemplo.add_table(rows=1, cols=1)
    exemplo.save(DOC)
    assert conferir() == 1
    DOC.write_bytes(b"invalido")
    assert conferir() == 2


def test_exemplo_completo(tmp_path, monkeypatch, capsys):
    shutil.copytree("exemplo", tmp_path / "exemplo")
    monkeypatch.chdir(tmp_path)
    assert main(["exemplo"]) == 0
    cmd = ["conferir_manuscrito", str(DOC), str(CSV), "exemplo/sintese.txt", str(LIMITES)]
    doc = Document(DOC)
    assert len(doc.inline_shapes) == 1
    tabela = doc.tables[0]
    assert len(tabela.rows) == 4
    assert tabela.cell(2, 3).text == "-0,31 a 2,12"
    assert numeros(CSV)["aros"] == "4,33"
    tabela.cell(2, 3).text = "0,31 a 2,12"
    doc.save(DOC)
    assert main(cmd) == 1
    assert "número aleatorio_inf" in capsys.readouterr().out
    tabela.cell(2, 3).text = "-0,31 a 2,12"
    doc.save(DOC)
    assert main(cmd) == 0
    tabela.cell(2, 0).add_paragraph("nota")
    doc.save(DOC)
    assert main(cmd) == 1
    assert "parágrafos extras" in capsys.readouterr().out
    assert main(["exemplo"]) == 0
    Path("saida/floresta.png").write_bytes(b"outra figura")
    assert main(cmd) == 1
    assert "Figura diferente" in capsys.readouterr().out


@pytest.mark.parametrize("trecho", ["| sem fim", "| a | b |\n| a | b | c |"])
def test_modelo_tabela_invalida(exemplo, trecho):
    MODELO.write_text(MODELO.read_text(encoding="utf-8") + "\n" + trecho, encoding="utf-8")
    assert conferir() == 2


def test_referencia_repetida(exemplo, capsys):
    MODELO.write_text(MODELO.read_text(encoding="utf-8") + "\n[LUM] Outra entrada.\n", encoding="utf-8")
    gerar(MODELO, CSV, DOC)
    assert conferir() == 1
    assert "Referência repetida [LUM]" in capsys.readouterr().out


def test_revista_malformada(exemplo, capsys):
    LIMITES.write_text("palavras: 130", encoding="utf-8")
    assert conferir() == 2
    assert "Confira a escrita de revista.toml" in capsys.readouterr().err
