"""Sínteses de dois braços independentes. Intervalos bilaterais de 95%."""
import math
import re

import numpy as np
from scipy.optimize import brentq
from scipy.stats import norm, t

from .arquivos import ler_dicionarios
from .dados import indexar

CAMPOS = "estudo,media_a,dp_a,n_a,media_b,dp_b,n_b,eventos_a,eventos_b".split(",")
Z = norm.ppf(.975)
MAIOR, MENOR_DP, MAIOR_N = 1e12, 1e-12, 10**9


def ler_numero(valor, local, avisos):
    """Recuse separador de milhar e avise quando o ponto ou a vírgula deixar dúvida."""
    texto = valor.replace("−", "-")
    if not re.fullmatch(r"[+-]?(?:\d+(?:[.,]\d*)?|[.,]\d+)(?:[eE][+-]?\d{1,3})?", texto, re.ASCII):
        raise ValueError(f"{local}: '{valor}' não é um número aceito. Use ponto ou vírgula só para "
                         "os decimais, sem separador de milhar. Se o dado faltar, escreva NR.")
    x = float(texto.replace(",", "."))
    if abs(x) > MAIOR:
        raise ValueError(f"{local}: '{valor}' passa do limite aceito ({MAIOR:.0e}).")
    if re.fullmatch(r"[+-]?[1-9]\d{0,2}[.,]\d{3}", texto, re.ASCII):
        lido = f"{x:g}".replace(".", ",")
        avisos.append(f"{local}: '{valor}' foi lido como {lido}. Se for milhar, retire o separador.")
    return x


def ler_estudos(arquivo):
    leitor = ler_dicionarios(arquivo, CAMPOS)
    linhas, exclusoes, avisos = [], [], []
    for linha in leitor:
        n = leitor.line_num
        if None in linha or None in linha.values():
            raise ValueError(f"Linha {n} com quantidade incorreta de campos.")
        linha = {k: v.strip() for k, v in linha.items()}
        ausentes = [k for k, v in linha.items() if v.upper() in ("", "NR")]
        nome = linha["estudo"]
        if ausentes:
            exclusoes.append(f"Linha {n} ({nome or '?'}), fora de DM e RR. "
                             f"NR ou vazio em {', '.join(ausentes)}.")
            continue
        if not nome.isprintable():
            raise ValueError(f"Linha {n} com nome inválido.")
        for campo in CAMPOS[1:]:
            valor = linha[campo]
            if campo.startswith(("n_", "eventos_")):
                if not re.fullmatch("[0-9]{1,10}", valor) or int(valor) > MAIOR_N:
                    raise ValueError(f"Linha {n}, {campo}: '{valor}' deve ser inteiro não "
                                     "negativo, sem separador de milhar.")
                linha[campo] = int(valor)
            else:
                x = ler_numero(valor, f"Linha {n}, {campo}", avisos)
                if campo.startswith("dp_") and (x < 0 or 0 < x < MENOR_DP):
                    raise ValueError(f"Linha {n}, {campo}: desvio padrão negativo ou "
                                     "pequeno demais.")
                linha[campo] = x
        for grupo in ("a", "b"):
            tamanho = linha["n_" + grupo]
            if tamanho < 2 or linha["eventos_" + grupo] > tamanho:
                raise ValueError(f"Linha {n}, confira n e eventos no braço {grupo}.")
        if not (linha["dp_a"] or linha["dp_b"]):
            raise ValueError(f"Linha {n} sem variância para a diferença.")
        if linha["eventos_a"] == linha["eventos_b"] == 0:
            exclusoes.append(f"Linha {n} ({nome}), fora da RR. Zero duplo.")
        linhas.append(linha)
    indexar(linhas, "estudo")
    return linhas, exclusoes, avisos


def reml(y, v):
    """Compare a fronteira zero e as raízes do escore da log-verossimilhança restrita."""
    def escore(tau):
        w = 1 / (v + tau)
        res = y - np.average(y, weights=w)
        return np.sum((w * res) ** 2) - w.sum() + (w @ w) / w.sum()

    def perda(tau):
        w = 1 / (v + tau)
        res = y - np.average(y, weights=w)
        return np.log(v + tau).sum() + np.log(w.sum()) + w @ (res ** 2)

    amplitude = np.ptp(y)
    if amplitude == 0:
        return 0.
    teto = len(y) * amplitude ** 2
    piso = min(v.min(), teto) * 1e-8
    if piso == 0:  # Diferenças menores que a precisão do cálculo.
        return 0.
    pontos = np.geomspace(piso, teto, 64)
    candidatos = [0.]
    a, sa = 0., escore(0.)
    for b in pontos:
        sb = escore(b)
        if sa > 0 and sb <= 0:
            candidatos.append(brentq(escore, a, b, xtol=1e-15))
        a, sa = b, sb
    return min(candidatos, key=perda)


