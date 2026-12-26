"""Leitura estrita dos CSVs e comparação sem decisão automática."""
import csv
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


def ler(arquivo, campos):
    with Path(arquivo).open(encoding="utf-8-sig", newline="") as entrada:
        leitor = csv.DictReader(entrada, strict=True)
        if leitor.fieldnames != campos.split(","):
            raise ValueError(f"Cabeçalho esperado em {Path(arquivo).name}: {campos}")
        linhas = []
        for linha in leitor:
            if None in linha or not all((v or "").strip() for v in linha.values()):
                raise ValueError(f"Campos ausentes ou extras na linha {leitor.line_num}.")
            linhas.append({k: v.strip() for k, v in linha.items()})
        if not linhas:
            raise ValueError("CSV sem dados.")
        return linhas


def normalizar(texto):
    return " ".join(texto.casefold().split())


def indexar(linhas, *campos):
    indice = {}
    for linha in linhas:
        chave = tuple(normalizar(linha[c]) for c in campos)
        if chave in indice:
            raise ValueError(f"Chave repetida em {', '.join(campos)}.")
        indice[chave] = linha
    return indice


def analisar(origem, destino):
    """Exercício fictício. Média das diferenças pareadas de contagens."""
    linhas = ler(origem, "estudo,aros_dobra,aros_plana,alvos_dobra,alvos_plana")
    indexar(linhas, "estudo")
    totais = {"aros": 0, "alvos": 0}
    for linha in linhas:
        for item in totais:
            a, b = (linha[item + sufixo] for sufixo in ("_dobra", "_plana"))
            if not (a.isdecimal() and b.isdecimal()):
                raise ValueError("Use contagens inteiras não negativas.")
            totais[item] += int(a) - int(b)
    with Path(destino).open("w", encoding="utf-8", newline="") as saida:
        gravar = csv.writer(saida)
        gravar.writerow(["chave", "valor"])
        gravar.writerow(["estudos", len(linhas)])
        for item, soma in totais.items():
            media = Decimal(soma) / len(linhas)
            gravar.writerow([item, media.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)])


def numeros(arquivo):
    linhas = ler(arquivo, "chave,valor")
    indexar(linhas, "chave")
    valores = {}
    for linha in linhas:
        chave, valor = linha["chave"], linha["valor"]
        if not re.fullmatch("[a-z_]+", chave) or not re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?%?", valor):
            raise ValueError("Use chave em letras minúsculas ou _ e valor numérico com ponto decimal.")
        valores[chave] = valor.replace(".", ",")
    return valores


def comparar(a, b, destino):
    def respostas(arquivo):
        return indexar(ler(arquivo, "estudo,item,resposta,evidencia"), "estudo", "item")

    esquerda, direita = respostas(a), respostas(b)
    pendentes = 0
    chaves = sorted(esquerda.keys() | direita.keys())
    with Path(destino).open("w", encoding="utf-8-sig", newline="") as saida:
        gravar = csv.writer(saida)
        gravar.writerow(["estudo", "item", "A", "B", "evidencia_A", "evidencia_B",
                         "situacao", "decisao_humana", "motivo"])
        for chave in chaves:
            x, y = esquerda.get(chave, {}), direita.get(chave, {})
            ra, rb = x.get("resposta", ""), y.get("resposta", "")
            if not x or not y:
                situacao = "falta A" if not x else "falta B"
            else:
                situacao = "igual" if normalizar(ra) == normalizar(rb) else "diverge"
            pendentes += situacao != "igual"
            origem = x or y
            gravar.writerow([origem["estudo"], origem["item"], ra, rb, x.get("evidencia", ""),
                             y.get("evidencia", ""), situacao, "", ""])
    return len(chaves), pendentes
