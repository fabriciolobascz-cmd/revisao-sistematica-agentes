from pathlib import Path
from xml.etree import ElementTree

import pytest
from PIL import Image

from revisao.cli import main
from revisao.dados import numeros
from revisao.floresta import floresta, fonte_png
from revisao.metanalise import CAMPOS
from revisao.sintese import exportar


def test_exportar(tmp_path, capsys):
    pasta = tmp_path / "resultado"
    csv = pasta / "resumo.csv"
    assert main(["metanalise", "exemplo/voos.csv", str(csv)]) == 0
    assert numeros(csv)["i_quadrado"] == "76,97%"
    assert (pasta / "relatorio.txt").read_text(encoding="utf-8") == capsys.readouterr().out
    with Image.open(pasta / "floresta.png") as img:
        assert img.width == 1840 and img.format == "PNG"
        img.verify()
    svg = (pasta / "floresta.svg").read_text(encoding="utf-8")
    assert len(ElementTree.fromstring(svg).findall("{*}polygon")) == 2
    assert svg == Path("exemplo/floresta.svg").read_text(encoding="utf-8")


def test_figura_individual():
    svg, _ = floresta([("A & B", -1, -2, 0)], {})
    assert "A &amp; B" in svg and "polygon" not in svg
    with pytest.raises(ValueError):
        floresta([], {})


def test_fonte_alternativa(monkeypatch):
    from PIL import ImageFont
    original = ImageFont.truetype

    def sem_arquivo(fonte, *args, **kwargs):
        if isinstance(fonte, str):
            raise OSError("Fonte ausente")
        return original(fonte, *args, **kwargs)

    monkeypatch.setattr(ImageFont, "truetype", sem_arquivo)
    assert not fonte_png()[1]
    assert "Véu" in floresta([("Véu", 1, 0, 2)], {})[0]


def test_sem_estimativas(tmp_path):
    arq = tmp_path / "entrada.csv"
    csv = tmp_path / "saida.csv"
    arq.write_text(",".join(CAMPOS) + "\nA,NR,2,4,4,1,5,1,2\n")
    assert "menos de dois" in exportar(arq, csv)
    assert csv.read_text().strip() == "chave,valor"
    assert not (tmp_path / "floresta.png").exists()
    (tmp_path / "floresta.svg").touch()
    with pytest.raises(ValueError, match="antigas"):
        exportar(arq, csv)


def test_colisoes(tmp_path):
    for destino in ("floresta.png", "floresta.svg", "relatorio.txt"):
        with pytest.raises(ValueError, match="saídas"):
            exportar("exemplo/voos.csv", tmp_path / destino)
    assert main(["metanalise", "exemplo/voos.csv", "exemplo/voos.csv"]) == 2
