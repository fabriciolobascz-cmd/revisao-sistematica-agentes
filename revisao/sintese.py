"""Exportação do exercício com braços independentes."""
import csv
from pathlib import Path

from .floresta import floresta
from .metanalise import analisar_meta


def exportar(arquivo, destino, contagens=None):
    destino = Path(destino)
    pasta = destino.parent
    png, svg, rel = (pasta / nome for nome in ("floresta.png", "floresta.svg", "relatorio.txt"))
    saidas = {p.resolve() for p in (png, svg, rel, destino)}
    if len(saidas) != 4 or any(Path(p).resolve() in saidas for p in (arquivo, contagens) if p):
        raise ValueError("Escolha saídas diferentes dos arquivos de entrada.")
    valores, estudos, texto = analisar_meta(arquivo)
    if not estudos and (png.exists() or svg.exists()):
        raise ValueError("Sem dados para a figura. Escolha uma pasta sem figuras antigas.")
    pasta.mkdir(parents=True, exist_ok=True)
    if contagens:
        from .dados import analisar
        analisar(contagens, destino)
    with destino.open("a" if contagens else "w", encoding="utf-8", newline="") as saida:
        gravar = csv.writer(saida)
        if not contagens:
            gravar.writerow(["chave", "valor"])
        else:
            gravar.writerow(["nivel", "95%"])
        for chave, valor in valores.items():
            formato = str(valor) if chave.startswith("k_") else f"{valor:.2f}"
            gravar.writerow([chave, formato + ("%" if chave == "i_quadrado" else "")])
    rel.write_text(texto, encoding="utf-8")
    if estudos:
        desenho, imagem = floresta(estudos, valores)
        imagem.save(png)
        svg.write_text(desenho + "\n", encoding="utf-8")
    return texto
