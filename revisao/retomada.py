"""Controle local de uma etapa idempotente, com orçamento por pasta."""
import json
import os
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path


def executar(pasta, comando, tentativas=3, espera=60, prazo=1800):
    if not comando or tentativas < 1 or espera < 0 or prazo < 1:
        raise ValueError("Informe comando, tentativas e prazo positivos e espera não negativa.")
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    trava, log, parar = (pasta / s for s in ("execucao.lock", "log.jsonl", "PARAR"))

    def registrar(evento, numero, codigo=None):
        registro = dict(hora=datetime.now(timezone.utc).isoformat(), evento=evento,
                        tentativa=numero, codigo=codigo)
        with log.open("a", encoding="utf-8") as arq:
            arq.write(json.dumps(registro) + "\n")
            arq.flush()
            os.fsync(arq.fileno())
        print(f"Tentativa {numero} de {tentativas} | {evento}", flush=True)

    try:
        arquivo = trava.open("x", encoding="ascii")
    except FileExistsError:
        raise ValueError("Trava ativa. Confira o processo antes de retomar.") from None
    try:
        with arquivo:
            arquivo.write(str(os.getpid()))
        numero = 0
        if log.exists():
            for linha in log.read_text(encoding="utf-8").splitlines():
                registro = json.loads(linha)
                numero = registro["tentativa"]
                if registro["evento"] == "concluida":
                    print("Etapa já concluída.")
                    return 0
        while numero < tentativas:
            if parar.exists():
                registrar("pausada", numero)
                return 1
            numero += 1
            registrar("inicio", numero)
            try:
                codigo = subprocess.run(comando, shell=False, timeout=prazo, check=False).returncode
            except subprocess.TimeoutExpired:
                registrar("tempo_esgotado", numero)
            except OSError:
                registrar("erro_ao_iniciar", numero)
                raise
            else:
                if codigo == 0:
                    registrar("concluida", numero, codigo)
                    return 0
                registrar("falha", numero, codigo)
            if numero < tentativas:
                for _ in range(espera):
                    if parar.exists():
                        break
                    time.sleep(1)
        registrar("limite", numero)
        return 1
    finally:
        trava.unlink()
