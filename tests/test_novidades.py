"""Regras e comandos da versão 0.3. Todas as frases são fictícias."""
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest
from docx import Document

from revisao.avulso import conferir_avulso
from revisao.cli import main
from revisao.floresta import duas_casas
from revisao.janela import conferir_arquivo, gravar_lista
from revisao.privacidade import inspecionar
from revisao.retomada import executar


@pytest.fixture
def achados(tmp_path):
    def rodar(*itens):
        doc = Document()
        for item in itens:
            if isinstance(item, str):
                doc.add_paragraph(item)
                continue
            tabela = doc.add_table(len(item), len(item[0]))
            for i, linha in enumerate(item):
                for j, texto in enumerate(linha):
                    tabela.cell(i, j).text = texto
        doc.save(tmp_path / "a.docx")
        return conferir_avulso(tmp_path / "a.docx")
    return rodar


ERROS = """Valor de p = 1,2 no desfecho principal.
The p value was 1.2 for the primary outcome.
Foram incluídos XX estudos com 1240 planadores.
A distância foi de XX metros.
Hit rate was XX% in both groups."""

AVISOS = """O acerto teve p = 0,000.
Acertaram 70 de 60 participantes.
Dos 120 participantes, 45 (47,5%) acertaram.
Of 250 pilots screened, 200 (70%) were randomised.
RR 1,30 (IC 95% 1,05 a 1,60; p = 0,40).
RR 0.90 (95% CI 0.70 to 1.15; p = 0.01).
DM 2,0 (IC 95% 0,5 a 3,5; p = 0,30).
RR 2,40 (IC 95% 1,20 a 2,70).
MD 3.4 (95% CI 0.5 to 3.6).
O grupo voou 1,5 m a menos que o controle (IC 95% 1,8 a 2,6).
Houve redução de 4,2 m na distância (IC 95% -3,1 a -2,3)."""

CERTAS = """O teste exato teve p = 1,00.
O modelo usou p = 3 variáveis.
A concentração de p foi 1,2 mg/dL.
RR 1,30 (IC 95% 1,05 a 1,60; p = 0,02).
RR 1,30 (IC 95% 1,00 a 1,69; p = 0,05).
RR 0,90 (IC 95% 0,70 a 1,15; p = 0,40).
RR 1,30 (IC 95% 1,05 a 1,60; p para interação = 0,40).
RR 1,30 (IC 95% 1,05 a 1,60), p = 0,40 no teste unilateral.
OR 2,00 (IC 95% 1,00 a 4,00).
HR 0.76 (95% CI 0.61 to 0.95; p = 0.016).
DM 2,0 (IC 95% 0,5 a 3,5; p = 0,009).
A média foi 5,0 (IC 95% 4,0 a 6,0; p = 0,40).
A mediana foi 3,0 (IC 95% 1,0 a 9,0).
Ocorreram 35 eventos em 30 participantes.
Dos 120 participantes, 45 (37,5%) acertaram.
P-value = 3.1 × 10−9 in the pooled sample.
O valor de p = 5,2 × 10^-4 foi o menor.
The lowest p-value = 3e-5 was in track 2.
Only a P value < 5E-8 was accepted.
The peak had a -log10 p-value of 8.2 in track 4.
Os valores de p de 12 comparações foram corrigidos.
We used a cohort from 2015 of 340 pilots.
The mean reduction in distance was 12.1 m (95% CI −15.0 to −9.2).
A diminuição média, ajustada por idade, foi de 4,2 kg (IC 95% -6,1 a -2,3).
A perda de peso foi de 5,2 kg (IC 95% -6,4 a -4,0).
The decrease in HbA1c was 1.1% (95% CI -1.4% to -0.8%).
Os genótipos XX e XY foram comparados.
No século XX, os planadores mudaram.
Houve redução de 4,2 m na distância (IC 95% -6,1 a -2,3).
Houve redução de 4,2 m na distância (IC 95% 2,3 a 6,1).
O voo durou 1,5 h a mais (IC 95% 30 a 150 min)."""


@pytest.mark.parametrize("frase", ERROS.splitlines())
def test_erros_novos(achados, frase):
    assert len(achados(frase)[0]) == 1


@pytest.mark.parametrize("frase", AVISOS.splitlines())
def test_duvidas_novas(achados, frase):
    erros, avisos = achados(frase)
    assert not erros and avisos


@pytest.mark.parametrize("frase", CERTAS.splitlines())
def test_frases_certas(achados, frase):
    assert achados(frase) == ([], [])


