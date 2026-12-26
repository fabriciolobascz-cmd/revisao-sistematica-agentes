# Systematic reviews with AI agents

[Português](README.md) · [Workflow in Portuguese](METODO.md) · [Tests for 0.2.0-beta](ESTADO_BETA.md)

This project helps health students and researchers check manuscripts without writing code. The example takes study data from CSV files, runs a meta-analysis and produces a Word document. You can also check your own English or Portuguese DOCX without using a template. The command names and messages are in Portuguese.

All studies are fictional. Paper gliders illustrate missing data, studies with no events and differences between study results.

## First run

Install Python 3.11 or 3.13. Extract the project and open a terminal in the folder containing this file. Run one line at a time. Installation downloads the dependencies. The example and both checkers then run offline without R, an API key or an AI account.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install ".[teste]"
.\.venv\Scripts\python.exe -m revisao exemplo
```

If Windows only recognizes `py`, start with `py -3 -m venv .venv`. Use a short folder path if installation fails because of path length.

### macOS and Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install ".[teste]"
.venv/bin/python -m revisao exemplo
```

Linux may require a separate `venv` package.

## Read the results

Open `saida/manuscrito.docx`. The first exercise compares counts per track. The second compares flight distance in metres and the probability of hitting a target. Squares show individual mean differences and lines show their confidence intervals. Diamonds show the common-effect and random-effects estimates.

![Forest plot showing mean differences in metres for five fictional studies and two pooled estimates](exemplo/floresta.svg)

Five studies contribute to the mean difference. Four contribute to the Mantel-Haenszel risk ratio because neither group in Brumel hit the target. See `saida/relatorio.txt` for exclusions and leave-one-out results. The folder also contains `resultados.csv`, `floresta.svg` and `floresta.png`. Running the example again overwrites these files and the DOCX. Save edits elsewhere.

## Check a different manuscript

In the following commands, replace `python` with the interpreter from the second installation line.

```text
python -m revisao conferir manuscript.docx results.csv
```

Use a UTF-8 CSV with a header such as `key,value` and rows such as `mean,1.25`. The checker reads `value` or `valor`. If neither exists, it reads numeric cells in all columns. Delimiters can be commas, semicolons or tabs. Quote decimal commas in comma-separated files.

Try `1.5 (95% CI 0.8 to 1.2)` or `3/10 (40%)`. Both should produce an error. The checker also flags reversed limits, unmatched citations and references, and draft markers. A number missing from the CSV only generates a warning. Exit codes are 0 for no errors, 1 for findings and 2 for invalid input or read failures.

Use explicit citations such as `[1]`, `[2–4]` or `[LUM]` and a separate `References` heading. The checker recognizes some author-year patterns. It can miss errors and flag correct text. It does not infer the meaning of a sentence or match each number to a particular outcome. Check footnotes, tracked changes, formatting, automatically numbered lists and figures yourself.

## Run individual steps

```text
python -m revisao conferir_manuscrito saida/manuscrito.docx saida/resultados.csv exemplo/sintese.txt exemplo/revista.toml
python -m revisao contar saida/manuscrito.docx
python -m revisao comparar exemplo/a.csv exemplo/b.csv saida/comparacao.csv
python -m revisao metanalise exemplo/voos.csv saida/voos/resultados.csv
python -m pytest -q
```

Change an interval in the Word table, save and close the file, then run only the first command. This template checker compares numbers by position and checks the embedded image against the saved PNG. The comparison command places two reviewers’ answers side by side and leaves decisions to the team.

## Scope and attribution

[The workflow](METODO.md) assigns writing, independent extraction, two simulated reviews and triage to separate sessions. People control access and make decisions. The prompts do not launch agents or enforce isolation. Check permissions and costs before using an AI service. Simulated reviews cannot replace peer review. An error in the source can survive every document check. Comparisons with R use invented data only.

Author and copyright holder: Fabricio Correia Lobascz.
Claude and Codex assisted with the method and code.

[MIT for code and CC BY 4.0 for texts](LICENSE). See [citation details](CITATION.cff) and [contribution and privacy guidance](CONTRIBUTING.md).
