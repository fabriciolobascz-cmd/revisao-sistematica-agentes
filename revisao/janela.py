"""Janela para conferir um artigo sem usar o terminal."""
import csv
import queue
import sys
import threading
from pathlib import Path

from .arquivos import explicar, proteger
from .avulso import conferir_avulso, relatorio

AJUDA = """Escolha o artigo em Word (.docx) e clique em Conferir.

ERRO é uma contradição no próprio texto. AVISO é um ponto para você olhar.
O número depois de § é a posição do parágrafo, contando os títulos e as linhas vazias.

A planilha CSV é opcional. Com ela, o programa também avisa quais números do texto não estão nos resultados.

O arquivo não sai do computador e não é alterado. A leitura humana continua necessária."""


def conferir_arquivo(docx, planilha=None):
    """Devolva (texto, houve falha)."""
    try:
        erros, avisos = conferir_avulso(docx, planilha or None)
        return relatorio(erros, avisos, bool(planilha)), False
    except (OSError, ValueError, ArithmeticError, csv.Error, KeyError) as erro:
        return f"Não foi possível concluir. {explicar(erro)}", True


def gravar_lista(nome, conteudo, entradas):
    """O diálogo já pergunta sobre substituir. Nunca grave por cima do artigo."""
    proteger([nome], [e for e in entradas if e], sobrescrever=True)
    if Path(nome).suffix.lower() in (".docx", ".docm", ".doc", ".csv"):
        raise ValueError("Escolha um nome terminado em .txt.")
    Path(nome).write_text(conteudo, encoding="utf-8-sig")


def abrir(docx=None):
    try:
        import tkinter as tk
        from tkinter import filedialog, messagebox, ttk
        raiz = tk.Tk()
    except (ImportError, RuntimeError) as erro:
        raise ValueError("Este Python não tem a parte de janelas (tkinter). Use o comando conferir.") from erro
    except tk.TclError:
        raise ValueError("Não há tela disponível para abrir a janela. Use o comando conferir.") from None

    raiz.title("Conferir artigo")
    raiz.geometry("900x620")
    raiz.minsize(640, 420)
    artigo, planilha = tk.StringVar(value=str(docx or "")), tk.StringVar()
    respostas, conferidos = queue.Queue(), []

    quadro = ttk.Frame(raiz, padding=16)
    quadro.pack(fill="both", expand=True)
    quadro.columnconfigure(1, weight=1)
    quadro.rowconfigure(3, weight=1)

    def escolher(variavel, tipos):
        nome = filedialog.askopenfilename(parent=raiz, filetypes=tipos)
        if nome:
            variavel.set(nome)

    campos = ((artigo, "Artigo em Word", [("Word", "*.docx")]),
              (planilha, "Planilha CSV (opcional)", [("CSV", "*.csv")]))
    for i, (variavel, nome, tipos) in enumerate(campos):
        ttk.Label(quadro, text=nome).grid(row=i, column=0, sticky="w", pady=4)
        ttk.Entry(quadro, textvariable=variavel).grid(row=i, column=1, sticky="ew", padx=8)
        ttk.Button(quadro, text="Escolher", command=lambda v=variavel, t=tipos: escolher(v, t)).grid(
            row=i, column=2)

    botoes = ttk.Frame(quadro)
    botoes.grid(row=2, column=0, columnspan=3, sticky="w", pady=10)
    texto = tk.Text(quadro, wrap="word", font=("Segoe UI", 11), padx=12, pady=10, spacing3=6)
    texto.grid(row=3, column=0, columnspan=3, sticky="nsew")
    barra = ttk.Scrollbar(quadro, command=texto.yview)
    barra.grid(row=3, column=3, sticky="ns")
    texto.configure(yscrollcommand=barra.set)
    texto.tag_configure("ERRO", foreground="#A32718")
    texto.tag_configure("AVISO", foreground="#7A5600")

    def mostrar(conteudo):
        texto.configure(state="normal")
        texto.delete("1.0", "end")
        for linha in conteudo.splitlines():
            texto.insert("end", linha + "\n", linha.split(" | ")[0])
        texto.configure(state="disabled")

    def conferir():
        if not artigo.get().strip():
            messagebox.showinfo("Conferir artigo", "Escolha o artigo em Word primeiro.", parent=raiz)
            return
        conferidor.configure(state="disabled")
        salvador.configure(state="disabled")
        mostrar("Conferindo...")
        dados = artigo.get().strip(), planilha.get().strip()
        conferidos[:] = dados

        def trabalho():
            try:
                respostas.put(conferir_arquivo(*dados))
            except Exception as erro:  # A janela precisa voltar a responder.
                respostas.put((f"Falha inesperada ({type(erro).__name__}). Relate no GitHub sem enviar o artigo.", True))

        threading.Thread(target=trabalho, daemon=True).start()
        raiz.after(100, esperar)

    def esperar():
        try:
            conteudo, falhou = respostas.get_nowait()
        except queue.Empty:
            raiz.after(100, esperar)
            return
        mostrar(conteudo)
        conferidor.configure(state="normal")
        salvador.configure(state="disabled" if falhou else "normal")

    def salvar():
        nome = filedialog.asksaveasfilename(parent=raiz, defaultextension=".txt", initialfile="achados.txt",
                                            filetypes=[("Texto", "*.txt")])
        if nome:
            try:
                gravar_lista(nome, texto.get("1.0", "end-1c"), conferidos)
            except (OSError, ValueError) as erro:
                messagebox.showerror("Conferir artigo", explicar(erro), parent=raiz)

    conferidor = ttk.Button(botoes, text="Conferir", command=conferir)
    conferidor.pack(side="left")
    salvador = ttk.Button(botoes, text="Salvar a lista", command=salvar, state="disabled")
    salvador.pack(side="left", padx=8)
    mostrar(AJUDA)
    if docx:
        raiz.after(200, conferir)
    raiz.mainloop()


def principal():
    """Entrada do programa para Windows. Aceita um DOCX arrastado para o ícone."""
    if len(sys.argv) == 4 and sys.argv[1] == "--salvar":  # Usado no teste do programa montado.
        conteudo, falhou = conferir_arquivo(sys.argv[3])
        gravar_lista(sys.argv[2], conteudo, [sys.argv[3]])
        return int(falhou)
    try:
        abrir(sys.argv[1] if len(sys.argv) > 1 else None)
    except ValueError as erro:
        print(erro, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(principal())
