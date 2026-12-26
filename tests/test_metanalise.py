import csv
from pathlib import Path

import pytest

from revisao.cli import main
from revisao.metanalise import CAMPOS, analisar_meta, ler_estudos, sintetizar


def ler(nome):
    with Path("tests", nome).open(encoding="utf-8") as arquivo:
        return list(csv.DictReader(arquivo))


@pytest.mark.parametrize("ref", ler("referencia.csv"), ids=lambda ref: ref["caso"])
def test_referencia_r(tmp_path, ref):
    caso = ref["caso"]
    caminho = Path("exemplo/voos.csv")
    if caso != "exemplo":
        caminho = tmp_path / "dados.csv"
        with caminho.open("w", newline="", encoding="utf-8") as arquivo:
            gravar = csv.DictWriter(arquivo, CAMPOS, extrasaction="ignore")
            gravar.writeheader()
            gravar.writerows(l for l in ler("casos.csv") if l["caso"] == caso)
    obtido, _, _ = analisar_meta(caminho)
    esperado = {k: float(v) for k, v in ref.items() if k != "caso" and v}
    assert set(obtido) == set(esperado)
    for k, v in esperado.items():
        assert obtido[k] == pytest.approx(v, abs=1e-8, rel=0)


def test_exclusoes_e_retiradas():
    valores, estudos, texto = analisar_meta("exemplo/voos.csv")
    assert valores["k_dm"] == 5 and valores["k_rr"] == 4
    assert "Pluvia" in texto and "NR ou vazio em media_a" in texto
    assert "Alvori" in texto and "NR ou vazio em eventos_a" in texto
    assert "Brumel" in texto and "Zero duplo" in texto
    assert texto.count("Sem ") == 5
    assert "Sem Brumel\nk_dm = 4" in texto
    assert "comum = 0.9891471524" in texto.split("Sem Brumel")[1]
    assert "k_rr = 3" in texto.split("Sem Lumavo")[1].split("Sem Trivelo")[0]
    assert estudos[0][1] == pytest.approx(1.6)
    linhas, _, _ = ler_estudos("exemplo/voos.csv")
    refs = ler("retiradas.csv")
    assert len(refs) == len(linhas)
    for ref in refs:
        sem = ref.pop("caso")
        parcial, _, _ = sintetizar([l for l in linhas if l["estudo"] != sem])
        assert parcial == pytest.approx({k: float(v) for k, v in ref.items()}, abs=1e-8, rel=0)
        bloco = texto.split("Sem " + sem + "\n")[1].split("\n\n")[0]
        assert bloco.strip().splitlines() == [f"{k} = {v:.10g}" for k, v in parcial.items()]


def test_poucos_estudos_e_braco_sem_eventos():
    linhas, _, _ = ler_estudos("exemplo/voos.csv")
    for n in (0, 1):
        valores, estudos, avisos = sintetizar(linhas[:n])
        assert not valores and len(estudos) == n and len(avisos) == 2
    valores, _, avisos = sintetizar([linhas[0], linhas[-1]])
    assert "rr" not in valores and "pred_inf" not in valores
    assert "menos de dois" in avisos[0]
    for lado in ("eventos_a", "eventos_b"):
        valores, _, avisos = sintetizar([dict(l, **{lado: 0}) for l in linhas])
        assert "rr" not in valores and "sem eventos" in avisos[0]


@pytest.mark.parametrize("linha", [
    "X,1,2", "X,1,2,3,4,5,6,1,2,3", "X,inf,2,3,4,5,6,1,2",
    "X,1,-2,3,4,5,6,1,2", "X,1,0,3,4,0,6,1,2", "X,1,2,1,4,5,6,1,2",
    "X,1,2,3,4,5,6,4,2", "X,1,2,3,4,5,6,-1,2", "X,1,2,3,4,5,6,1,0.5",
    "X,1,2,3,4,5,6,1,2\nx,1,2,3,4,5,6,1,2",
])
def test_dado_invalido(tmp_path, linha):
    caminho = tmp_path / "x.csv"
    caminho.write_text(",".join(CAMPOS) + "\n" + linha, encoding="utf-8")
    with pytest.raises(ValueError):
        ler_estudos(caminho)
    with pytest.raises(ValueError, match="Cabeçalho"):
        ler_estudos("exemplo/a.csv")


