"""Contas simples que o próprio trecho permite refazer."""
import math
import re
from collections import defaultdict

from .numeros import (DIG, FAIXA, FIM_N, INTEIRO, NOMES_EFEITO, PESSOAS, SIGLAS_EFEITO, SINAL,
                      UNIDADE, comparar_fracao, leituras, normalizar)

VALOR_P = re.compile(
    rf"(?<![\w.])(?P<nome>(?i:valor(?:es)? de p|p[\s-]*(?:valor|value))|[pP])\s*"
    rf"(?P<op>[=<>≤≥]|(?i:foi|was|de|of)(?: (?i:de|of))?(?!\w))\s*(?P<v>{SINAL}{DIG}){FIM_N}(?!\s*{UNIDADE})")
ZERADO = re.compile(r"0?[.,]0+")
MAIS_QUE_TODOS = re.compile(
    rf"(?<![\w/^+\-–.,])(?P<n>{INTEIRO})\s*(?:/|(?i:de|of|out of)\s)\s*(?P<total>{INTEIRO})(?![\w/^]|[.,]\d)"
    rf"{PESSOAS.removesuffix('?')}(?!\s*[(,;]?\s*[\d.,]+\s*%)")
TOTAL_ANTES = re.compile(
    rf"\b(?i:dos|das|dentre os|dentre as|of|of the)\s+(?P<total>{INTEIRO})\s+(?:[^\W\d]|[ -]){{3,60}},\s*"
    rf"(?P<n>{INTEIRO})\s*\(\s*(?P<p>\d{{1,3}}(?:[.,]\d{{1,3}})?)\s*%\s*[;)]")

RAZAO = r"(?:a?RR|RRa|a?OR|ORa|a?HR|HRa|RC|RP|IRR|(?i:ratio|raz[ãa]o|risco relativo|relative risk))"
NIVEL_95 = r"(?:(?:ICs?|CIs?)\s*,?\s*\(?(?:de\s*)?95(?:[.,]0)?\s*%\)?|95(?:[.,]0)?\s*%\s*(?:de\s*)?(?:ICs?|CIs?))"
COM_P = re.compile(
    rf"(?<!\w){NIVEL_95}\s*[:=,;]?\s*(?:de |from )?[\[(]?\s*{FAIXA}\s*(?:{UNIDADE})?\s*[\])]?\s*[;,]?\s*"
    rf"(?i:(?:com |with )?(?:valor de )?p(?:[\s-]*(?:valor|value))?)\s*(?P<op>[=<>≤≥])\s*(?P<p>{DIG}){FIM_N}"
    rf"(?!\s*(?i:para|for|de|da|do|of))")
MEDIDA = re.compile(rf"(?<!\w)(?:{SIGLAS_EFEITO}(?!\w)|{NOMES_EFEITO}(?!\w))")
DIFERENCA = re.compile(r"(?i)^(?:DM|MD|DMP|DMS|SMD|WMD|RD|.*diferen|.*differ)")
UNILATERAL = re.compile(r"(?i)unilateral|unicaudal|one[- ](?:sided|tailed)|n[ãa]o[- ]inferior|non-?inferior|"
                        r"intera[çc]|interaction|heterogene|tend[êe]ncia|trend|bonferroni|corrigid|corrected")

TOTAL = re.compile(r"(?i)\b(?:total|totais|todos|todas|geral|all|overall)\b")
COM_UNIDADE = re.compile(rf"[,(]\s*(?!%|n\b){UNIDADE}")
TITULO_N = re.compile(rf"\b[nN]\s*=\s*(?P<n>{INTEIRO})(?!\d)")
CELULA_N = re.compile(r"(?P<n>\d{1,9})\s*\(\s*(?P<p>\d{1,3}(?:[.,]\d{1,3})?)\s*(?P<s>%?)\s*\)")


