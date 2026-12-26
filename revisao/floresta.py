"""A mesma geometria em SVG para leitura e em PNG para o Word."""
import math
import unicodedata
from xml.etree.ElementTree import Element, SubElement, tostring

from PIL import Image, ImageDraw, ImageFont


def fonte_png():
    for nome in ("Arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"):
        try:
            return ImageFont.truetype(nome, 38), True
        except OSError:
            continue
    return ImageFont.load_default(size=38), False


def duas_casas(valor):
    """Um efeito de -0,004 vira 0,00, sem o sinal."""
    texto = f"{valor:.2f}"
    return "0.00" if texto == "-0.00" else texto


def rotulos(nomes, limite=36):
    """Corte no meio para manter o ano. Numere se dois cortes ficarem iguais."""
    curtos = [n if len(n) <= limite else n[:limite-15] + "..." + n[-12:] for n in nomes]
    return [f"{i}. {c}" if curtos.count(c) > 1 else c for i, c in enumerate(curtos, 1)]


def floresta(estudos, valores):
    if not estudos:
        raise ValueError("A figura precisa de pelo menos um estudo.")
    linhas = list(estudos)
    for nome, chave in (("Efeito comum", "comum"), ("Aleatórios", "aleatorio")):
        if chave in valores:
            linhas.append((nome, valores[chave], valores[chave+"_inf"], valores[chave+"_sup"]))
    altura = 96 + 42 * len(linhas)
    fonte, acentos = fonte_png()
    nomes = rotulos([l[0] for l in linhas])
    medidas = [f"{duas_casas(m)} ({duas_casas(inf)} a {duas_casas(sup)})".replace(".", ",") for _, m, inf, sup in linhas]
    # Alargue a figura se um nome ou uma medida não couber na sua coluna.
    inicio = 220 + max(0, math.ceil(max(fonte.getlength(n) for n in nomes) / 2) - 190)
    fim = inicio + 386
    largura = fim + 314 + max(0, math.ceil(max(fonte.getlength(m) for m in medidas) / 2) - 280)
    borda, margem = largura - 20, largura - 16
    svg = Element("svg", xmlns="http://www.w3.org/2000/svg", width=str(largura),
                  height=str(altura), viewBox=f"0 0 {largura} {altura}")
    SubElement(svg, "title").text = "Diferenças de médias e intervalos de confiança de 95%"
    SubElement(svg, "rect", width="100%", height="100%", fill="white")
    imagem = Image.new("RGB", (largura*2, altura*2), "white")
    tela = ImageDraw.Draw(imagem)
    tinta, verde, cinza = "#18324a", "#007067", "#bfccd5"

    def texto(x, y, s, cor=tinta, direita=False):
        attrs = {"font-family": "Arial, sans-serif", "font-size": "19",
                 "text-anchor": "end" if direita else "start"}
        SubElement(svg, "text", x=str(x), y=str(y+6), fill=cor, **attrs).text = s
        if not acentos:
            s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
        tela.text((2*x, 2*y), s, font=fonte, fill=cor, anchor="rm" if direita else "lm")

    def linha(x, y, xf, yf, cor, espessura=2):
        SubElement(svg, "line", x1=str(x), y1=str(y), x2=str(xf), y2=str(yf),
                   stroke=cor, **{"stroke-width": str(espessura)})
        tela.line((2*x, 2*y, 2*xf, 2*yf), fill=cor, width=2*espessura)

    minimo = min(0, min(l[2] for l in linhas))
    maximo = max(0, max(l[3] for l in linhas))
    def pos(x):
        return round(inicio + (fim-inicio) * (x-minimo) / (maximo-minimo))

    texto(16, 23, "Estudo ou modelo")
    texto(inicio, 23, "Diferença de médias")
    texto(borda, 23, "DM (IC de 95%)", direita=True)
    linha(16, 45, margem, 45, cinza)
    linha(pos(0), 46, pos(0), altura-44, cinza)
    texto(pos(0)+5, altura-23, "0")
    for i, (_, m, inf, sup) in enumerate(linhas):
        y = 68 + 42*i
        resumo = i >= len(estudos)
        cor = verde if resumo else tinta
        texto(16, y, nomes[i], cor)
        texto(borda, y, medidas[i], cor, True)
        a, x, b = pos(inf), pos(m), pos(sup)
        if resumo:
            if i == len(estudos):
                linha(16, y-21, margem, y-21, cinza)
            pontos = [(a, y), (x, y-10), (b, y), (x, y+10)]
            SubElement(svg, "polygon", points=" ".join(f"{u},{v}" for u,v in pontos), fill=cor)
            tela.polygon([(2*u, 2*v) for u,v in pontos], fill=cor)
        else:
            linha(a, y, b, y, cor)
            for ponta in (a, b):
                linha(ponta, y-5, ponta, y+5, cor)
            linha(x, y-6, x, y+6, cor, 12)
    return tostring(svg, encoding="unicode"), imagem
