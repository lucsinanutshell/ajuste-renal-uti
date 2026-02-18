import streamlit as st
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
import tempfile

# =========================
# CONFIGURAÇÃO DA PÁGINA
# =========================
st.set_page_config(page_title="Ajuste Renal UTI PRO", layout="centered")
st.title("💊 Ajuste Profissional de Antimicrobianos – UTI")
st.warning("Ferramenta educacional. Confirmar sempre conforme protocolo institucional.")

# =========================
# FUNÇÕES DE PESO
# =========================
def peso_ideal(altura, sexo):
    if sexo == "Masculino":
        return 50 + 0.9 * (altura - 152)
    return 45.5 + 0.9 * (altura - 152)


def peso_ajustado(peso, p_ideal):
    return p_ideal + 0.4 * (peso - p_ideal)


# =========================
# FUNÇÃO RENAL
# =========================
def cockcroft_gault(idade, peso, creat, sexo):
    if creat <= 0:
        return 0

    clcr = ((140 - idade) * peso) / (72 * creat)

    if sexo == "Feminino":
        clcr *= 0.85

    return max(clcr, 0)


# =========================
# AUC VANCOMICINA
# =========================
def auc_vanco(dose_total_dia, clcr):
    if clcr <= 0:
        return 0

    clearance = 0.75 * clcr
    return dose_total_dia / clearance


# =========================
# BASE DE DOSES
# =========================
def dose_antibiotico(nome, clcr, peso):

    # Beta-lactâmicos
    if nome == "Meropenem":
        if clcr >= 50:
            return "1 g IV 8/8h"
        elif clcr >= 26:
            return "1 g IV 12/12h"
        return "500 mg IV 12/12h"

    if nome == "Cefepime":
        if clcr >= 60:
            return "2 g IV 8/8h"
        elif clcr >= 30:
            return "2 g IV 12/12h"
        return "1 g IV 24/24h"

    if nome == "Ceftriaxone":
        return "2 g IV 24/24h (sem ajuste renal)"

    if nome == "Ampicilina-sulbactam":
        return "3 g IV 6/6h" if clcr >= 30 else "3 g IV 12/12h"

    if nome == "Piperacilina-tazobactam":
        if clcr >= 60:
            return "4,5 g IV 6/6h"
        elif clcr >= 30:
            return "4,5 g IV 8/8h"
        return "2,25 g IV 8/8h"

    if nome == "Oxacilina":
        return "2 g IV 4/4h (sem ajuste renal)"

    # Glicopeptídeos
    if nome == "Vancomicina":
        dose = 15 * peso
        intervalo = "12/12h" if clcr >= 50 else "24/24h"
        dose_total = dose * (2 if intervalo == "12/12h" else 1)
        auc = auc_vanco(dose_total, clcr)
        alerta = "⚠ AUC elevada" if auc > 600 else ""
        return f"{dose:.0f} mg {intervalo} | AUC≈{auc:.0f} {alerta}"

    if nome == "Teicoplanina":
        return "6 mg/kg IV 12/12h (3 doses) → 6 mg/kg 24/24h"

    if nome == "Linezolida":
        return "600 mg IV/VO 12/12h (sem ajuste renal)"

    # Aminoglicosídeos
    if nome == "Amicacina":
        dose = 15 * peso
        return f"{dose:.0f} mg IV 24–48h conforme ClCr"

    if nome == "Gentamicina":
        dose = 5 * peso
        return f"{dose:.0f} mg IV 24–48h conforme ClCr"

    # Polimixina
    if nome == "Polimixina B":
        return "Ataque 2,5 mg/kg → 1,5 mg/kg 12/12h"

    # Fluoroquinolonas
    if nome == "Ciprofloxacino":
        return "400 mg IV 12/12h" if clcr >= 30 else "400 mg IV 24/24h"

    if nome == "Levofloxacino":
        return "750 mg 24/24h" if clcr >= 50 else "750 mg ataque → 500 mg 48/48h"

    # Anaeróbios
    if nome == "Metronidazol":
        return "500 mg IV 8/8h (sem ajuste renal)"

    if nome == "Clindamicina":
        return "600 mg IV 8/8h (sem ajuste renal)"

    # VO
    if nome == "Bactrim":
        return "10–15 mg/kg/dia (TMP) dividido 12/12h"

    if nome == "Clavulin":
        return "1,2 g IV 8/8h" if clcr >= 30 else "1,2 g IV 12/12h"

    # Antifúngicos
    if nome == "Anfotericina B":
        return "0,7–1 mg/kg/dia IV"

    if nome == "Fluconazol":
        return "400 mg 24/24h" if clcr >= 50 else "200 mg 24/24h"

    if nome == "Micafungina":
        return "100 mg IV 24/24h (sem ajuste renal)"

    if nome == "Caspofungina":
        return "70 mg ataque → 50 mg/dia"

    # Outros
    if nome == "Daptomicina":
        return "6–10 mg/kg 24/24h (48/48h se ClCr <30)"

    if nome == "Tigeciclina":
        return "100 mg ataque → 50 mg 12/12h"

    if nome == "Colistina":
        return "Dose baseada em UI com ajuste renal rigoroso"

    if nome == "Ertapenem":
        return "1 g 24/24h" if clcr >= 30 else "500 mg 24/24h"

    if nome == "Imipenem":
        if clcr >= 60:
            return "500 mg 6/6h"
        elif clcr >= 30:
            return "500 mg 8/8h"
        return "250 mg 12/12h"

    return "Consultar protocolo institucional"


