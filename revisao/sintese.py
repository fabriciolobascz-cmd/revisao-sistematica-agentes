"""Exportação do exercício com braços independentes."""
from pathlib import Path

from .dados import contagens as ler_contagens, gravar_csv
from .floresta import duas_casas, floresta
from .metanalise import analisar_meta


def nomes(destino):
    """O comando grava três arquivos ao lado do CSV escolhido."""
    destino = Path(destino)
    return [destino, *(destino.with_name(n) for n in ("floresta.png", "floresta.svg", "relatorio.txt"))]


def exportar(arquivo, destino, contagens=None):
    destino, png, svg, rel = nomes(destino)
    saidas = {p.resolve() for p in (png, svg, rel, destino)}
    if len(saidas) != 4 or any(Path(p).resolve() in saidas for p in (arquivo, contagens) if p):
        raise ValueError("Escolha saídas diferentes dos arquivos de entrada.")
    valores, estudos, texto = analisar_meta(arquivo)
    if not estudos and (png.exists() or svg.exists()):
        raise ValueError("Sem dados para a figura. Escolha uma pasta sem figuras antigas.")
    linhas = [*ler_contagens(contagens), ["nivel", "95%"]] if contagens else [["chave", "valor"]]
    for chave, valor in valores.items():
        formato = str(valor) if chave.startswith("k_") else duas_casas(valor)
        linhas.append([chave, formato + ("%" if chave == "i_quadrado" else "")])
    # Faça todos os cálculos antes de gravar o primeiro arquivo.
    desenho, imagem = floresta(estudos, valores) if estudos else ("", None)
    gravar_csv(destino, linhas)
    rel.write_text(texto, encoding="utf-8")
    if estudos:
        imagem.save(png)
        svg.write_text(desenho + "\n", encoding="utf-8", newline="\n")
    return texto
