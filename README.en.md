# Systematic reviews with AI agents

[Português](README.md) · [Workflow, in Portuguese](METODO.md) · [Tests for 0.3.0-beta, in Portuguese](ESTADO_BETA.md)

Does your paper have a reversed confidence interval? A percentage that does not match its n? A citation missing from the reference list? This program looks for those errors in your Word file before a journal reviewer finds them.

![Left, four sentences from a fictional manuscript with errors highlighted. Right, the program output with two errors and three warnings.](imagens/demonstracao.en.svg)

The image shows the messages the program returned for that text. Commands and messages are in Portuguese: ERRO means error and AVISO means warning.

## What you get

- A checker for manuscripts in English and Portuguese, with a window for choosing the file or a single command. There is no code to write and no template to follow.
- An example meta-analysis that goes from CSV files to a Word document with a forest plot. We compared its results with the R packages meta and metafor.
- A tool that compares the spreadsheets of two independent reviewers.
- An optional [workflow, in Portuguese](METODO.md), for sharing a systematic review between your team and Claude Code or Codex agents.

The program does not use AI. Once installed it works offline, and your manuscript stays on your computer. It is free and open source.

This is still a beta and it misses errors. Your paper still needs a human reader.

Tried it on your paper? [Tell me what it got wrong or missed](../../issues/new/choose), using an invented sentence that shows the problem. Do not paste text from your manuscript, because the page is public.

## Windows, without installing Python

1. Open the [releases page](../../releases) and download `ConferirArtigo-Windows.zip`.
2. Extract it and open `ConferirArtigo.exe`.
3. Choose your Word file (Escolher) and click Conferir.

The program has no digital signature, because certificates cost money. Windows may show a "Windows protected your PC" message. If you would rather not run an unsigned program, use the Python steps below. The [build file](.github/workflows/programa.yml) runs on GitHub and is open to read.

## About the example

All studies are fictional. Paper gliders illustrate missing data, studies with no events and differences between study results.

## First run

1. Download Python 3.13 from https://www.python.org/downloads/. On Windows, tick "Add python.exe to PATH" in the installer.
2. On GitHub, click Code and then Download ZIP. Extract the file.
3. Open the folder that contains this README. On Windows, right-click an empty area and choose "Open in Terminal".

The project accepts Python 3.11 or later. We tested 3.11 and 3.13. Run one line at a time. Installation downloads the dependencies. The example and both checkers then run offline without R, an API key or an AI account.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install ".[teste]"
.\.venv\Scripts\python.exe -m revisao exemplo
```

If Windows only recognizes `py`, start with `py -3 -m venv .venv`. Use a short folder path if installation fails because of path length.

### macOS and Linux

The automated tests pass on macOS and Linux. Nobody has followed these steps by hand on those systems yet.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install ".[teste]"
.venv/bin/python -m revisao exemplo
```

Linux may require a separate `venv` package.

## Read the results

Open `saida/manuscrito.docx`. The first exercise compares counts per track. The second compares flight distance in metres and the probability of hitting a target. Squares show individual mean differences and lines show their confidence intervals. Diamonds show the common-effect and random-effects estimates.

![Forest plot showing mean differences in metres for five fictional studies and two pooled estimates](exemplo/floresta.svg)

Five studies contribute to the mean difference. Four contribute to the Mantel-Haenszel risk ratio because neither group in Brumel hit the target. See `saida/relatorio.txt` for exclusions and leave-one-out results. The folder also contains `resultados.csv`, `floresta.svg` and `floresta.png`. Running the example again overwrites these files and the DOCX. Save edits elsewhere. Close Word before running the example again.

## Check a different manuscript

On Windows, put `manuscript.docx` in the project folder and run:

```powershell
.\.venv\Scripts\python.exe -m revisao conferir manuscript.docx
```

To open the window instead, run `.\.venv\Scripts\python.exe -m revisao janela`. Add `--salvar findings.txt` to save the list.

If you have your results in a spreadsheet, add the CSV and the checker lists numbers in the text that are not in it:

```powershell
.\.venv\Scripts\python.exe -m revisao conferir manuscript.docx results.csv
```

On macOS and Linux, start with `.venv/bin/python`.

Use a UTF-8 CSV with a header such as `key,value` and rows such as `mean,1.25`. The checker reads `value` or `valor`. If neither exists, it reads numeric cells in all columns. Delimiters can be commas, semicolons or tabs. Quote decimal commas in comma-separated files.

In a new Word document, type `1.5 (95% CI 0.8 to 1.2)` and, on another line, `3/10 (40%)`. Save, close Word and run `conferir`. You should see two errors.

The checker also looks for reversed limits, unmatched citations and references, and draft markers. It compares p values with their confidence intervals, group counts with table totals, and numbers in the abstract with the main text. `§4` means the fourth paragraph, counting headings and empty lines. ERRO marks a contradiction inside the document, such as an estimate outside its own interval. AVISO marks cases with another possible reading and numbers missing from the CSV. Exit codes are 0 when there is no ERRO, even with warnings, 1 when there is at least one ERRO and 2 for invalid input or read failures.

Use explicit citations such as `[1]`, `[2–4]` or `[LUM]` and a separate `References` heading. The checker recognizes some author-year patterns. It can miss errors and flag correct text. It does not infer the meaning of a sentence or match each number to a particular outcome. It reads footnotes and endnotes. It does not read page headers and footers, equations or figures. Check those, tracked changes and formatting yourself.

## Run individual steps

On Windows:

```powershell
.\.venv\Scripts\python.exe -m revisao conferir_manuscrito saida/manuscrito.docx saida/resultados.csv exemplo/sintese.txt exemplo/revista.toml
.\.venv\Scripts\python.exe -m revisao contar saida/manuscrito.docx
.\.venv\Scripts\python.exe -m revisao comparar exemplo/a.csv exemplo/b.csv saida/comparacao.csv
.\.venv\Scripts\python.exe -m revisao metanalise exemplo/voos.csv saida/voos/resultados.csv
.\.venv\Scripts\python.exe -m pytest -q
```

On macOS and Linux, replace `.\.venv\Scripts\python.exe` with `.venv/bin/python`.

`analisar`, `metanalise`, `gerar` and `comparar` stop without writing anything if an output file already exists. Choose another name or add `--sobrescrever` at the end of the command. With that option, `comparar` erases decisions already entered in the spreadsheet.

Change an interval in the Word table, save and close the file, then run only the first command. This template checker compares numbers by position, table rows and the embedded image against the saved PNG. It does not notice changes in wording, such as "more" replaced by "fewer". The comparison command places two reviewers’ answers side by side and leaves decisions to the team.

## Scope and attribution

[The workflow](METODO.md) assigns writing, independent extraction, two simulated reviews and triage to separate sessions. The team picks a role in [AGENTS.md](AGENTS.md), which is in Portuguese. People control access and make decisions. The prompts do not launch agents or enforce isolation. Check permissions and costs before using an AI service. Simulated reviews cannot replace peer review. An error in the source can survive every document check. Comparisons with R use invented data only. Check that the methods suit your data before analysing real studies.

Author and copyright holder: Fabricio Correia Lobascz.
Claude and Codex assisted with the method and code.

Code under [MIT](LICENSE) and texts under [CC BY 4.0](LICENSE-TEXTOS.md). See [citation details](CITATION.cff) and [contribution and privacy guidance, in Portuguese](CONTRIBUTING.md).
