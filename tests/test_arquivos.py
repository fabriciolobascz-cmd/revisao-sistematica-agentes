"""Gravação protegida, arquivos defeituosos, mensagens e configuração do projeto."""
import os
import random
import re
import subprocess
import sys
import tomllib
import zipfile
from pathlib import Path

import pytest
from docx import Document

from revisao import arquivos
from revisao.cli import main
from revisao.metanalise import CAMPOS

ANTIGO = b"trabalho anterior"
COMANDOS = {
    "analisar": (["exemplo/estudos.csv"], ["x.csv"]),
    "metanalise": (["exemplo/voos.csv"], ["x.csv", "floresta.png", "floresta.svg", "relatorio.txt"]),
    "gerar": (["exemplo/manuscrito.txt", "contagens.csv"], ["x.docx"]),
    "comparar": (["exemplo/a.csv", "exemplo/b.csv"], ["x.csv"]),
}


@pytest.mark.parametrize("acao,existente", [(a, n) for a, (_, saidas) in COMANDOS.items() for n in saidas])
def test_nao_sobrescreve(tmp_path, capsys, acao, existente):
    entradas, saidas = COMANDOS[acao]
    contagens = tmp_path / "contagens.csv"
    assert main(["analisar", "exemplo/estudos.csv", str(contagens)]) == 0
    entradas = [str(contagens) if e == "contagens.csv" else e for e in entradas]
    pasta = tmp_path / "meu"
    pasta.mkdir()
    (pasta / existente).write_bytes(ANTIGO)
    cmd = [acao, *entradas, str(pasta / saidas[0])]
    assert main(cmd) == 2
    erro = capsys.readouterr().err
    assert existente in erro and "--sobrescrever" in erro
    # Nenhuma das outras saídas chegou a ser criada.
    assert [p.name for p in pasta.iterdir()] == [existente]
    assert (pasta / existente).read_bytes() == ANTIGO
    assert main([*cmd, "--sobrescrever"]) == 0
    assert {p.name for p in pasta.iterdir()} == set(saidas)
    assert (pasta / existente).read_bytes() != ANTIGO


def test_comparar_preserva_decisao_humana(tmp_path, capsys):
    destino = tmp_path / "decisoes.csv"
    cmd = ["comparar", "exemplo/a.csv", "exemplo/b.csv", str(destino)]
    assert main(cmd) == 0
    texto = destino.read_text(encoding="utf-8-sig")
    linhas = texto.splitlines()
    linhas[-1] = linhas[-1][:-1] + "sim,consenso"
    destino.write_text("\n".join(linhas), encoding="utf-8-sig")
    antes = destino.read_bytes()
    assert main(cmd) == 2
    assert "1 linha(s) com decisão humana" in capsys.readouterr().err
    assert destino.read_bytes() == antes


