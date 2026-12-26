import csv
from pathlib import Path

import pytest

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
    linhas, _ = ler_estudos("exemplo/voos.csv")
    refs = ler("retiradas.csv")
    assert len(refs) == len(linhas)
    for ref in refs:
        sem = ref.pop("caso")
        parcial, _, _ = sintetizar([l for l in linhas if l["estudo"] != sem])
        assert parcial == pytest.approx({k: float(v) for k, v in ref.items()}, abs=1e-8, rel=0)
        bloco = texto.split("Sem " + sem + "\n")[1].split("\n\n")[0]
        assert bloco.strip().splitlines() == [f"{k} = {v:.10g}" for k, v in parcial.items()]


def test_poucos_estudos_e_braco_sem_eventos():
    linhas, _ = ler_estudos("exemplo/voos.csv")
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
