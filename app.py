import io
import json
import os

import streamlit as st
from google import genai
from google.genai import types
from PIL import Image

MODELO_IMAGEM = "gemini-3.1-flash-image"
# Modelo de texto/visão usado para analisar o rosto (se der erro de modelo, me avise)
MODELO_TEXTO = "gemini-3.1-flash-lite"


def cabelo(x):
    return "change the hairstyle to " + x


def barba(x):
    return "change the facial hair to " + x


CORTES = {
    "Degradês": {
        "Degradê baixo (low fade)": cabelo("a low fade with short textured hair on top"),
        "Degradê médio (mid fade)": cabelo("a mid fade with short textured hair on top"),
        "Degradê alto (high fade)": cabelo("a high fade with short textured hair on top"),
        "Degradê na zero (skin fade)": cabelo("a skin fade down to the skin with short hair on top"),
        "Taper fade": cabelo("a subtle taper fade with natural length on top"),
        "Drop fade": cabelo("a drop fade that curves behind the ear"),
        "Burst fade": cabelo("a burst fade around the ear with longer hair at the back"),
        "Degradê com risquinho": cabelo("a fade with a sharp line-up and a hard part shaved into the side"),
    },
    "Clássicos e sociais": {
        "Social com risca": cabelo("a classic side-parted business haircut, neat and short"),
        "Pompadour": cabelo("a pompadour with volume on top and short sides"),
        "Slick back": cabelo("a slicked-back style with shiny gel"),
        "Topete (quiff)": cabelo("a textured quiff with short sides"),
        "Ivy League": cabelo("an ivy league haircut, short and neatly side-parted"),
        "Crew cut": cabelo("a crew cut, short on the sides and slightly longer on top"),
        "César (caesar)": cabelo("a caesar cut with a short horizontal fringe"),
        "French crop": cabelo("a french crop with a short textured fringe and faded sides"),
        "Comb over": cabelo("a comb over with a defined part and faded sides"),
    },
    "Curtos e raspados": {
        "Máquina zero (buzz cut)": cabelo("a very short buzz cut"),
        "Corte militar": cabelo("a short military-style haircut"),
        "Careca (raspado)": cabelo("a completely shaved bald head"),
        "Moicano (mohawk)": cabelo("a mohawk with shaved sides"),
        "Moicano discreto (faux hawk)": cabelo("a faux hawk with a spiked center and faded sides"),
        "Undercut": cabelo("an undercut with longer hair on top and shaved sides"),
    },
    "Modernos": {
        "Textured crop": cabelo("a textured crop with a short messy fringe"),
        "Franja bagunçada": cabelo("a messy fringe with medium-length hair"),
        "Cortininha (curtains)": cabelo("a middle-parted curtains hairstyle"),
        "Mullet": cabelo("a classic mullet, short on top and long at the back"),
        "Mullet moderno": cabelo("a modern textured mullet with faded sides"),
        "Coque samurai (man bun)": cabelo("a man bun with shaved or faded sides"),
    },
    "Cacheados e crespos": {
        "Cacheado com degradê": cabelo("defined curls on top with a fade on the sides"),
        "Cacheado médio": cabelo("natural medium-length curly hair"),
        "Black power": cabelo("a rounded natural afro"),
        "Twist (esponja)": cabelo("short coil twists on top with faded sides"),
        "Dreadlocks": cabelo("dreadlocks"),
        "Tranças (cornrows)": cabelo("neat cornrow braids"),
        "Waves (ondas)": cabelo("a short 360 waves haircut"),
    },
    "Longos": {
        "Até o ombro": cabelo("natural shoulder-length hair"),
        "Longo ondulado": cabelo("long wavy hair"),
        "Longo penteado para trás": cabelo("long hair slicked back"),
        "Longo liso": cabelo("long straight hair"),
    },
    "Barba": {
        "Barba cheia": barba("a full, well-groomed beard"),
        "Barba curta desenhada": barba("a short, neatly shaped and lined-up beard"),
        "Barba por fazer (stubble)": barba("light stubble"),
        "Cavanhaque": barba("a goatee"),
        "Van Dyke": barba("a van dyke style beard with a mustache"),
        "Só bigode": barba("only a mustache, with no beard"),
        "Barba zerada (sem barba)": barba("a clean shaved face with no facial hair"),
    },
}

# Todos os cortes em uma lista só, e só os de cabelo (para as sugestões)
TODOS = {nome: instrucao for itens in CORTES.values() for nome, instrucao in itens.items()}
NOMES_CABELO = [n for cat, itens in CORTES.items() if cat != "Barba" for n in itens]

st.set_page_config(page_title="Provador de Cortes", page_icon="💈")
st.title("💈 Provador de cortes de cabelo")
st.write("Envie uma selfie de frente, peça sugestões ou escolha um corte.")