CABECALHO = ["Item", "Dobra (n = 52)", "Plana (n = 48)", "Total (n = 100)"]


def test_soma_dos_grupos(achados):
    certa = [CABECALHO, ["Acertos", "20 (38,5%)", "25 (52,1%)", "45 (45,0%)"], ["Idade média", "20 (3)", "25 (4)", "22 (3)"]]
    assert achados(certa) == ([], [])
    certa[1][3] = "47 (47,0%)"
    erros, avisos = achados(certa)
    assert erros == ["tabela 1, linha 2, os grupos somam 45, mas o total diz 47."] and not avisos
    # Se os n não fecham, pode faltar um grupo na tabela.
    certa[0] = ["Item", "Dobra (n = 52)", "Plana (n = 40)", "Total (n = 100)"]
    assert not achados(certa)[0]


def test_grupo_maior_nao_e_total(achados):
    assert achados([["Evento", "Placebo (n = 100)", "Dose A (n = 50)", "Dose B (n = 50)"],
                    ["Queda", "12 (12,0%)", "9 (18,0%)", "11 (22,0%)"]]) == ([], [])
    assert achados([["Item, n (%) ou média (DP)", "A (n = 50)", "B (n = 50)", "Total (n = 100)"],
                    ["Peso, kg", "82 (14)", "80 (13)", "81 (14)"]]) == ([], [])


@pytest.mark.parametrize("frase", ["XX patients with congenital adrenal hyperplasia were raised as girls.",
                                   "In ovotesticular disorder, most XX cases had a uterus."])
def test_cariotipo_nao_e_erro(achados, frase):
    assert not achados(frase)[0]


def test_lista_nunca_substitui_o_artigo(tmp_path):
    artigo = tmp_path / "a.docx"
    artigo.write_bytes(b"PK")
    for nome in (artigo, tmp_path / "outro.docx"):
        with pytest.raises(ValueError):
            gravar_lista(nome, "ERRO", [artigo, ""])
    assert artigo.read_bytes() == b"PK"
    gravar_lista(tmp_path / "a.txt", "ERRO", [artigo, ""])
    assert (tmp_path / "a.txt").read_text(encoding="utf-8-sig") == "ERRO"


def test_textos_longos(achados):
    inicio = time.monotonic()
    achados("I-" * 20_000, "Ala-Gly-Ser-" * 4_000)
    assert time.monotonic() - inicio < 15


def test_coluna_com_total(achados):
    erros, avisos = achados([["Item", "Total (n = 200)"], ["Acertos", "110 (65,0%)"], ["Quedas", "46 (23,0%)"]])
    assert not erros and len(avisos) == 1 and "110 de 200" in avisos[0]


CORPO = ("Os planadores voaram na pista coberta, com vento medido antes de cada série. " * 6).strip()


def test_resumo_contra_corpo(achados):
    def rodar(numero, inicio="1. Introdução"):
        return achados("Resumo", f"O acerto foi de {numero} na pista.", inicio, CORPO, "O acerto foi de 14,23%.")

    assert rodar("14,23%") == rodar("14,2%") == rodar("14%") == ([], [])
    erros, avisos = rodar("12,4%")
    assert not erros and len(avisos) == 1 and "12,4%" in avisos[0]
    assert rodar("12,4%", "Texto sem título.") == ([], [])


def test_cor_agrupada_e_none_na_tabela(tmp_path):
    from docx.shared import RGBColor
    doc = Document()
    for texto in ("Um.", "Dois."):
        doc.add_paragraph().add_run(texto).font.color.rgb = RGBColor(255, 0, 0)
    doc.add_table(1, 1).cell(0, 0).text = "None"
    doc.save(tmp_path / "a.docx")
    erros, avisos = conferir_avulso(tmp_path / "a.docx")
    assert not erros and len(avisos) == 1 and "§1; §2" in avisos[0]


def test_sem_csv_e_salvar(tmp_path, capsys, monkeypatch):
    monkeypatch.chdir(tmp_path)
    doc = Document()
    doc.add_paragraph("Ao todo, 3/10 (40%) acertaram.")
    doc.save("a.docx")
    assert main(["conferir", "a.docx", "--salvar", "achados.txt"]) == 1
    saida = capsys.readouterr().out
    assert "Sem CSV" in saida and Path("achados.txt").read_text(encoding="utf-8-sig") == saida
    assert main(["conferir", "a.docx", "--salvar", "achados.txt"]) == 2
    assert "--sobrescrever" in capsys.readouterr().err
    assert main(["conferir", "a.docx", "--salvar", "a.docx", "--sobrescrever"]) == 2
    texto, falhou = conferir_arquivo("a.docx")
    assert not falhou and texto + "\n" == saida
    assert conferir_arquivo("nao.docx")[1]