def gravar(tmp_path, *linhas, separador=","):
    caminho = tmp_path / "estudos.csv"
    texto = "\n".join([",".join(CAMPOS), *linhas])
    caminho.write_text(texto.replace(",", separador), encoding="utf-8")
    return caminho


@pytest.mark.parametrize("ausente", ["nr", " Nr ", "NR", ""])
def test_ausente_nunca_vira_zero(tmp_path, ausente):
    linhas, exclusoes, _ = ler_estudos(gravar(tmp_path, f"X,{ausente},2,20,4,2,20,3,5"))
    assert not linhas and "NR ou vazio em media_a" in exclusoes[0]


def test_virgula_decimal_e_menos_tipografico(tmp_path):
    caminho = tmp_path / "estudos.csv"
    caminho.write_text(";".join(CAMPOS) + "\nX;−1,5;2,5;20;4;2;20;3;5\n", encoding="utf-8")
    (linha,), _, avisos = ler_estudos(caminho)
    assert linha["media_a"] == -1.5 and linha["dp_a"] == 2.5 and not avisos


def test_reml_compara_os_maximos(tmp_path):
    """Neste conjunto há um máximo local acima de zero, e o maior está em zero."""
    valores, _, _ = analisar_meta(gravar(
        tmp_path, "A,-2.7,4,20,0,4,20,3,4", "B,0.5,0.1,20,0,0.1,20,3,4", "C,0.5,0.5,20,0,0.5,20,3,4"))
    assert valores["tau_quadrado"] == 0


@pytest.mark.parametrize("valor", ["1.200", "1,200", "-12.345"])
def test_milhar_ambiguo_gera_aviso(tmp_path, valor):
    caminho = tmp_path / "estudos.csv"
    caminho.write_text(";".join(CAMPOS) + f"\nX;{valor};2;20;4;2;20;3;5\n", encoding="utf-8")
    assert "Linha 2, media_a" in ler_estudos(caminho)[2][0]
    assert "Avisos de leitura" in analisar_meta(caminho)[2]


@pytest.mark.parametrize("valor", ["0.200", "1.25", "1200", "12.3456"])
def test_decimal_comum_sem_aviso(tmp_path, valor):
    assert not ler_estudos(gravar(tmp_path, f"X,{valor},2,20,4,2,20,3,5"))[2]


@pytest.mark.parametrize("valor", ["NA", "1_000", "1.234.567", "nan", "inf", "1e13", "dez"])
def test_mensagem_indica_linha_e_campo(tmp_path, capsys, valor):
    caminho = gravar(tmp_path, f"X,{valor},2,20,4,2,20,3,5")
    assert main(["metanalise", str(caminho), str(tmp_path / "s" / "r.csv")]) == 2
    erro = capsys.readouterr().err
    assert "Linha 2, media_a" in erro and valor in erro and "float" not in erro
    assert not (tmp_path / "s").exists()


@pytest.mark.parametrize("linhas", [
    ("A,1e308,1,20,-1e308,1,20,3,4", "B,1,1,20,1,1,20,3,4"),
    ("A,1,1e-200,20,2,1e-200,20,3,4", "B,1,1,20,1,1,20,3,4"),
    ("A,1e12,1e-12,20,-1e12,1e-12,20,3,4", "B,1,1,20,1,1,20,3,4"),
    ("A,1e-200,1,20,0,1,20,3,4", "B,0,1,20,0,1,20,3,4"),
    ("A,1e12,1,20,0,1e12,1000000000,3,4", "B,-1e12,1e12,2,0,1,20,1,1000000000"),
])
def test_valores_extremos(tmp_path, capsys, linhas):
    codigo = main(["metanalise", str(gravar(tmp_path, *linhas)), str(tmp_path / "r.csv")])
    saida = capsys.readouterr()
    assert codigo in (0, 2) and "Traceback" not in saida.err
    if codigo == 0:
        assert "nan" not in saida.out and "inf\n" not in saida.out
