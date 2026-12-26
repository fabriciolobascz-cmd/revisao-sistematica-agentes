"""Frases inventadas. As corretas nunca podem gerar ERRO, com qualquer tipo de lista."""
import pytest
from docx import Document

from revisao.avulso import conferir_avulso

CORRETAS_PT = """
RR 1,0 (IC 95% 0,8 a 1,2).
RR 1,0 (IC 95% 1,0 a 1,0).
DM −1,0 (IC 95% −2,0 a 0,3).
DM - 3,1 (IC 95% - 4,0 a - 2,0).
DM –3,1 (IC 95% –4,0 a –2,0).
IC 95% 0,8-1,2.
RR 1,0, p = 0,03, IC 95% 0,8 a 1,2.
Risco de 1,0% (IC 95% 0,8 a 1,2).
Custo 1.234,5 (IC 95% 1.100,2 a 1.400,9).
A média foi 1.234 (IC 95% 980 a 1.400).
O peso médio foi 980 (IC 95% 900 a 1 100) gramas.
OR 1,234 (IC 95% 1,100 a 1,400).
A mortalidade foi 25% vs 30% (IC 95% −12 a 2).
A mortalidade caiu de 30% para 25% (IC 95% −8 a −2).
Houve redução de 25% (IC 95% 0,6 a 0,9).
O risco foi 25% menor (IC 95% 0,6 a 0,9).
A prevalência foi 25% (IC 95% 0,20 a 0,30).
A dose média foi 1,5 g (IC 95% 1.200 a 1.800 mg).
O efeito apareceu em 12 semanas (IC 95% 0,8 a 1,2).
Pacientes com DM 2 (IC 95% 8 a 12%).
RR 0,80 por 10 mmHg (IC 95% 0,7 a 0,9).
Os RR foram 1,5 e 2,0 (IC 95% 0,8 a 1,8 e 1,2 a 3,0).
O log RR foi 0,4 (IC 95% 1,1 a 2,0).
O NNT foi 10 (IC 95% −50 a 5).
A largura do IC de 95% foi 2,1 pontos.
O IC de 95%: 5, 3 pontos menor que o anterior.
A contagem foi 1500 (IC 95% 1,2 a 1,8 × 10³).
Escores 2–5 (IC 95% 3 a 4).
A FR 22 (12,5–20,0) estava alta.
O CI 2,5 a 1,8 L/min indicou piora.
Houve melhora em 1/3 (33,3%).
Houve melhora em 2/3 (66%).
Houve melhora em 1.234/2.000 (61,7%).
O preço caiu 10% (1/10).
Pressão 140/90 (12%) dos pacientes.
PA de 120/80, 5% acima.
O escore foi 7/10 (12%).
Dor 8/10 (25%) na chegada.
Acuidade de 20/40 (30%).
Proporção 1/3 (25%).
A coleta foi em 3 de 2024 (15%).
Eventos 0/0 (0%).
Mortalidade 20% (3/10 contra 5/10).
Em 5/10, 40% melhoraram.
Tabela 1/2 (continuação 50%).
A idade média (DP) foi 45 (12) anos.
Incluímos 20 homens (40).
Escala visual analógica (0–10) no desfecho.
Escala de dor [1–10] e qualidade de vida [0-100].
A pontuação cai no fim da escala (100-0).
A busca cobriu trinta anos (1990–2024).
Protocolo registrado em (2020-10-15).
O período (2015) teve menos casos.
A mediana foi 5 [IIQ 3–7].
A mediana foi 5 [3–7].
A dose foi 5 [3, 7] mg.
O intervalo [0, 1] é fechado.
Em Curitiba, 2024 foi atípico.
Em Janeiro (2024) começou a coleta.
O encontro (Curitiba, 2024) foi presencial.
Três etapas: (1) triagem, (2) leitura e (3) extração.
O rascunho do protocolo foi revisto.
TODO O GRUPO FOI AVALIADO.
O XXX Congresso ocorreu no Sul.
O questionário a preencher tinha dez itens.
O grupo None não existe.
A dose de 5/10 (40%) mg foi reduzida.
Solução de 1/1000 (5%).
Em 5/12 (20%) a coleta parou.
Vitamina B[12] e CO[2].
Idade ≥ 18 (exceto [65–80]).
Faixas etárias [18–29], [30–44].
A razão entre 3 e 5 (IC 95% 0,2 a 0,9) não mudou.
O tempo médio foi 2 semanas (IC 95% 12 a 16 dias).
Média 0,25 (IC 95% 20% a 30%).
O valor-p [0,03] foi obtido.
Os itens [1–27] foram seguidos.
Ver capítulo [4] e seção [12].
A sala [101] foi usada.
O código [A12] aparece na planilha.
Vide nota (3) da tabela.
Troca de plantão 12/36 (50%).
Obtivemos OR de 3,4 (IC 95% = 1,2–9,8).
Perda de 1 200 mL (IC 95% 1 100 a 1 300).
Área de 10 m² e volume de 10³ mL.
""".strip().splitlines()

