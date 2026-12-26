"""Frases inventadas. As corretas nunca podem gerar ERRO, com qualquer tipo de lista."""
import pytest
from docx import Document

from revisao.avulso import conferir_avulso
from revisao.numeros import normalizar
from revisao.rascunho import marca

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

# Diferenças escritas com "a mais", "menor", "longer" e semelhantes.
COMPARADAS_CERTAS = """
Os planadores voaram 1,5 m a mais (IC 95% 0,8 a 2,2).
Os planadores voaram 1,5 m a menos (IC 95% −1,8 a −1,2).
Os planadores voaram 1,5 m a menos (IC 95% 1,2 a 1,8).
O risco foi 25% menor (IC 95% 0,6 a 0,9).
O risco foi 25% menor (IC 95% 10% a 40%).
O risco foi 1,5 vezes maior (IC 95% 1,1 a 2,0).
A chance foi 2 vezes maior (IC 95% 2,1 a 4,0).
A resposta foi 2 a 3 dias mais longa (IC 95% 1,1 a 1,9).
RR 1,2 para cada 10 anos a mais (IC 95% 1,1 a 1,3).
O risco dobrou com 5 anos a mais (IC 95% 1,1 a 3,0).
Voaram 5,0 m, 1,5 m a mais (IC 95% 4,1 a 5,9).
Voaram 1,5 m a mais que o controle (IC 95% 0,8 a 2,2).
Voaram 1,5 m a mais do que a média do grupo controle (IC 95% 4,1 a 5,9).
Ficou 2 dias a mais (RR 1,5; IC 95% 1,1 a 1,9).
Durou 2 dias a mais (p = 0,03; IC 95% 1,1 a 2,9).
Durou 1,5 dia a mais (IC 95% 12 a 48 horas).
Voaram 1,5 m a mais (IC 95% 80 a 220 cm).
Durou 2 dias a mais (IC 95% 1,1 a 1,9 para a razão).
Stay was 1.5 days shorter (95% CI -2.2 to -0.8).
Stay was 1.5 days longer (95% CI 0.8 to 2.2).
Risk was 20% lower (95% CI 0.7 to 0.9).
Risk was 3 times higher (95% CI 1.8 to 5.0).
Patients 10 years older (95% CI 1.1 to 1.4) had more events.
Scores were 3 points higher in the control group (95% CI 1 to 5).
OR 1.3 per 5 kg more (95% CI 1.1 to 1.5).
O log foi 0,4 maior (IC 95% 1,1 a 2,0).
O colesterol foi 12 mg/dL menor (IC 95% −20 a −4).
O grupo A foi 3 anos mais velho (IC 95% 0,5 a 5,5).
A pressão foi 4 mmHg menor (IC 95% −7 a −1).
A pressão caiu 4 mmHg a mais (IC 95% 1 a 7).
O custo foi 1.200 reais maior (IC 95% 800 a 1.600).
A dose foi 0,5 U/kg menor (IC 95% 0,2 a 0,8).
O peso foi 2,3 kg maior, com IC 95% de 1,1 a 3,5.
O tempo foi 1,5 h menor [IC 95%: −2,5; −0,5].
A sobrevida foi 2 meses mais longa (IC 99% −1 a 5).
A mortalidade foi 2 pontos percentuais menor (IC 95% −5 a 1).
Cada paciente ficou 1 dia a menos (IC 95% 0 a 2).
O escore foi 0,3 inferior (IC 95% −0,5 a −0,1).
O grupo foi 2 vezes menor (IC 95% 0,3 a 0,8).
Os homens foram 5 cm mais altos (IC 95% 3 a 7).
Cholesterol was 10 mg/dL lower (95% CI, -18 to -2).
Stay was reduced by 1.1 days more (95% CI 0.2 to 2.0).
Assembly was 3 hours faster (95% CI 1 to 5 hours).
Mean age was 4 years younger (95% CI 2 to 6).
The wide-wing group stayed 0.5 days less (95% CI -1.0 to 0.0).
Cost was 1,200 dollars higher (95% CI 800 to 1,600).
Mortality was 12% vs 15%, 3% lower (95% CI -8% to 2%).
Calcium was 0.2 mmol/L lower (95% CI 0.1 to 0.3 mmol/L).
A diferença foi 2 h, 3 h a menos (IC 95% 1 a 5).
""".strip().splitlines()

COMPARADAS_ERRADAS = """
Os planadores voaram 1,5 m a mais (IC 95% 0,8 a 1,2).
Os planadores voaram 1,5 m a menos (IC 95% −1,2 a −0,8).
Os planadores voaram 1,5 m a menos (IC 95% 0,8 a 1,2).
A internação foi 2 dias menor (IC 95% 0,5 a 1,5).
A internação durou 2 dias a mais, IC 95% 0,5 a 1,5.
O colesterol foi 12 mg/dL mais alto (IC 95% 2 a 8).
A montagem foi 1,5 hora mais rápida (IC 95%: 2 a 4).
Stay was 1.5 days longer (95% CI 0.8 to 1.2).
Gliders flew 1.5 m farther (95% CI 0.8 to 1.2).
Pain was 3 points lower (95% CI -2 to -1).
It lasted 2 hours less (95% CI 3 to 5).
O grupo A teve 1,5 ponto a mais (IC 95% 0,8 a 1,2).
A pressão foi 4 mmHg menor (IC 95% −3 a −1).
O peso foi 2,3 kg maior, com IC 95% de 3,1 a 4,5.
O tempo foi 1,5 h menor [IC 95%: −3,5; −2,5].
Os homens foram 5 cm mais altos (IC 95% 6 a 7).
Cholesterol was 10 mg/dL lower (95% CI, -8 to -2).
Mean age was 4 years younger (95% CI 5 to 6).
Calcium was 0.2 mmol/L lower (95% CI 0.3 to 0.5 mmol/L).
A sobrevida foi 2 meses mais longa (IC 95% 3 a 5).
""".strip().splitlines()