# =========================
# GERAR PDF
# =========================
def gerar_pdf(texto):
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".pdf")
    doc = SimpleDocTemplate(tmp.name)
    styles = getSampleStyleSheet()
    story = []

    for linha in texto.strip().split("\n"):
        story.append(Paragraph(linha, styles["Normal"]))
        story.append(Spacer(1, 10))

    doc.build(story)
    return tmp.name


# =========================
# INTERFACE
# =========================
st.header("Dados do paciente")

idade = st.number_input("Idade", min_value=18, max_value=110, value=65)
peso = st.number_input("Peso (kg)", min_value=30.0, max_value=250.0, value=70.0)
altura = st.number_input("Altura (cm)", min_value=120.0, max_value=210.0, value=170.0)
creat = st.number_input("Creatinina (mg/dL)", min_value=0.1, max_value=15.0, value=1.2)
sexo = st.selectbox("Sexo", ["Masculino", "Feminino"])

lista_atb = [
    "Meropenem","Polimixina B","Vancomicina","Linezolida","Ampicilina-sulbactam",
    "Clavulin","Bactrim","Ciprofloxacino","Levofloxacino","Metronidazol",
    "Teicoplanina","Oxacilina","Piperacilina-tazobactam","Cefepime","Amicacina",
    "Ceftriaxone","Clindamicina","Gentamicina","Anfotericina B","Fluconazol",
    "Micafungina","Caspofungina","Daptomicina","Tigeciclina","Colistina",
    "Ertapenem","Imipenem"
]

atb = st.selectbox("Antimicrobiano", lista_atb)

# =========================
# CÁLCULO
# =========================
if st.button("Calcular ajuste"):

    p_ideal = peso_ideal(altura, sexo)
    p_usado = peso_ajustado(peso, p_ideal) if peso > 1.3 * p_ideal else peso
    clcr = cockcroft_gault(idade, p_usado, creat, sexo)
    dose = dose_antibiotico(atb, clcr, p_usado)

    prescricao = f"""
AJUSTE RENAL DE ANTIMICROBIANO – UTI

Idade: {idade} anos
Peso utilizado: {p_usado:.1f} kg
ClCr estimado: {clcr:.1f} mL/min

Antimicrobiano: {atb}
Dose sugerida: {dose}

Confirmar conforme protocolo institucional e infectologia.
"""

    st.success(dose)
    st.text_area("Prescrição pronta para prontuário", prescricao.strip(), height=220)

    pdf_path = gerar_pdf(prescricao)

    with open(pdf_path, "rb") as f:
        st.download_button(
            "📄 Baixar PDF da prescrição",
            f,
            file_name="prescricao_uti.pdf",
            mime="application/pdf"
        )