CORRETAS_EN = """
RR 1.0 (P = 0.70; 95% CI 0.8 to 1.2).
HR 1.0 (n = 340; 95% CI 0.8 to 1.2).
RR 1.0 (99% CI 0.7 to 1.3).
Mean 1,234 (95% CI 1,100 to 1,400).
In week 12 (95% CI 0.8 to 1.2) the effect was smaller.
At study 3 (95% CI 0.8 to 1.2) we stopped.
We saw 3 or 5 (95% CI 0.8 to 1.2).
Mortality was 12% (95% CI 2 to 8 for the difference).
A 25% lower risk (95% CI 0.6 to 0.9).
Mean HR 110 (60.0–100.0) bpm.
RR 22 (12.5–20.0) breaths per minute.
MD 0.5 (95% CI -0.2 - 1.2).
None of the patients died.
The trial drafted a draft protocol for registration.
The median age was 45 (38 to 60) years.
Mean (SD) age was 45 (12) years.
Follow-up (12) months.
BP 140/90 (12%) at baseline.
Pain score 7/10 (12%).
Ratio 1/3 (25%).
About 30% (2/7) agreed.
Meta 2.0 [1.5, 2.5].
Scores ranged [1–5] across sites.
The Kyoto meeting (2019) set the plan.
In April, 2021 the search ended.
We used [insert size 300 bp] libraries.
Matrix [[1, 2], [3, 4]] was used.
Differences were 2 mg (95% CI, 1 to 3) and 4 mg (95% CI, 3 to 5), respectively.
OR 1.2 per 5 units (95% CI 1.1 to 1.3).
The effect was 30% (95% CI 1.1 to 1.5 on the ratio scale).
Improved in 40% (4/10 vs 6/10).
Grade 3/4 (15%) toxicity.
TBD is a tick-borne disease.
""".strip().splitlines()

