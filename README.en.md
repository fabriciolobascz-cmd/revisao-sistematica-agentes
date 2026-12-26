# Systematic reviews with AI agents

[Português](README.md) · [Workflow in Portuguese](METODO.md) · [Beta status](ESTADO_BETA.md)

This local beta helps students and researchers check a manuscript without writing code. A fictional paper glider exercise calculates mean differences from a CSV, creates a DOCX and checks the saved file. The Nuvilha fold, outcomes and studies are all invented. Commands and templates are in Portuguese.

A writer corrects the draft. A separate checker retrieves each value from its source without seeing the expected answer. Two simulated reviewers read the same version in separate sessions. Triage sends verifiable corrections to the writer and questions of judgment to people. Record the decision rule, prior knowledge and round limit before opening the results. Stop when no major issue remains that AI can resolve or when the cap is reached. Keep previous decisions in force until a person documents a change.

Simulated reviewers cannot replace peer review. AI cannot ratify human decisions. The software checks agreement between the CSV and DOCX within a simple template. Both can contain the same error. The prompts do not enforce isolation or launch agents.

## Quick start

Use Python 3.11 or later. Open a terminal in the project folder. Run one line at a time. Installation downloads packages. The example then runs locally without R, an API key or an AI account.

### Windows PowerShell

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install ".[teste]"
.\.venv\Scripts\python.exe -m revisao exemplo
```

### macOS and Linux

```sh
python3 -m venv .venv
.venv/bin/python -m pip install ".[teste]"
.venv/bin/python -m revisao exemplo
```

Only Windows has been tested locally. Linux may require a separate `venv` package. For the next commands, replace `python` with the virtual environment interpreter above.

## Check a saved file

The example overwrites `saida/resultados.csv` and `saida/manuscrito.docx`. Change a number in the DOCX, save it, close it and run only the checker to see where the value differs.

```text
python -m revisao conferir_manuscrito saida/manuscrito.docx saida/resultados.csv exemplo/manuscrito.txt exemplo/revista.toml
python -m revisao contar saida/manuscrito.docx
python -m revisao comparar exemplo/a.csv exemplo/b.csv saida/comparacao.csv
python -m pytest -q
```

The checker returns 0 on success, 1 for findings and 2 for input errors. It matches numbers by paragraph and position, checks body and reference limits, and compares bracketed citation keys with the reference list. The word count excludes headings, citation keys, internal notes and references. It includes blue text. This rule may differ from a journal's count.

For a different analysis, export `chave,valor` as UTF-8 CSV. Use `{{key}}` fields in the plain paragraph template. Enter a decimal point in the CSV. The document uses a decimal comma. Blue `⟦text⟧` means a human step is presumed. Red `[[text]]` is an internal note. Both block final checks. Only report a human action as completed when there is evidence. Review the meaning of each statement yourself.

## Cost and privacy

The example uses local computing resources after setup. AI services may charge fees or consume a quota. Long documents, independent sessions, extra rounds and retries increase usage. Set a budget and check data permissions first. No service was tested here.

See [CONTRIBUTING.md](CONTRIBUTING.md) for the private term list and public scan. Keep private material out of version control and CI. Code uses MIT and written materials use CC BY 4.0. Attribution fields are pending.
