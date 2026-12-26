"""Controle local de uma etapa idempotente, com orçamento por pasta."""
import hashlib
import json
import os
import signal
import subprocess
import time
from datetime import datetime, timezone
from pathlib import Path


def rodar(comando, prazo):
    """No fim do prazo, encerre também os processos abertos pelo comando."""
    extra = {} if os.name == "nt" else {"start_new_session": True}
    processo = subprocess.Popen(comando, shell=False, **extra)
    try:
        return processo.wait(timeout=prazo)
    except BaseException:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(processo.pid)], capture_output=True, check=False)
        else:
            try:
                os.killpg(processo.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        processo.kill()
        processo.wait()
        raise


def ler_log(log, marca):
    """Devolva a última tentativa e se a etapa terminou."""
    numero, pronta = 0, False
    for i, linha in enumerate(log.read_text(encoding="utf-8", errors="replace").splitlines(), 1):
        try:
            registro = json.loads(linha)
            numero, evento = int(registro["tentativa"]), registro["evento"]
        except (ValueError, TypeError, KeyError):
            raise ValueError(f"A linha {i} de {log} está danificada. Confira o que já foi feito e "
                             "use uma pasta nova.") from None
        if registro.get("comando", marca) != marca:
            raise ValueError("Esta pasta já foi usada com outro comando. Use uma pasta nova para cada etapa.")
        pronta |= evento == "concluida"
    return numero, pronta


def executar(pasta, comando, tentativas=3, espera=60, prazo=1800):
    if not comando or tentativas < 1 or espera < 0 or prazo < 1:
        raise ValueError("Informe comando, tentativas e prazo positivos e espera não negativa.")
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    trava, log, parar = (pasta / s for s in ("execucao.lock", "log.jsonl", "PARAR"))

    resumo = hashlib.sha256(json.dumps([str(c) for c in comando]).encode()).hexdigest()[:16]

    def registrar(evento, numero, codigo=None):
        registro = dict(hora=datetime.now(timezone.utc).isoformat(), evento=evento,
                        tentativa=numero, codigo=codigo, comando=resumo)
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
            numero, pronta = ler_log(log, resumo)
            if pronta:
                print("Etapa já concluída.")
                return 0
        while numero < tentativas:
            if parar.exists():
                registrar("pausada", numero)
                return 1
            numero += 1
            registrar("inicio", numero)
            try:
                codigo = rodar(comando, prazo)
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