F, I, P, C, R = "fora do intervalo", "invertido", "incompatível", "citação sem referência", "marca de rascunho"
ERRADAS = [
    # Português
    (F, "A diferença foi 1,5 (IC 95% 0,8 a 1,2)."),
    (F, "1,5 (IC 95% 0,8 a 1,2)"),
    (F, "1,5 mmol/L (IC 95% 0,8 a 1,2)"),
    (F, "A diferença foi de 1,5 mmol/L (IC 95% 0,8 a 1,2)."),
    (F, "DM −3,1 (IC 95%: −2,3 a 0,42)."),
    (F, "DM –3,1 (IC 95% –2,3 a 0,4)."),
    (F, "RR 1,5 (IC95% 0,8-1,2)."),
    (F, "RR 1,5; IC 95%: 0,8–1,2."),
    (F, "RR 1,5 (IC 95% de 0,8 a 1,2)."),
    (F, "RR 1,5 (IC 95% entre 0,8 e 1,2)."),
    (F, "RR 1,5 (IC 95%, 0,8; 1,2)."),
    (F, "RR 1,5, com intervalo de confiança de 95% de 0,8 a 1,2."),
    (F, "A proporção foi 25% (IC 95% 8% a 16%)."),
    (F, "RR 1,5 (p = 0,9; IC 95% 0,8 a 1,2)."),
    (F, "RR ajustado de 1,5 [IC 95% 0,8 a 1,2]."),
    (F, "A média foi 1.534,5 (IC 95% 1.100,2 a 1.400,9)."),
    (I, "IC 95% 1,2 a 0,8."),
    (I, "IC de 95% de 1,2 a 0,8."),
    (I, "DM −1 (IC 95% 0,3 a −2,0)."),
    (P, "Houve melhora em 3/10 (40%)."),
    (P, "3/10 (40%)"),
    (P, "Houve melhora em 40% (3/10)."),
    (P, "Houve melhora em 3 de 10 (40%)."),
    (P, "Houve melhora em 40% (3 de 10 pacientes)."),
    (P, "Houve 1.234/2.000 (81,7%)."),
    (P, "Os dois braços (3/10, 40%) diferiram."),
    (C, "Outro ensaio confirmou [9]."),
    (C, "Outros confirmaram [2–4]."),
    (R, "Resultado final [inserir valor]."),
    (R, "XXX pacientes."),
    (R, "[[rever]] texto."),
    (R, "Verificar a fonte depois???"),
    (R, "Texto provisório. TODO"),
    # Inglês
    (F, "RR 1.5 (95% CI 0.8 to 1.2)."),
    (F, "RR 1.5 (95% CI: 0.8–1.2)."),
    (F, "RR 1.5 (95% CI, 0.8, 1.2)."),
    (F, "RR = 1.5, 95% CI [0.8, 1.2]."),
    (F, "MD 1.5 mmol/L (95% CI 0.8 to 1.2)."),
    (F, "RR 1.5 with a 95% CI from 0.8 to 1.2."),
    (F, "The proportion was 25% (95% CI 8% to 16%)."),
    (F, "MD −3.1 (95% CI −2.3 to 0.4)."),
    (F, "RR 1.5 (P = 1.0; 95% CI 0.8 to 1.2)."),
    (F, "RR 1.5 (95% confidence interval, 0.8 to 1.2)."),
    (F, "RR 1.5 (95% CIs 0.8 to 1.2)."),
    (I, "95% CI 1.2 to 0.8."),
    (I, "MD 0 (95% CI 2.0 to −3.0)."),
    (P, "Improved in 3/10 (40%)."),
    (P, "Improved in 3 of 10 patients (40%)."),
    (P, "Improved in 40% (3/10)."),
    (C, "Another trial agreed [9]."),
    (R, "TODO: add value."),
    (R, "Value TBD."),
    (R, "[insert reference]"),
]
LISTAS = {
    "sem lista": (),
    "numeros": ("[1] Nuvilha A. Relato de voo. 2020.", "[2] Brumel B. Outro voo. 2021."),
    "siglas": ("[LUM] Relato de voo. 2020.", "[TRI] Outro voo. 2021."),
    "autores": ("NUVILHA, A. Relato de voo. 2020.", "BRUMEL, B. Outro voo. 2021."),
}


@pytest.fixture(scope="module")
def pasta(tmp_path_factory):
    pasta = tmp_path_factory.mktemp("frases")
    (pasta / "r.csv").write_text("chave;valor\nx;1,5\n", encoding="utf-8")
    return pasta


def achados(pasta, frase, lista):
    doc = Document()
    doc.add_paragraph(frase)
    if lista:
        citacoes = {"[1": "Sobre [1, 2].", "[L": "Sobre [LUM] [TRI].", "NU": "Sobre (Nuvilha, 2020; Brumel, 2021)."}
        doc.add_paragraph(citacoes[lista[0][:2]])
        doc.add_heading("Referências", 1)
        for linha in lista:
            doc.add_paragraph(linha)
    doc.save(pasta / "f.docx")
    return conferir_avulso(pasta / "f.docx", pasta / "r.csv")


@pytest.mark.parametrize("lista", LISTAS)
@pytest.mark.parametrize("frase", CORRETAS_PT + CORRETAS_EN)
def test_correta_sem_erro(pasta, frase, lista):
    erros, _ = achados(pasta, frase, LISTAS[lista])
    assert not erros


@pytest.mark.parametrize("esperado,frase", ERRADAS)
def test_errada_com_erro(pasta, esperado, frase):
    erros, _ = achados(pasta, frase, LISTAS["numeros"])
    assert len(erros) == 1 + (frase == "Outros confirmaram [2–4].")
    assert all(esperado in e for e in erros)


@pytest.mark.parametrize("frase,trecho", [
    ("RR 1,5 (0,8 a 1,2).", F), ("OR 4 [0.2, 1.0]", F), ("Risco de 1,5 (IC 95% 0,8 a 1,2).", F),
    ("O relato [9] mostrou isso.", C), ("O valor (completar) falta.", "possível marca"), ("Foram 2/3 (66%).", "truncada"),
    ("Sinal 140/90 (12%).", "não parece uma proporção"), ("RR 1,5 (IC 0,8 a 1,2)", F),
    ("O total chegou a 3/10, 40%.", P), ("Fontes [4-1].", "faixa [4-1]"),
])
def test_duvida_vira_aviso(pasta, frase, trecho):
    erros, avisos = achados(pasta, frase, LISTAS["numeros"])
    assert not erros
    assert any(trecho in a for a in avisos)
