"""A mesma geometria em SVG para leitura e em PNG para o Word."""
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


def floresta(estudos, valores):
    if not estudos:
        raise ValueError("A figura precisa de pelo menos um estudo.")
    linhas = list(estudos)
    for nome, chave in (("Efeito comum", "comum"), ("Aleatórios", "aleatorio")):
        if chave in valores:
            linhas.append((nome, valores[chave], valores[chave+"_inf"], valores[chave+"_sup"]))
    altura = 96 + 42 * len(linhas)
    largura = 920
    svg = Element("svg", xmlns="http://www.w3.org/2000/svg", width=str(largura),
                  height=str(altura), viewBox=f"0 0 {largura} {altura}")
    SubElement(svg, "title").text = "Diferenças de médias e intervalos de confiança de 95%"
    SubElement(svg, "rect", width="100%", height="100%", fill="white")
    imagem = Image.new("RGB", (largura*2, altura*2), "white")
    tela = ImageDraw.Draw(imagem)
    fonte, acentos = fonte_png()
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
        return round(220 + 386 * (x-minimo) / (maximo-minimo))

    texto(16, 23, "Estudo ou modelo")
    texto(220, 23, "Diferença de médias")
    texto(900, 23, "DM (IC de 95%)", direita=True)
    linha(16, 45, 904, 45, cinza)
    linha(pos(0), 46, pos(0), altura-44, cinza)
    texto(pos(0)+5, altura-23, "0")
    for i, (nome, m, inf, sup) in enumerate(linhas):
        y = 68 + 42*i
        resumo = i >= len(estudos)
        cor = verde if resumo else tinta
        texto(16, y, nome if len(nome) <= 16 else nome[:13]+"...", cor)
        texto(900, y, f"{m:.2f} ({inf:.2f} a {sup:.2f})".replace(".", ","), cor, True)
        a, x, b = pos(inf), pos(m), pos(sup)
        if resumo:
            if i == len(estudos):
                linha(16, y-21, 904, y-21, cinza)
            pontos = [(a, y), (x, y-10), (b, y), (x, y+10)]
            SubElement(svg, "polygon", points=" ".join(f"{u},{v}" for u,v in pontos), fill=cor)
            tela.polygon([(2*u, 2*v) for u,v in pontos], fill=cor)
        else:
            linha(a, y, b, y, cor)
            for ponta in (a, b):
                linha(ponta, y-5, ponta, y+5, cor)
            linha(x, y-6, x, y+6, cor, 12)
    return tostring(svg, encoding="unicode"), imagem
