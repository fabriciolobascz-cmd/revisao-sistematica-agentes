"""Abertura, proteção e mensagens comuns a todos os comandos."""
import csv
import io
import os
import re
import sys
import zipfile
import zlib
from pathlib import Path

LIMITE_XML = 30_000_000
LIMITE_TOTAL = 500_000_000
LIMITE_TEXTO = 3_000_000  # Cerca de mil páginas.
LIMITE_COLUNAS = 63  # Máximo de colunas de uma tabela do Word.


def usar_utf8():
    """O Windows usa outra codificação quando a saída vai para um arquivo."""
    for fluxo in (sys.stdout, sys.stderr):
        codificacao = (getattr(fluxo, "encoding", None) or "").lower().replace("-", "")
        if codificacao != "utf8" and hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8", errors="backslashreplace")


def ler_texto(caminho):
    try:
        return Path(caminho).read_bytes().decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ValueError(f"{Path(caminho).name} não está em UTF-8. No Excel, use Salvar como e "
                         "escolha CSV UTF-8. No Bloco de Notas, escolha a codificação UTF-8.") from None


def abrir_csv(caminho):
    """Reconheça vírgula, ponto e vírgula ou tabulação pela linha do cabeçalho."""
    texto = ler_texto(caminho)
    cabecalho = texto.split("\n", 1)[0]
    separador = ";" if ";" in cabecalho else "\t" if "\t" in cabecalho else ","
    return io.StringIO(texto, newline=""), separador


def ler_dicionarios(caminho, campos):
    entrada, separador = abrir_csv(caminho)
    leitor = csv.DictReader(entrada, strict=True, delimiter=separador)
    if leitor.fieldnames != campos:
        raise ValueError(f"Cabeçalho esperado em {Path(caminho).name}: {','.join(campos)}. "
                         "As colunas podem ser separadas por vírgula, ponto e vírgula ou tabulação.")
    return leitor


def partes_xml(pacote):
    """O conteúdo declarado vale mais que a extensão do arquivo interno."""
    from docx.oxml.parser import parse_xml

    info = pacote.getinfo("[Content_Types].xml")
    if info.file_size > 1_000_000:
        raise ValueError("Lista de partes grande demais.")
    raiz = parse_xml(pacote.read(info))
    tipos = [(e.get("PartName") or "", e.get("Extension") or "") for e in raiz
             if (e.get("ContentType") or "").endswith("xml")]
    extensoes = tuple("." + ext.lower() for _, ext in tipos if ext)
    return {nome.lstrip("/").lower() for nome, _ in tipos if nome} | {
        p.filename.lower() for p in pacote.infolist() if extensoes and p.filename.lower().endswith(extensoes)}


def abrir_docx(caminho):
    """Converta qualquer defeito do pacote numa única mensagem."""
    from docx import Document
    from docx.opc.exceptions import OpcError
    from lxml.etree import LxmlError

    from .leitor import raizes_notas

    caminho, notas = Path(caminho), {}
    corpo_lido = False
    with caminho.open("rb"):  # Falta de arquivo ou de acesso tem mensagem própria.
        pass
    try:
        with zipfile.ZipFile(caminho) as pacote:
            partes = pacote.infolist()
            declaradas = partes_xml(pacote)
        xml = sum(p.file_size for p in partes if p.filename.lower().endswith((".xml", ".rels"))
                  or p.filename.lower() in declaradas)
        grande = xml > LIMITE_XML or sum(p.file_size for p in partes) > LIMITE_TOTAL
        doc = None if grande else Document(str(caminho))
        corpo_lido = not grande and doc.element.body is not None
        notas = {} if grande else raizes_notas(doc)
        raizes = [] if grande else [doc.element.body, *notas.values()]
        grande = grande or sum(len(t.text or "") for raiz in raizes for t in raiz.iter(
            "{*}t")) > LIMITE_TEXTO
        spans = [] if grande else [v for raiz in raizes for g in raiz.iter("{*}gridSpan")
                                   for nome, v in g.items() if nome.endswith("}val")]
    except (zipfile.BadZipFile, zlib.error, OpcError, LxmlError, NotImplementedError, RuntimeError,
            AttributeError, LookupError, EOFError, OSError, ValueError, TypeError):
        onde = "tem as notas de rodapé ou de fim danificadas" if corpo_lido and not notas \
            else "não é um DOCX válido ou está danificado"
        raise ValueError(f"{caminho.name} {onde}. Abra no Word e "
                         "salve uma cópia no formato .docx, sem senha.") from None
    if grande:
        raise ValueError(f"{caminho.name} passa do tamanho aceito depois de descompactado. "
                         f"O limite é de {LIMITE_TEXTO // 10**6} milhões de caracteres, "
                         f"{LIMITE_XML // 10**6} MB de XML e {LIMITE_TOTAL // 10**6} MB no total.")
    if any(not re.fullmatch(r"[0-9]{1,2}", v) or not 1 <= int(v) <= LIMITE_COLUNAS for v in spans):
        raise ValueError(f"{caminho.name} tem uma tabela com mesclagem de colunas inválida.")
    return doc


def decisoes(caminho):
    """Conte as linhas em que alguém já escreveu a decisão ou o motivo."""
    try:
        entrada, separador = abrir_csv(caminho)
        return sum(any((linha.get(c) or "").strip() for c in ("decisao_humana", "motivo"))
                   for linha in csv.DictReader(entrada, delimiter=separador))
    except (OSError, ValueError, csv.Error):
        return 0


def proteger(saidas, entradas=(), sobrescrever=False):
    """Verifique todas as saídas antes de gravar a primeira."""
    saidas, entradas = [Path(s) for s in saidas], [Path(e) for e in entradas]
    if len({s.resolve() for s in saidas}) != len(saidas) or any(
            s.resolve() == e.resolve() or (s.exists() and e.exists() and s.samefile(e))
            for s in saidas for e in entradas):
        raise ValueError("Escolha saídas diferentes entre si e dos arquivos de entrada.")
    existentes = [s for s in saidas if os.path.lexists(s)]
    if existentes and not sobrescrever:
        aviso = "Nada foi gravado. Já existe: " + ", ".join(map(str, existentes)) + "."
        preenchidas = sum(decisoes(s) for s in existentes if s.suffix.lower() == ".csv")
        if preenchidas:
            aviso += f" Há {preenchidas} linha(s) com decisão humana ou motivo preenchidos."
        raise ValueError(aviso + " Escolha outro nome ou acrescente --sobrescrever para substituir.")
    for saida in existentes:
        if saida.is_dir():
            raise ValueError(f"{saida} é uma pasta. Informe o nome de um arquivo.")
        with saida.open("r+b"):  # Falha aqui se o arquivo estiver aberto no Word.
            pass


def explicar(erro):
    if isinstance(erro, FileNotFoundError) and not erro.filename:
        return "O programa pedido não foi encontrado. Confira o comando depois de --."
    if isinstance(erro, FileNotFoundError):
        return (f"Arquivo ou pasta não encontrado: {erro.filename}. "
                "Confira o nome e se o terminal está na pasta certa.")
    if isinstance(erro, PermissionError):
        return (f"Sem acesso a {erro.filename}. Confira se é um arquivo e feche-o no Word "
                "ou no Excel antes de tentar de novo.")
    if isinstance(erro, csv.Error):
        return "CSV malformado. Confira se há aspas abertas sem fechamento."
    if isinstance(erro, ArithmeticError):
        return "Os valores são grandes ou pequenos demais para o cálculo. Confira as unidades."
    return str(erro)
