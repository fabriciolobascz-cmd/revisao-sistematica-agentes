from pathlib import Path
import shutil
import subprocess

import pytest
from docx import Document

from revisao.privacidade import LOCAL, inspecionar, main, verificar


@pytest.mark.skipif(not Path(".git").exists() or shutil.which("git") is None,
                    reason="Requer Git e um clone.")
def test_repositorio():
    assert not Path("termos.modelo.txt").read_bytes().strip()
    assert main([] if Path(LOCAL).exists() else ["--publico"]) == 0


@pytest.mark.parametrize("texto", [
    "abc" + chr(64) + "x.invalid",
    "-".join(["0000"] * 4),
    "Z" + ":" + chr(92) + "Users" + chr(92) + "x",
    "/" + "home" + "/x",
    "CRD" + "9" * 10,
    chr(64) + "xpto",
    "SÊG" + "REDO",
])
def test_positivos(texto):
    assert verificar(texto, {"segredo"})


def test_docx_metadados_e_runs(tmp_path):
    doc = Document()
    doc.core_properties.author = "termo_de_teste"
    p = doc.add_paragraph("frag")
    p.add_run("mento")
    arq = tmp_path / "teste.docx"
    doc.save(arq)
    for palavra in ("termo_de_teste", "fragmento"):
        assert "termo local" in inspecionar(arq.name, arq.read_bytes(), {palavra})


def test_sem_lista_nao_passa(tmp_path):
    vazio = tmp_path / "vazio"
    assert main(["--termos", str(vazio)]) == 2
    vazio.touch()
    assert main(["--termos", str(vazio)]) == 2


@pytest.mark.skipif(shutil.which("git") is None, reason="Requer Git.")
def test_indice_diferente_do_arquivo(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    subprocess.run(["git", "init", "--quiet", "--template="], check=True)
    Path(".gitignore").write_text(LOCAL + "\n")
    privado = "reservado_para_teste"
    Path(LOCAL).write_text(privado)
    texto = Path("texto.md")
    texto.write_text(privado)
    subprocess.run(["git", "add", "texto.md"], check=True)
    texto.write_text("texto corrigido")
    assert main([]) == 1
    resultado = capsys.readouterr().out
    assert "termo local" in resultado
    assert privado not in resultado
    subprocess.run(["git", "add", "texto.md"], check=True)
    assert main([]) == 0


def test_atribuicao_restrita():
    from revisao.privacidade import AUTORIA
    for nome, linhas in AUTORIA.items():
        for linha in linhas:
            lista = {linha.lower().split()[-1]}
            dados = linha.encode()
            assert not inspecionar(nome, dados, lista)
            assert inspecionar("outro.txt", dados, lista)
            assert inspecionar(nome, dados + b" extra", lista)
            assert inspecionar(nome, dados + b"\nprivado", {"privado"})
