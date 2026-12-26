"""Busca local em texto e DOCX. O relatório omite trechos e termos privados."""
import argparse
import io
import re
import subprocess
import unicodedata
import zipfile
from pathlib import Path
from xml.etree import ElementTree

from .arquivos import usar_utf8

LOCAL = "termos.local.txt"
IMAGENS = (".png", ".jpg", ".jpeg", ".gif", ".bmp", ".tif", ".tiff", ".emf", ".wmf")
# Somente linhas completas de atribuição nos arquivos indicados.
AUTORIA = {
    "LICENSE": ("Copyright (c) 2026 Fabricio Correia Lobascz",),
    "LICENSE-TEXTOS.md": ("Atribuição dos textos a Fabricio Correia Lobascz.",),
    "CITATION.cff": ("  - given-names: Fabricio Correia",
                     'repository-code: "https://github.com/fabriciolobascz-cmd/revisao-sistematica-agentes"'),
    "pyproject.toml": ('authors = [{name = "Fabricio Correia Lobascz"}]',),
    "CONTRIBUTING.md": ("O titular é Fabricio Correia Lobascz.",),
    "README.md": ("Autor e titular do código e dos textos: Fabricio Correia Lobascz.",),
    "README.en.md": ("Author and copyright holder: Fabricio Correia Lobascz.",),
}
PADROES = {
    "email": r"[\w.+-]+@[\w.-]+\.[a-z]{2,}",
    "identificador pessoal": r"\b\d{4}[- ]?\d{4}[- ]?\d{4}[- ]?\d{3}[\dx]\b",
    "perfil local": r"(?:\b[a-z]:[\\/]+|[\\/]+(?:home|users)[\\/]+|file:/{2}|%(?:userprofile|appdata)%)",
    "registro": r"\b(?:crd\d{6,}|nct\d{8}|isrctn\d{8}|10\.\d{4,9}/\S+)",
    "conta": r"(?<!\w)@(?!dataclass\b|pytest\.(?:mark\.|fixture\b))[a-z][\w.-]{2,}",
}


def normalizar(texto):
    texto = unicodedata.normalize("NFKD", texto.casefold())
    return "".join(c for c in texto if not unicodedata.combining(c))


def termos(arquivo):
    lista = [normalizar(t.strip()) for t in arquivo.read_text(encoding="utf-8-sig").splitlines()
             if t.strip() and not t.lstrip().startswith("#")]
    if not lista:
        raise ValueError("Lista local vazia.")
    return set(lista)


def verificar(texto, lista):
    texto = normalizar(texto)
    tipos = {tipo for tipo, padrao in PADROES.items() if re.search(padrao, texto)}
    for termo in lista:
        if len(termo) <= 3:
            achou = re.search(r"(?<![a-z0-9])" + re.escape(termo) + r"(?![a-z0-9])", texto)
        else:
            achou = termo in texto
        if achou:
            tipos.add("termo local")
            break
    return tipos


def inspecionar(nome, dados, lista):
    problemas = verificar(nome, lista)
    if Path(nome).name.casefold() == LOCAL or (
        Path(nome).name == "termos.modelo.txt" and dados.strip()
    ):
        return problemas | {"lista privada exposta"}
    if nome.lower().endswith(".docx"):
        with zipfile.ZipFile(io.BytesIO(dados)) as doc:
            for parte in doc.namelist():
                problemas.update(verificar(parte, lista))
                if parte.endswith("/") or parte.lower().endswith(IMAGENS):
                    continue
                if not parte.lower().endswith((".xml", ".rels")):
                    problemas.add("binário não inspecionado")
                else:
                    xml = doc.read(parte)
                    raiz = ElementTree.fromstring(xml)
                    problemas.update(verificar(xml.decode("utf-8"), lista))
                    problemas.update(verificar("".join(raiz.itertext()), lista))
                    problemas.update(verificar(" ".join(raiz.itertext()), lista))
        return problemas
    try:
        texto = dados.decode("utf-8-sig")
    except UnicodeDecodeError:
        return problemas | {"binário não inspecionado"}
    if "\0" in texto:
        problemas.add("binário não inspecionado")
    problemas.update(verificar(texto, set()))
    if lista and nome in AUTORIA:
        texto = "\n".join(l for l in texto.splitlines() if l not in AUTORIA[nome])
    if lista and nome == "revisao/privacidade.py":
        # Verifique também este módulo. Reconheça apenas as constantes acima.
        for linhas in AUTORIA.values():
            for linha in linhas:
                texto = texto.replace(repr(linha), "").replace('"' + linha + '"', "")
    return problemas | verificar(texto, lista)


def git(*args):
    return subprocess.check_output(["git", *args], stderr=subprocess.DEVNULL)


def inventario():
    """O índice pode conter um segredo já apagado do arquivo de trabalho."""
    nomes = git("ls-files", "-z", "--cached", "--others", "--exclude-standard")
    indice = set(git("ls-files", "-z", "--cached").split(b"\0"))
    for bruto in sorted(set(nomes.split(b"\0")) - {b""}):
        nome = bruto.decode("utf-8")
        caminho = Path(nome)
        if caminho.is_symlink():
            raise ValueError("Link não inspecionado.")
        atual = caminho.read_bytes() if caminho.is_file() else None
        if atual is not None:
            yield nome, atual
        if bruto in indice:
            preparado = git("show", ":" + nome)
            if preparado != atual:
                yield nome, preparado


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    grupo = parser.add_mutually_exclusive_group()
    grupo.add_argument("--publico", action="store_true", help="Só padrões gerais, para CI")
    grupo.add_argument("--termos", type=Path, default=Path(LOCAL))
    parser.add_argument("extras", type=Path, nargs="*", help="Saídas ignoradas a verificar")
    args = parser.parse_args(argv)
    usar_utf8()
    try:
        lista = set() if args.publico else termos(args.termos)
        arquivos = list(inventario())
        if not arquivos:
            raise ValueError("Inventário vazio.")
        arquivos.extend((p.as_posix(), p.read_bytes()) for p in args.extras)
        falhas = 0
        for i, (nome, dados) in enumerate(arquivos, 1):
            alertas = inspecionar(nome, dados, lista)
            if alertas:
                falhas += 1
                rotulo = f"arquivo {i}" if verificar(nome, lista) else nome
                print(rotulo, "|", ", ".join(sorted(alertas)))
        print(f"{len(arquivos)} arquivos ou versões | {len(lista)} termos locais | {falhas} alertas")
        return int(bool(falhas))
    except (OSError, ValueError, ElementTree.ParseError, zipfile.BadZipFile,
            subprocess.CalledProcessError) as erro:
        print(f"Busca incompleta ({type(erro).__name__}). Confira Git, arquivos e lista local.")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