def diferencas(linhas):
    y = np.array([l["media_a"] - l["media_b"] for l in linhas])
    v = np.array([l["dp_a"]**2 / l["n_a"] + l["dp_b"]**2 / l["n_b"] for l in linhas])
    estudos = [(l["estudo"], m, m - Z*s, m + Z*s)
               for l, m, s in zip(linhas, y, np.sqrt(v))]
    k = len(y)
    if k < 2:
        return {}, estudos
    w = 1 / v
    comum = np.average(y, weights=w)
    margem = Z / np.sqrt(w.sum())
    q = w @ ((y - comum) ** 2)
    i2 = 100 * (1 - (k - 1) / q) if q > k - 1 else 0.
    tau2 = reml(y, v)
    w = 1 / (v + tau2)
    media = np.average(y, weights=w)
    var_hk = np.average((y - media) ** 2, weights=w) / (k - 1)
    critico = t.ppf(.975, k - 1)
    delta = critico * np.sqrt(var_hk)
    resultado = dict(k_dm=k, comum=comum, comum_inf=comum-margem, comum_sup=comum+margem,
                     aleatorio=media, aleatorio_inf=media-delta, aleatorio_sup=media+delta,
                     i_quadrado=i2, tau_quadrado=tau2)
    if k >= 3:
        raio = critico * np.sqrt(tau2 + var_hk)
        resultado.update(pred_inf=media-raio, pred_sup=media+raio)
    return resultado, estudos


def riscos(linhas):
    """RR de Mantel-Haenszel sem correção de continuidade."""
    k = 0
    r = s = soma = 0.
    for linha in linhas:
        a, b = linha["eventos_a"], linha["eventos_b"]
        if a == b == 0:
            continue
        na, nb = linha["n_a"], linha["n_b"]
        total = na + nb
        k += 1
        r += a * nb / total
        s += b * na / total
        soma += ((a + b) * na * nb - a * b * total) / total**2
    if k < 2 or not r or not s:
        return {}
    rr = r / s
    fator = math.exp(Z * math.sqrt(soma / (r * s)))
    return dict(k_rr=k, rr=rr, rr_inf=rr/fator, rr_sup=rr*fator)


def sintetizar(linhas):
    dm, estudos = diferencas(linhas)
    rr = riscos(linhas)
    avisos = []
    if not dm:
        avisos.append("DM sem síntese (menos de dois estudos).")
    if not rr:
        k = sum(bool(l["eventos_a"] or l["eventos_b"]) for l in linhas)
        motivo = "menos de dois estudos" if k < 2 else "um braço sem eventos no conjunto"
        avisos.append(f"RR sem síntese ({motivo}).")
    return dm | rr, estudos, avisos


def analisar_meta(arquivo):
    linhas, exclusoes, ambiguos = ler_estudos(arquivo)
    valores, estudos, avisos = sintetizar(linhas)
    relatorio = ["DM = diferença de médias (A menos B). RR = razão de riscos (A sobre B).",
                 "Os limites inf e sup indicam intervalos de 95%. I² em porcentagem.",
                 "O intervalo de predição (pred) exige pelo menos três estudos.",
                 "", "Exclusões", *(exclusoes or ["Nenhuma."]), ""]
    if ambiguos:
        relatorio.extend(["Avisos de leitura", *ambiguos, ""])
    relatorio.append("Síntese")
    for i in range(-1, len(linhas)):
        if i >= 0:
            relatorio.extend(["", "Sem " + linhas[i]["estudo"]])
            parcial, _, avisos = sintetizar(linhas[:i] + linhas[i+1:])
        else:
            parcial = valores
        relatorio.extend(avisos)
        relatorio.extend(f"{k} = {v:.10g}" for k, v in parcial.items())
    return valores, estudos, "\n".join(relatorio) + "\n"