COMPARADAS_DUVIDA = """
Voaram 1,5 m a mais que o controle (IC 95% 0,8 a 1,2).
Scores were 3 points higher in the control group (95% CI 4 to 5).
O risco foi 25% menor (IC 95% 30% a 40%).
Eram 1,5 m a mais em média, 2,5 m a mais (IC 95% 0,8 a 1,2).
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
@pytest.mark.parametrize("frase", CORRETAS_PT + CORRETAS_EN + COMPARADAS_CERTAS)
def test_correta_sem_erro(pasta, frase, lista):
    erros, _ = achados(pasta, frase, LISTAS[lista])
    assert not erros


@pytest.mark.parametrize("esperado,frase", ERRADAS + [(F, f) for f in COMPARADAS_ERRADAS])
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

@pytest.mark.parametrize("frase", COMPARADAS_DUVIDA)
def test_diferenca_em_palavras_vira_aviso(pasta, frase):
    erros, avisos = achados(pasta, frase, LISTAS["numeros"])
    assert not erros
    assert any(F in a for a in avisos)


# XX como numeral romano ou cromossomo, como número que falta e em caso duvidoso.
XX_CERTO = """
No início do século XX surgiram os planadores.
Entre os séculos XIX e XX a técnica mudou.
Do século XX ao XXI houve avanço.
O XX Congresso Brasileiro ocorreu em 2015.
O XX encontro de dobradura foi remoto.
In the XX century paper was cheap.
Mulheres com cariótipo 46,XX foram incluídas.
Os cromossomos XX determinam o sexo feminino.
Indivíduos XX e XY foram comparados.
XX patients and XY patients were compared.
O capítulo XX trata do tema.
Ver anexo XX.
Li X.X. e Wang X.X. Papel. 2019.
A síndrome do triplo X foi excluída.
O tamanho XXL não foi usado.
A lei cita o inciso XX.
Volume XX, número 3.
O eixo X, Y e Z foi medido.
Gene FOXX2 e marcador XX2.
O estilo do século XX, copiado depois, voltou.
Os anos XX marcaram a dobradura.
Séc. XX: primeiras dobras.
O 1º volume saiu no fim do séc. XX.
Os genótipos XX, XY e X0 foram lidos.
The karyotype was 46,XX in all cases.
Papers from the XXI century.
Os séculos XVIII, XIX e XX foram analisados.
XX Jornada de Papel, Recife.
Artigos do final do século XX (n = 12).
We searched chapters XIX and XX.
""".strip().splitlines()

XX_FALTA = """
A taxa foi de XX%.
A taxa foi de XX % no grupo A.
Incluímos XX pacientes.
We included XX patients.
Foram XX estudos no total.
A amostra (n = XX) foi pequena.
A média foi X,X m.
A média foi XX,X m.
The mean was XX.X m.
O valor foi 0,XX.
RR 1,5 (IC 95% XX a XX).
RR 1.5 (95% CI: XX to XX).
A média foi XX ± XX.
Idade XX (XX) anos.
O seguimento durou XX dias.
Voaram XX m a mais.
No século XX, XX pacientes voaram.
Dos participantes, XX (XX%) desistiram.
Foram excluídos XX artigos.
The search found XX studies.
A diferença foi 1,XX m.
O IC 95% XX,X a XX,X foi largo.
Mean time was XX ± XX s.
Peso de XX kg na decolagem.
Houve XX eventos no grupo B.
""".strip().splitlines()

XX_DUVIDA = """
O vento foi medido em XX pistas.
Tabela XX traz os dados.
XX
Os dados de XX foram perdidos.
Foram usadas XX folhas de papel.
We tested XX gliders.
O total foi XX.
Conforme XX, 2020.
Os autores usaram XX modelos.
O valor de p foi XX.
Between XX and 30 gliders flew.
Coleta entre XX e março.
""".strip().splitlines()


@pytest.mark.parametrize("esperado,frase", [
    (e, f) for e, frases in ((None, XX_CERTO), (True, XX_FALTA), (False, XX_DUVIDA)) for f in frases])
def test_xx(esperado, frase):
    assert marca(normalizar(frase))[0] is esperado


def test_xx_no_documento(pasta):
    erros, _ = achados(pasta, "A taxa foi de XX%.", LISTAS["numeros"])
    assert len(erros) == 1 and R in erros[0]
    erros, avisos = achados(pasta, "O vento foi medido em XX pistas.", LISTAS["numeros"])
    assert not erros and any("possível marca" in a for a in avisos)
