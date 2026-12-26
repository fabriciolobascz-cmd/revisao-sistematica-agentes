"""Leitura estrita dos CSVs e comparação sem decisão automática."""
import csv
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

from .arquivos import ler_dicionarios


def ler(arquivo, campos):
    leitor = ler_dicionarios(arquivo, campos.split(","))
    linhas = []
    for linha in leitor:
        if None not in linha and not any((v or "").strip() for v in linha.values()):
            continue  # O Excel costuma deixar linhas vazias no fim.
        if None in linha or not all((v or "").strip() for v in linha.values()):
            raise ValueError(f"Campos ausentes ou extras na linha {leitor.line_num} "
                             f"de {Path(arquivo).name}.")
        linhas.append({k: v.strip() for k, v in linha.items()})
    if not linhas:
        raise ValueError(f"{Path(arquivo).name} sem dados.")
    return linhas


def gravar_csv(destino, linhas, codificacao="utf-8"):
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", encoding=codificacao, newline="") as saida:
        csv.writer(saida).writerows(linhas)


def normalizar(texto):
    return " ".join(texto.casefold().split())


def indexar(linhas, *campos):
    indice = {}
    for linha in linhas:
        chave = tuple(normalizar(linha[c]) for c in campos)
        if chave in indice:
            raise ValueError(f"Chave repetida em {', '.join(campos)}: {' | '.join(linha[c] for c in campos)}.")
        indice[chave] = linha
    return indice


def contagens(origem):
    """Exercício fictício. Média das diferenças pareadas de contagens."""
    linhas = ler(origem, "estudo,aros_dobra,aros_plana,alvos_dobra,alvos_plana")
    indexar(linhas, "estudo")
    totais = {"aros": 0, "alvos": 0}
    for linha in linhas:
        for item in totais:
            a, b = (linha[item + sufixo] for sufixo in ("_dobra", "_plana"))
            if not all(re.fullmatch("[0-9]{1,9}", v) for v in (a, b)):
                raise ValueError("Use contagens inteiras não negativas, com até nove algarismos.")
            totais[item] += int(a) - int(b)
    resultado = [["chave", "valor"], ["estudos", len(linhas)]]
    for item, soma in totais.items():
        media = Decimal(soma) / len(linhas)
        resultado.append([item, media.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)])
    return resultado


def analisar(origem, destino):
    gravar_csv(destino, contagens(origem))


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


def sem_formula(texto):
    """O Excel executa células que começam com = ou @. O apóstrofo mantém o texto."""
    formula = texto[:1] in ("=", "@", "\t", "\r") or (
        texto[:1] in ("+", "-") and not re.fullmatch(r"[+-]\s?[\d.,]+\s*%?(?:\s*(?:a|to|;|,)\s*[+-]?[\d.,]+)?", texto))
    return "'" + texto if formula else texto


def comparar(a, b, destino):
    def respostas(arquivo):
        return indexar(ler(arquivo, "estudo,item,resposta,evidencia"), "estudo", "item")

    esquerda, direita = respostas(a), respostas(b)
    pendentes = 0
    chaves = sorted(esquerda.keys() | direita.keys())
    linhas = [["estudo", "item", "A", "B", "evidencia_A", "evidencia_B",
               "situacao", "decisao_humana", "motivo"]]
    for chave in chaves:
        x, y = esquerda.get(chave, {}), direita.get(chave, {})
        ra, rb = x.get("resposta", ""), y.get("resposta", "")
        if not x or not y:
            situacao = "falta A" if not x else "falta B"
        else:
            situacao = "igual" if normalizar(ra) == normalizar(rb) else "diverge"
        pendentes += situacao != "igual"
        origem = x or y
        linhas.append([*map(sem_formula, (origem["estudo"], origem["item"], ra, rb, x.get("evidencia", ""),
                                          y.get("evidencia", ""))), situacao, "", ""])
    gravar_csv(destino, linhas, "utf-8-sig")
    return len(chaves), pendentes