def test_saida_bloqueada_nao_grava_as_outras(tmp_path, monkeypatch, capsys):
    destino, svg = tmp_path / "x.csv", tmp_path / "floresta.svg"
    destino.write_bytes(ANTIGO)
    svg.write_bytes(ANTIGO)
    abrir = Path.open

    def bloqueado(self, mode="r", *args, **kwargs):
        if self == svg and "+" in mode:
            raise PermissionError(13, "bloqueado", str(self))
        return abrir(self, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", bloqueado)
    assert main(["metanalise", "exemplo/voos.csv", str(destino), "--sobrescrever"]) == 2
    assert "feche-o no Word" in capsys.readouterr().err
    assert destino.read_bytes() == ANTIGO and not (tmp_path / "relatorio.txt").exists()


def test_erro_na_entrada_nao_apaga_saida(tmp_path):
    entrada, destino = tmp_path / "e.csv", tmp_path / "x.csv"
    entrada.write_text(",".join(CAMPOS) + "\nX,dez,2,20,4,2,20,3,5\n")
    destino.write_bytes(ANTIGO)
    assert main(["metanalise", str(entrada), str(destino), "--sobrescrever"]) == 2
    assert destino.read_bytes() == ANTIGO


@pytest.fixture
def docx(tmp_path):
    doc = Document()
    doc.add_paragraph("RR 1,0 (IC 95% 0,8 a 1,2).")
    doc.save(tmp_path / "ok.docx")
    (tmp_path / "r.csv").write_text("chave;valor\na;1,0\nb;0,8\nc;1,2\n", encoding="utf-8")
    return tmp_path / "ok.docx"


def conferir(caminho, capsys):
    codigo = main(["conferir", str(caminho), str(caminho.with_name("r.csv"))])
    return codigo, capsys.readouterr().err


def trocar(origem, corpo):
    destino = origem.with_name("x.docx")
    with zipfile.ZipFile(origem) as z, zipfile.ZipFile(destino, "w", zipfile.ZIP_DEFLATED) as w:
        for nome in z.namelist():
            w.writestr(nome, corpo if nome == "word/document.xml" else z.read(nome))
    return destino


XML = '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">{}</w:document>'
SPAN = "<w:body><w:tbl><w:tr><w:tc><w:tcPr><w:gridSpan w:val=\"{}\"/></w:tcPr><w:p/></w:tc></w:tr></w:tbl></w:body>"


@pytest.mark.parametrize("corpo", [XML.format(""), "<a/>", "<w:document", ""])
def test_docx_sem_corpo(docx, capsys, corpo):
    codigo, erro = conferir(trocar(docx, corpo), capsys)
    assert codigo == 2 and "não é um DOCX válido ou está danificado" in erro


def test_docx_danificado_ao_acaso(docx, capsys):
    original, sorteio = docx.read_bytes(), random.Random(7)
    alvo = docx.with_name("x.docx")
    codigos = set()
    for _ in range(150):
        dados = bytearray(original)
        for _ in range(sorteio.choice([1, 3, 20])):
            dados[sorteio.randrange(len(dados))] = sorteio.randrange(256)
        alvo.write_bytes(dados)
        codigos.add(conferir(alvo, capsys)[0])
    assert codigos <= {0, 1, 2} and 2 in codigos


def test_docx_com_senha(docx, capsys):
    dados = bytearray(docx.read_bytes())
    for marca, posicao in ((b"PK\x01\x02", 8), (b"PK\x03\x04", 6)):
        for m in re.finditer(re.escape(marca), bytes(dados)):
            dados[m.start() + posicao] |= 1
    alvo = docx.with_name("x.docx")
    alvo.write_bytes(dados)
    codigo, erro = conferir(alvo, capsys)
    assert codigo == 2 and "sem senha" in erro


@pytest.mark.parametrize("valor", ["100000000", "64", "0", "x", "-1"])
def test_limite_de_colunas(docx, capsys, valor):
    codigo, erro = conferir(trocar(docx, XML.format(SPAN.format(valor))), capsys)
    assert codigo == 2 and "mesclagem" in erro
    assert conferir(trocar(docx, XML.format(SPAN.format(63))), capsys)[0] == 0


def test_limite_descompactado(docx, capsys, monkeypatch):
    monkeypatch.setattr(arquivos, "LIMITE_XML", 1_000_000)
    assert conferir(docx, capsys)[0] == 0
    corpo = "<w:body><w:p><w:r><w:t>" + "1 " * 600_000 + "</w:t></w:r></w:p></w:body>"
    codigo, erro = conferir(trocar(docx, XML.format(corpo)), capsys)
    assert codigo == 2 and "tamanho aceito" in erro
    monkeypatch.setattr(arquivos, "LIMITE_XML", 30_000_000)
    monkeypatch.setattr(arquivos, "LIMITE_TEXTO", 100)
    assert conferir(docx, capsys)[0] == 0
    codigo, erro = conferir(trocar(docx, XML.format(corpo)), capsys)
    assert codigo == 2 and "tamanho aceito" in erro


def test_contar_e_conferir_com_modelo_usam_a_mesma_abertura(docx, capsys):
    ruim = trocar(docx, "<a/>")
    assert main(["contar", str(ruim)]) == 2
    assert "danificado" in capsys.readouterr().err


@pytest.mark.parametrize("dados,trecho", [
    ("estudo,média\n".encode("cp1252"), "CSV UTF-8"),
    ("a;b\n".encode("utf-16"), "CSV UTF-8"),
    (b"a,b\n1,2\n", "Cabeçalho esperado"),
    ((",".join(CAMPOS) + '\n"A,1,2\n').encode(), "aspas abertas"),
])
def test_mensagens_de_csv(tmp_path, capsys, dados, trecho):
    entrada = tmp_path / "e.csv"
    entrada.write_bytes(dados)
    assert main(["metanalise", str(entrada), str(tmp_path / "x.csv")]) == 2
    erro = capsys.readouterr().err
    assert trecho in erro and "codec" not in erro


def test_arquivo_inexistente(tmp_path, capsys):
    assert main(["contar", str(tmp_path / "nao.docx")]) == 2
    assert "não encontrado" in capsys.readouterr().err


@pytest.mark.parametrize("separador", [";", "\t"])
def test_separador_do_excel(tmp_path, separador):
    entrada = tmp_path / "a.csv"
    texto = Path("exemplo/a.csv").read_text(encoding="utf-8")
    entrada.write_text(texto.replace(",", separador), encoding="utf-8-sig")
    assert main(["comparar", str(entrada), "exemplo/b.csv", str(tmp_path / "x.csv")]) == 0


def test_saida_redirecionada_sem_pythonutf8(docx):
    """Reproduza o Windows com cp1252, em qualquer sistema."""
    doc = Document()
    doc.add_paragraph("DM −3,1 (IC 95% −2,3 a 0,4). Valor de κ. Sobre Şahin, −7.")
    doc.save(docx)
    ambiente = {k: v for k, v in os.environ.items() if k != "PYTHONUTF8"}
    ambiente.update(PYTHONIOENCODING="cp1252", PYTHONPATH=os.getcwd())
    r = subprocess.run([sys.executable, "-m", "revisao", "conferir", str(docx), str(docx.with_name("r.csv"))],
                       capture_output=True, env=ambiente)
    saida = r.stdout.decode("utf-8")
    assert r.returncode == 1 and not r.stderr
    assert "Conferência avulsa" in saida and "fora do intervalo" in saida


def test_configuracao_do_projeto():
    projeto = tomllib.loads(Path("pyproject.toml").read_text(encoding="utf-8"))
    assert all("<" in d for d in projeto["project"]["dependencies"])
    ci = Path(".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "timeout-minutes:" in ci and "PYTHONUTF8" not in ci
    licenca = Path("LICENSE").read_text(encoding="utf-8")
    assert licenca.startswith("MIT License") and licenca.rstrip().endswith("SOFTWARE.")
    assert "CC BY" in Path("LICENSE-TEXTOS.md").read_text(encoding="utf-8")
    citacao = Path("CITATION.cff").read_text(encoding="utf-8")
    assert f'version: "{projeto["project"]["version"]}"' in citacao
    assert re.search(r'^date-released: "20\d\d-\d\d-\d\d"$', citacao, re.M)
    ignorados = Path(".gitignore").read_text(encoding="utf-8").splitlines()
    assert {"/*.csv", "*.xlsx"} <= set(ignorados)
    for papel in "ab":
        cabecalho = Path(f".claude/agents/revisor-{papel}.md").read_text(encoding="utf-8").split("---")[1]
        assert "tools: Read, Grep, Glob\n" in cabecalho