def test_formulas_ficam_como_texto(tmp_path):
    cabecalho = "estudo,item,resposta,evidencia\n"
    (tmp_path / "a.csv").write_text(cabecalho + "E1,i,=1+1,@1+2\nE1,j,-3.5,+2 m\n", encoding="utf-8")
    (tmp_path / "b.csv").write_text(cabecalho + "E1,i,2,x\nE1,j,-3.5,x\n,,,\n", encoding="utf-8")
    assert main(["comparar", *(str(tmp_path / n) for n in ("a.csv", "b.csv", "c.csv"))]) == 0
    linhas = (tmp_path / "c.csv").read_text(encoding="utf-8-sig").splitlines()
    assert linhas[1].startswith("E1,i,'=1+1,2,'@1+2") and linhas[2].startswith("E1,j,-3.5,-3.5,'+2 m")


def test_menos_zero():
    assert [duas_casas(v) for v in (-0.004, 0.0, -0.006)] == ["0.00", "0.00", "-0.01"]


def test_privacidade_nao_ignora_partes(tmp_path):
    import io
    import zipfile
    dados = io.BytesIO()
    with zipfile.ZipFile(dados, "w") as z:
        z.writestr("word/NOTA.XML", "<a>termo raro</a>")
        z.writestr("word/embeddings/x.bin", b"\0")
    assert inspecionar("a.docx", dados.getvalue(), {"termo raro"}) == {"termo local", "binário não inspecionado"}


def test_retomar_outro_comando_e_log_danificado(tmp_path):
    assert executar(tmp_path, [sys.executable, "-c", ""], espera=0) == 0
    with pytest.raises(ValueError, match="outro comando"):
        executar(tmp_path, [sys.executable, "-c", "1"], espera=0)
    (tmp_path / "log.jsonl").write_text(json.dumps({"tentativa": 1}) + "\n", encoding="utf-8")
    with pytest.raises(ValueError, match="danificada"):
        executar(tmp_path, [sys.executable, "-c", ""], espera=0)
    assert not (tmp_path / "execucao.lock").exists()


def test_prazo_encerra_os_filhos(tmp_path):
    marca = tmp_path / "vivo"
    neto = f"import time,pathlib; time.sleep(5); pathlib.Path({str(marca)!r}).write_text('x')"
    filho = f"import subprocess,sys; subprocess.run([sys.executable,'-c',{neto!r}])"
    assert executar(tmp_path / "log", [sys.executable, "-c", filho], tentativas=1, espera=0, prazo=2) == 1
    time.sleep(5)
    assert not marca.exists()


def test_programa_inexistente(tmp_path, capsys):
    assert main(["retomar", "--pasta", str(tmp_path), "--", "programa-que-nao-existe"]) == 2
    assert "comando depois de --" in capsys.readouterr().err or os.name == "posix"


def test_conferir_manuscrito_recusa_nota_no_exemplo(tmp_path, monkeypatch, capsys):
    raiz = Path.cwd()
    assert main(["exemplo"]) == 0
    doc = Document("saida/manuscrito.docx")
    doc.sections[0].header.paragraphs[0].text = "Cabeçalho"
    doc.save(tmp_path / "m.docx")
    capsys.readouterr()
    assert main(["conferir_manuscrito", str(tmp_path / "m.docx"), str(raiz / "saida/resultados.csv"),
                 "exemplo/sintese.txt", "exemplo/revista.toml"]) == 1
    assert "Cabeçalho ou rodapé" in capsys.readouterr().out


def test_estilos_em_cadeia_longa(tmp_path):
    from docx.enum.style import WD_STYLE_TYPE
    doc = Document()
    anterior = doc.styles["Normal"]
    for i in range(400):
        estilo = doc.styles.add_style(f"E{i}", WD_STYLE_TYPE.PARAGRAPH)
        estilo.base_style, anterior = anterior, estilo
    for _ in range(300):
        doc.add_paragraph("Texto.", style=anterior)
    doc.save(tmp_path / "a.docx")
    inicio = time.monotonic()
    assert conferir_avulso(tmp_path / "a.docx") == ([], [])
    assert time.monotonic() - inicio < 20


def test_janela_existe_na_ajuda():
    r = subprocess.run([sys.executable, "-m", "revisao", "--help"], capture_output=True, text=True, encoding="utf-8",
                       env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    assert r.returncode == 0 and "janela" in r.stdout