if not st.user.is_logged_in:
    st.info("Entre com sua conta Google para usar o app.")
    if st.button("Entrar com Google", key="entrar"):
        st.login()
    st.stop()

email = (st.user.email or "").lower()
autorizados = [
    e.strip().lower()
    for e in os.environ.get("EMAILS_AUTORIZADOS", "").split(",")
    if e.strip()
]
if email not in autorizados:
    st.error(f"O e-mail {email} ainda não tem acesso. Peça a liberação ao responsável.")
    if st.button("Sair", key="sair1"):
        st.logout()
    st.stop()

st.caption(f"Conectado como {email}")
if st.button("Sair", key="sair2"):
    st.logout()

api_key = os.environ.get("GEMINI_API_KEY")
if not api_key:
    st.error("Chave não encontrada. Defina a variável de ambiente GEMINI_API_KEY.")
    st.stop()
client = genai.Client(api_key=api_key)


def sugerir(imagem):
    prompt = (
        "Você é um barbeiro experiente. Olhe a foto e identifique o formato do rosto "
        "(oval, redondo, quadrado, retangular, coração ou diamante) e o tipo de cabelo "
        "(liso, ondulado, cacheado ou crespo). Escolha exatamente 3 cortes desta lista "
        "que combinem melhor com essa pessoa: " + "; ".join(NOMES_CABELO) + ". "
        'Responda SOMENTE em JSON no formato: {"formato": "...", "cabelo": "...", '
        '"cortes": [{"nome": "...", "motivo": "..."}]}. '
        "Use os nomes exatamente como estão na lista e escreva em português."
    )
    resposta = client.models.generate_content(
        model=MODELO_TEXTO,
        contents=[imagem, prompt],
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    texto = resposta.text.replace("```json", "").replace("```", "").strip()
    return json.loads(texto)


def gerar(imagem, nome, instrucao):
    prompt = (
        f"Edit this photo: {instrucao}. Change ONLY that. "
        "Keep the person's face, facial features, skin tone, clothing "
        "and background exactly the same. Photorealistic result."
    )
    with st.spinner("Gerando... pode levar alguns segundos"):
        try:
            resposta = client.models.generate_content(
                model=MODELO_IMAGEM,
                contents=[imagem, prompt],
            )
            achou = False
            for parte in resposta.parts:
                if parte.inline_data is not None:
                    resultado = Image.open(io.BytesIO(parte.inline_data.data))
                    st.image(resultado, caption=f"Com {nome}", width=300)
                    achou = True
            if not achou:
                st.warning("A IA não devolveu imagem. Tente outra foto ou outro corte.")
        except Exception as erro:
            st.error(f"Erro ao gerar a imagem: {erro}")


foto = st.file_uploader("Selfie de frente, com boa luz", type=["jpg", "jpeg", "png"])
imagem = None
if foto:
    imagem = Image.open(foto).convert("RGB")
    st.image(imagem, caption="Foto original", width=300)
    # Se trocou de foto, apaga as sugestões da foto anterior
    if st.session_state.get("foto_nome") != foto.name:
        st.session_state["foto_nome"] = foto.name
        st.session_state["sug"] = None

consentimento = st.checkbox(
    "O cliente autorizou o uso da foto para gerar a simulação."
)
pronto = imagem is not None and consentimento

# ---------- Sugestão automática ----------
st.subheader("✨ Sugestão automática")
if st.button("Sugerir cortes para este rosto", disabled=not pronto):
    with st.spinner("Analisando o rosto..."):
        try:
            st.session_state["sug"] = sugerir(imagem)
        except Exception as erro:
            st.session_state["sug"] = None
            st.error(f"Não consegui analisar a foto: {erro}")

sug = st.session_state.get("sug")
if sug and imagem is not None:
    st.success(f"Rosto: {sug.get('formato', '?')} | Cabelo: {sug.get('cabelo', '?')}")
    for i, item in enumerate(sug.get("cortes", [])):
        nome = item.get("nome", "")
        if nome in TODOS:
            st.write(f"**{nome}**: {item.get('motivo', '')}")
            if st.button(f"Simular {nome}", key=f"sim{i}", disabled=not pronto):
                gerar(imagem, nome, TODOS[nome])

# ---------- Escolha manual ----------
st.subheader("💈 Escolher manualmente")
categoria = st.selectbox("Categoria", list(CORTES.keys()))
corte = st.selectbox("Corte", list(CORTES[categoria].keys()))
outro = st.text_input(
    "Ou descreva outro corte (opcional)",
    placeholder="ex: platinado, curto nas laterais e longo em cima",
)

if outro.strip():
    instrucao = "apply this change: " + outro.strip()
    nome_escolhido = "corte personalizado"
else:
    instrucao = CORTES[categoria][corte]
    nome_escolhido = corte

if st.button("Ver como fica", disabled=not pronto):
    gerar(imagem, nome_escolhido, instrucao)