def valores_impossiveis(texto):
    """p fora de 0 a 1, contagem maior que o total e porcentagem do total dito antes."""
    for m in VALOR_P.finditer(texto):
        antes, depois = texto[max(0, m.start() - 12):m.start()], texto[m.end():]
        if re.match(r"\s*(?:[×x*·]\s*10|[eE]\s*[+\-–]?\s*\d|\^)", depois) or re.search(r"(?i)\b(?:log|ln)", antes):
            continue  # Potência de dez ou escala logarítmica.
        if m["op"].isalpha() and (len(m["nome"]) == 1 or m["v"].isdecimal() and re.match(r"\s+[^\W\d]", depois)):
            continue  # "p de 3" e "valores de p de 12 comparações" são outra coisa.
        valor = leituras(m["v"])[0]
        if ZERADO.fullmatch(m["v"]) and m["op"] in "=":
            yield False, f"p = {m['v']}. O valor nunca é zero. Escreva, por exemplo, p < 0,001"
        elif valor < 0 or valor > 1:
            # Sem a palavra "valor", p pode ser o expoente de um modelo.
            if len(m["nome"]) == 1 and re.match(r"\s+[^\W\d]", texto[m.end():]):
                continue  # "p = 3 variáveis" não é probabilidade.
            yield len(m["nome"]) > 1, f"valor de p {m['v']} fora de 0 a 1"
    for m in MAIS_QUE_TODOS.finditer(texto):
        if re.fullmatch(r"(?:19|20)\d\d", m["n"]):
            continue  # "Cohort from 2015 of 340 patients".
        if all(n > t for n in leituras(m["n"], "milhar", "antes") for t in leituras(m["total"], "milhar")):
            yield False, f"{m['n']} de {m['total']} passa do total"
    for m in TOTAL_ANTES.finditer(texto):
        if comparar_fracao(m["n"], m["total"], m["p"]) == "diferente":
            yield False, f"porcentagem {m['p']}% incompatível com {m['n']} de {m['total']}"


MEDIA = re.compile(r"(?i)m[ée]di[ao]|mean|median|\bdp\b|\bsd\b|desvio|idade|\bage\b|escore|score|iiq|iqr")
CENTRO = re.compile(
    rf"(?<!\w)(?P<nome>{SIGLAS_EFEITO}(?!\w)|{NOMES_EFEITO}(?!\w))[\s,:=(]*(?:(?i:foi|de|was|of|is|é)\s+){{0,2}}"
    rf"(?P<est>{SINAL}{DIG}){FIM_N}\s*(?:{UNIDADE})?\s*[,;(\[]*\s*{NIVEL_95}\s*[:=,;]?\s*(?:de |from )?[\[(]?\s*{FAIXA}")


def centro_do_intervalo(texto):
    """O IC usual tem a estimativa no meio. Em razões, no meio da escala logarítmica."""
    for m in CENTRO.finditer(texto):
        razao = bool(re.fullmatch(rf".*{RAZAO}.*", m["nome"]))
        if not razao and not DIFERENCA.search(m["nome"]) or m["sep"] in ("e", "and"):
            continue
        est, inf, sup = (float(leituras(m[g])[0]) for g in ("est", "inf", "sup"))
        margens = [folga(m[g]) for g in ("est", "inf", "sup")]
        if not inf < est < sup:
            continue  # Já é tratado como estimativa fora do intervalo.
        if razao:
            if inf - margens[1] <= 0:
                continue
            baixo, alto = (math.sqrt((inf + s * margens[1]) * (sup + s * margens[2])) for s in (-1, 1))
            distancia = max(math.log(baixo / (est + margens[0])), math.log((est - margens[0]) / alto), 0)
            largura, centro = math.log(sup / inf), math.sqrt(inf * sup)
        else:
            centro, largura = (inf + sup) / 2, sup - inf
            distancia = max(0, abs(est - centro) - margens[0] - (margens[1] + margens[2]) / 2)
        if distancia > 0.15 * largura:
            casas = len(m["est"].replace(".", ",").partition(",")[2])
            esperado = f"{centro:.{casas}f}".replace(".", "," if "," in m["est"] else ".")
            yield False, (f"estimativa {m['est']} longe do centro do IC ({m['inf']} a {m['sup']}). "
                          f"O esperado seria perto de {esperado}. Confira os três números")


def folga(texto):
    """Meia unidade da última casa escrita."""
    casas = re.search(r"[.,](\d+)$", texto.strip())
    return 0.5 * 10.0 ** -(len(casas[1]) if casas else 0)


