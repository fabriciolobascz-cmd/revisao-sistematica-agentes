import csv
import json
import sys

import pytest

from revisao.cli import main
from revisao.dados import analisar, comparar
from revisao.retomada import executar


def test_comparacao(tmp_path):
    b = tmp_path / "b.csv"
    b.write_text("estudo,item,resposta,evidencia\nFicticio-Lumavo,aros,SIM,Teste\n"
                 "Ficticio-X,asas,não,Teste\n", encoding="utf-8")
    destino = tmp_path / "pendentes.csv"
    assert comparar("exemplo/a.csv", b, destino) == (3, 2)
    with destino.open(encoding="utf-8-sig") as arquivo:
        linhas = list(csv.DictReader(arquivo))
    assert [r["situacao"] for r in linhas] == ["igual", "falta B", "falta A"]
    assert all(not r["decisao_humana"] for r in linhas)
    assert comparar("exemplo/a.csv", "exemplo/b.csv", destino) == (2, 1)
    assert "diverge" in destino.read_text(encoding="utf-8-sig")


def test_contagens_invalidas(tmp_path):
    origem = tmp_path / "estudos.csv"
    origem.write_text("estudo,aros_dobra,aros_plana,alvos_dobra,alvos_plana\nX,-1,5,1,7\n")
    with pytest.raises(ValueError):
        analisar(origem, tmp_path / "resultados.csv")


def test_media_arredonda_para_cima(tmp_path):
    origem, destino = tmp_path / "estudos.csv", tmp_path / "resultados.csv"
    linhas = [f"P{i},{int(i == 0)},0,0,{int(i == 0)}" for i in range(8)]
    origem.write_text("estudo,aros_dobra,aros_plana,alvos_dobra,alvos_plana\n" + "\n".join(linhas))
    analisar(origem, destino)
    assert destino.read_text().splitlines()[2:] == ["aros,0.13", "alvos,-0.13"]


def test_preserva_entrada(tmp_path):
    caminho = tmp_path / "a.csv"
    caminho.write_text("estudo,item,resposta,evidencia\nX,A,sim,ficha\n")
    assert main(["comparar", str(caminho), "exemplo/b.csv", str(caminho)]) == 2
    assert "X,A,sim,ficha" in caminho.read_text()


def test_tempo_esgotado(tmp_path):
    cmd = [sys.executable, "-c", "import time; time.sleep(10)"]
    assert executar(tmp_path, cmd, tentativas=1, prazo=1) == 1
    assert "tempo_esgotado" in (tmp_path / "log.jsonl").read_text()
    assert not (tmp_path / "execucao.lock").exists()


def test_trava_e_pausa(tmp_path):
    trava = tmp_path / "execucao.lock"
    trava.touch()
    comando = [sys.executable, "-c", "pass"]
    with pytest.raises(ValueError, match="Trava ativa"):
        executar(tmp_path, comando)
    assert trava.exists()
    trava.unlink()
    (tmp_path / "PARAR").touch()
    assert executar(tmp_path, comando) == 1
    assert not trava.exists()
    (tmp_path / "PARAR").unlink()
    assert executar(tmp_path, comando, tentativas=1) == 0


def test_reinicio_e_conclusao(tmp_path):
    marcador = tmp_path / "passo"
    cmd = [sys.executable, "-c", "from pathlib import Path\nimport sys\n"
           "p = Path(sys.argv[1])\nfeito = p.exists()\np.touch()\nsys.exit(0 if feito else 1)",
           str(marcador)]
    assert executar(tmp_path, cmd, tentativas=2, espera=0) == 0
    log = tmp_path / "log.jsonl"
    eventos = [json.loads(l)["evento"] for l in log.read_text().splitlines()]
    assert eventos == ["inicio", "falha", "inicio", "concluida"]
    marcador.unlink()
    assert executar(tmp_path, cmd) == 0
    assert not marcador.exists()


def test_teto_persistente(tmp_path):
    cmd = [sys.executable, "-c", "raise SystemExit(1)"]
    for _ in range(2):
        assert executar(tmp_path, cmd, tentativas=2, espera=0) == 1
    log = (tmp_path / "log.jsonl").read_text()
    assert log.count('"inicio"') == 2
    assert "raise" not in log
    assert not (tmp_path / "execucao.lock").exists()
