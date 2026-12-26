from pathlib import Path
from xml.etree import ElementTree

import pytest
from PIL import Image

from revisao.cli import main
from revisao.dados import numeros
from revisao.floresta import floresta, fonte_png, rotulos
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


def test_falha_no_calculo_nao_grava(tmp_path, monkeypatch):
    def falhar(*args):
        raise ValueError("Figura indisponível")

    monkeypatch.setattr("revisao.sintese.floresta", falhar)
    with pytest.raises(ValueError, match="indisponível"):
        exportar("exemplo/voos.csv", tmp_path / "resumo.csv")
    assert not list(tmp_path.iterdir())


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


def test_rotulos_preservam_o_ano():
    nomes = [f"Silva et al. {ano}" for ano in (2019, 2021, 2023)]
    svg, _ = floresta([(n, 1, 0, 2) for n in nomes], {})
    assert all(f">{n}<" in svg for n in nomes)
    longos = [f"Grupo colaborativo das pistas de neblina do vale {ano}" for ano in (2019, 2021)]
    curtos = rotulos(longos)
    assert len(set(curtos)) == 2 and all(c.endswith(n[-4:]) and len(c) <= 36 for c, n in zip(curtos, longos))
    iguais = rotulos(["Pista do vale " + m + " em noite de neblina densa 2020" for m in ("norte", "outro")])
    assert len(set(iguais)) == 2


def test_figura_alarga_para_medidas_grandes():
    svg, imagem = floresta([("X", 1e9, -1e9, 3e9)], {})
    largura = int(ElementTree.fromstring(svg).get("width"))
    assert largura > 920 and imagem.width == 2 * largura


def test_png_tem_losangos_e_textos():
    estudos = [("Lumavo", 1, 0, 2), ("Zunira", 2, 1, 3)]
    resumo = {"comum": 1.5, "comum_inf": .5, "comum_sup": 2.5}
    svg, imagem = floresta(estudos, resumo)
    raiz = ElementTree.fromstring(svg)
    pontos = [tuple(map(int, p.split(","))) for p in raiz.find("{*}polygon").get("points").split()]
    centro = (pontos[1][0], pontos[0][1])
    assert imagem.getpixel((2 * centro[0], 2 * centro[1])) == (0, 112, 103)
    assert imagem.getpixel((2 * centro[0], 2 * centro[1] - 14)) == (0, 112, 103)
    for texto in raiz.findall("{*}text"):
        x, y = 2 * int(texto.get("x")), 2 * (int(texto.get("y")) - 6)
        x0, x1 = (x - 60, x) if texto.get("text-anchor") == "end" else (x, x + 60)
        if texto.text != "0":
            cores = imagem.crop((x0, y - 16, x1, y + 16)).getcolors(10_000)
            assert sum(n for n, cor in cores if cor != (255, 255, 255)) > 20, texto.text