def p_contra_intervalo(texto):
    """Compare p com o IC 95%, só quando a medida foi nomeada pouco antes."""
    for m in COM_P.finditer(texto):
        antes = texto[max(0, m.start() - 90):m.start()]
        medidas = list(MEDIDA.finditer(antes))
        if not medidas or m["sep"] in ("e", "and") or UNILATERAL.search(
                texto[max(0, m.start() - 160):m.end() + 60]):
            continue
        nome = medidas[-1][0]
        razao = bool(re.fullmatch(rf".*{RAZAO}.*", nome))
        if not razao and not DIFERENCA.search(nome):
            continue  # Média ou prevalência não tem valor nulo.
        nulo = 1 if razao else 0
        inf, sup, p = (float(leituras(m[g])[0]) for g in ("inf", "sup", "p"))
        if inf > sup or (razao and inf <= 0) or not 0 <= p <= 1:
            continue
        exclui = nulo < inf - folga(m["inf"]) or nulo > sup + folga(m["sup"])
        contem = inf + folga(m["inf"]) < nulo < sup - folga(m["sup"])
        abaixo = p + folga(m["p"]) < 0.05 if m["op"] == "=" else m["op"] in "<≤" and p <= 0.05
        acima = p - folga(m["p"]) > 0.05 if m["op"] == "=" else m["op"] in ">≥" and p >= 0.05
        if exclui and acima or contem and abaixo:
            diz = f"exclui o {nulo}" if exclui else f"inclui o {nulo}"
            yield False, (f"o IC 95% {m['inf']} a {m['sup']} {diz}, mas p {m['op']} {m['p']} indica o contrário. "
                          "Confira os números ou se os testes são diferentes")


def colunas_com_total(tabela):
    """Em colunas "n = 200", refaça células como 110 (55%)."""
    totais, campos = {}, defaultdict(list)
    for j, linha in enumerate(tabela.linhas, 1):
        if linha and (MEDIA.search(linha[0][2]) or COM_UNIDADE.search(normalizar(linha[0][2]))) and j > 1:
            continue
        for coluna, largura, texto in linha:
            texto = normalizar(texto)
            titulos = TITULO_N.findall(texto)
            if titulos:
                if len(titulos) == 1 and largura == 1 and j <= 3:
                    totais[coluna] = (titulos[0], "%" in texto)
                else:
                    totais.pop(coluna, None)
                continue
            m = CELULA_N.fullmatch(texto)
            if m and largura == 1 and coluna in totais and (m["s"] or totais[coluna][1]):
                campos[coluna].append((j, m, comparar_fracao(m["n"], totais[coluna][0], m["p"])))
    for coluna, celulas in campos.items():
        total = totais.get(coluna, ("",))[0]
        ruins = [(j, m) for j, m, resultado in celulas if resultado in ("diferente", "maior")]
        if not total:
            continue
        if len(ruins) > 2 and 2 * len(ruins) > len(celulas):
            yield False, (f"{tabela.local}, coluna {coluna}, {len(ruins)} de {len(celulas)} porcentagens não usam "
                          f"n = {total} como total. Confira o denominador.")
            continue
        for j, m in ruins:
            yield False, (f"{tabela.local}, linha {j}, coluna {coluna}, porcentagem {m['p']}% incompatível com "
                          f"{m['n']} de {total}. Pode haver dados ausentes.")


def soma_dos_grupos(tabela):
    """Se os n do cabeçalho somam o total, as contagens de cada linha também devem somar."""
    for topo, linha in enumerate(tabela.linhas[:3]):
        ns, finais = {}, []
        for coluna, largura, texto in linha:
            titulos = TITULO_N.findall(normalizar(texto))
            if len(titulos) == 1 and largura == 1:
                ns[coluna] = int(leituras(titulos[0], "milhar")[0])
                finais += [coluna] if TOTAL.search(texto) else []
        if len(ns) >= 3:
            break
    else:
        return
    if len(finais) != 1:
        return  # Sem uma coluna de total, o maior grupo pode ser só um grupo.
    total = finais[0]
    if sum(ns.values()) != 2 * ns[total]:
        return
    for j, linha in enumerate(tabela.linhas[topo + 1:], topo + 2):
        campos = {c: CELULA_N.fullmatch(normalizar(t)) for c, largura, t in linha if largura == 1}
        rotulo = normalizar(linha[0][2]) if linha else ""
        if MEDIA.search(rotulo) or COM_UNIDADE.search(rotulo) or not all(campos.get(c) for c in ns):
            continue
        partes = [int(campos[c]["n"]) for c in ns if c != total]
        if sum(partes) != int(campos[total]["n"]):
            certo = all(campos[c]["s"] for c in ns)
            yield certo, (f"{tabela.local}, linha {j}, os grupos somam {sum(partes)}, "
                          f"mas o total diz {campos[total]['n']}.")
