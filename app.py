import streamlit as st
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import tempfile

# =====================================================
# CONFIGURAÇÃO DA PÁGINA
# =====================================================
st.set_page_config(
    page_title="Ajuste Renal UTI PRO",
    layout="centered"
)

st.title("💊 Ajuste Profissional de Antimicrobianos – UTI")

# =====================================================
# FUNÇÕES DE PESO
# =====================================================
def peso_ideal(altura, sexo):
    if sexo == "Masculino":
        return 50 + 0.9 * (altura - 152)
    else:
        return 45.5 + 0.9 * (altura - 152)


def peso_ajustado(peso_real, peso_ideal_calculado):
    return peso_ideal_calculado + 0.4 * (peso_real - peso_ideal_calculado)


# =====================================================
# FUNÇÃO RENAL (Cockcroft-Gault)
# =====================================================
def cockcroft_gault(idade, peso, creatinina, sexo):
    clcr = ((140 - idade) * peso) / (72 * creatinina)

    if sexo == "Feminino":
        clcr *= 0.85

    return clcr


# =====================================================
# VANCOMICINA – ESTIMATIVA SIMPLIFICADA DE AUC
# =====================================================
def auc_vanco(dose_total_dia, clcr):
    clearance = 0.75 * clcr

    if clearance > 0:
        return dose_total_dia / clearance
    else:
        return 0


# =====================================================
# CÁLCULO DAS DOSES
# =====================================================
def dose_antibiotico(nome, clcr, peso):

    if nome == "Meropenem":
        if clcr >= 50:
            return "1 g IV 8/8h"
        elif clcr >= 26:
            return "1 g IV 12/12h"
        else:
            return "500 mg IV 12/12h"

    elif nome == "Piperacilina-tazobactam":
        if clcr >= 60:
            return "4,5 g IV 6/6h"
        elif clcr >= 30:
            return "4,5 g IV 8/8h"
        else:
            return "2,25 g IV 8/8h"

    elif nome == "Vancomicina":
        dose = 15 * peso
        intervalo = "12/12h" if clcr >= 50 else "24/24h"

        doses_por_dia = 2 if intervalo == "12/12h" else 1
        auc = auc_vanco(dose * doses_por_dia, clcr)

        alerta = "⚠ AUC alta" if auc > 600 else ""

        return f"{dose:.0f} mg {intervalo} | AUC≈{auc:.0f} {alerta}"

    elif nome == "Amicacina":
        dose = 15 * peso
        return f"{dose:.0f} mg 24–48h conforme ClCr"

    else:
        return "Consultar protocolo"


# =====================================================
# GERAÇÃO DE PDF
# =====================================================
def gerar_pdf(texto):

    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    doc = SimpleDocTemplate(tmp.name)
    styles = getSampleStyleSheet()
    story = []

    for linha in texto.split("\n"):
        story.append(Paragraph(linha, styles["Normal"]))
        story.append(Spacer(1, 12))

    doc.build(story)

    return tmp.name


# =====================================================
# INTERFACE
# =====================================================
st.header("Dados do paciente")

idade = st.number_input("Idade", min_value=18, max_value=110, value=65)
peso = st.number_input("Peso (kg)", min_value=30.0, max_value=250.0, value=70.0)
altura = st.number_input("Altura (cm)", min_value=120.0, max_value=210.0, value=170.0)
creat = st.number_input("Creatinina (mg/dL)", min_value=0.1, max_value=15.0, value=1.2)

sexo = st.selectbox("Sexo", ["Masculino", "Feminino"])

atb = st.selectbox(
    "Antimicrobiano",
    [
        "Meropenem",
        "Piperacilina-tazobactam",
        "Vancomicina",
        "Amicacina",
    ],
)

# =====================================================
# BOTÃO DE CÁLCULO
# =====================================================
if st.button("Calcular ajuste"):

    p_ideal = peso_ideal(altura, sexo)

    if peso > 1.3 * p_ideal:
        p_usado = peso_ajustado(peso, p_ideal)
    else:
        p_usado = peso

    clcr = cockcroft_gault(idade, p_usado, creat, sexo)

    dose = dose_antibiotico(atb, clcr, p_usado)

    prescricao = f"""
AJUSTE RENAL DE ANTIMICROBIANO – UTI

Idade: {idade} anos
Peso utilizado: {p_usado:.1f} kg
ClCr estimado: {clcr:.1f} mL/min

Antimicrobiano: {atb}
Dose sugerida: {dose}

Confirmar conforme protocolo institucional.
"""

    st.success(dose)

    st.text_area("Prescrição pronta", prescricao, height=250)

    pdf_path = gerar_pdf(prescricao)

    with open(pdf_path, "rb") as f:
        st.download_button(
            "📄 Baixar PDF da prescrição",
            f,
            file_name="prescricao_uti.pdf"
        )