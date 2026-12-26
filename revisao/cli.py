"""Interface de linha de comando. Todos os caminhos partem da pasta atual."""
import argparse
import csv
import sys
from pathlib import Path

from .arquivos import abrir_docx, explicar, proteger, usar_utf8
from .dados import analisar, comparar
from .manuscrito import conferir_manuscrito, contar, gerar
from .retomada import executar


SAIDAS = {"analisar": "resultados", "metanalise": "resultados", "gerar": "docx",
          "comparar": "destino"}


def argumentos(argv):
    parser = argparse.ArgumentParser(prog="python -m revisao", description=__doc__)
    sub = parser.add_subparsers(dest="acao", required=True)
    sub.add_parser("exemplo", help="Recriar o exemplo fictício em saida/")
    for nome, campos in {
        "analisar": "estudos resultados",
        "metanalise": "estudos resultados",
        "gerar": "modelo resultados docx",
        "contar": "docx",
        "conferir_manuscrito": "docx resultados modelo revista",
        "conferir": "docx resultados",
        "comparar": "a b destino",
    }.items():
        p = sub.add_parser(nome)
        for campo in campos.split():
            p.add_argument(campo, type=Path)
        if nome in SAIDAS:
            p.add_argument("--sobrescrever", action="store_true",
                           help="Substituir arquivos de saída que já existam")
    retomar = sub.add_parser("retomar", help="Executar uma etapa até obter código zero")
    retomar.add_argument("--pasta", required=True, type=Path)
    retomar.add_argument("--tentativas", type=int, default=3)
    retomar.add_argument("--espera", type=int, default=60)
    retomar.add_argument("--prazo", type=int, default=1800)
    retomar.add_argument("comando", nargs=argparse.REMAINDER)
    return parser.parse_args(argv)


def conferir(*args):
    medidas, erros = conferir_manuscrito(*args)
    print(f"DOCX | {medidas['palavras']} palavras no corpo | {medidas['referencias']} referências")
    for erro in erros:
        print(f"ERRO | {erro}")
    print(f"Conferência automática | {len(erros)} erro(s)")
    return int(bool(erros))


def exemplo():
    from .sintese import exportar, nomes

    origem, saida = Path("exemplo"), Path("saida")
    resultados, docx = saida / "resultados.csv", saida / "manuscrito.docx"
    proteger([*nomes(resultados), docx], sobrescrever=True)
    modelo = origem / "sintese.txt"
    exportar(origem / "voos.csv", resultados, origem / "estudos.csv")
    gerar(modelo, resultados, docx)
    print("Exercício fictício | saida/resultados.csv | saida/manuscrito.docx")
    print("Exclusões e retiradas em saida/relatorio.txt | Gráfico em saida/floresta.svg e .png")
    return conferir(docx, resultados, modelo, origem / "revista.toml")


def main(argv=None):
    usar_utf8()
    a = argumentos(argv)
    try:
        if a.acao in SAIDAS:
            from .sintese import nomes
            campo = SAIDAS[a.acao]
            destino = getattr(a, campo)
            entradas = [v for k, v in vars(a).items() if k != campo and isinstance(v, Path)]
            proteger(nomes(destino) if a.acao == "metanalise" else [destino], entradas,
                     a.sobrescrever)
        if a.acao == "exemplo":
            return exemplo()
        if a.acao == "analisar":
            analisar(a.estudos, a.resultados)
        elif a.acao == "metanalise":
            from .sintese import exportar
            print(exportar(a.estudos, a.resultados), end="")
        elif a.acao == "gerar":
            gerar(a.modelo, a.resultados, a.docx)
        elif a.acao == "contar":
            print(f"{contar(abrir_docx(a.docx))} palavras no corpo")
        elif a.acao == "conferir_manuscrito":
            return conferir(a.docx, a.resultados, a.modelo, a.revista)
        elif a.acao == "conferir":
            from .avulso import conferir_avulso
            erros, avisos = conferir_avulso(a.docx, a.resultados)
            for erro in erros:
                print(f"ERRO | {erro}")
            for aviso in avisos:
                print(f"AVISO | {aviso}")
            print(f"Conferência avulsa | {len(erros)} erro(s) | {len(avisos)} aviso(s)")
            return int(bool(erros))
        elif a.acao == "comparar":
            total, pendentes = comparar(a.a, a.b, a.destino)
            print(f"{total} itens | pendências humanas: {pendentes}")
        elif a.acao == "retomar":
            cmd = a.comando[1:] if a.comando[:1] == ["--"] else a.comando
            return executar(a.pasta, cmd, a.tentativas, a.espera, a.prazo)
    except (OSError, ValueError, ArithmeticError, csv.Error, KeyError) as erro:
        print(f"Não foi possível concluir. {explicar(erro)}", file=sys.stderr)
        return 2
    return 0


def conferir_cli():
    return main(["conferir_manuscrito", *sys.argv[1:]])
