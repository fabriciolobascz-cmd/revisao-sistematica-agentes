"""Junte as licenças do que vai dentro do programa para Windows. Falhe se faltar alguma."""
import re
import sys
from importlib.metadata import distribution
from pathlib import Path

partes = []
for nome in ("python-docx", "lxml", "typing_extensions", "pyinstaller"):
    pacote = distribution(nome)
    textos = [pacote.locate_file(a).read_text(encoding="utf-8", errors="replace") for a in pacote.files or []
              if re.search(r"(?i)(?:^|/)(?:licen[cs]es?|copying)[^/]*$", a.as_posix()) and "site-packages" not in a.name]
    if not textos:
        raise SystemExit(f"Licença de {nome} não encontrada.")
    partes += [f"===== {nome} {pacote.version} =====", *textos]
python = Path(sys.base_prefix) / "LICENSE.txt"
partes += [f"===== Python {sys.version.split()[0]} =====", python.read_text(encoding="utf-8", errors="replace")]
Path(sys.argv[1]).write_text("\n\n".join(partes), encoding="utf-8")
