import sys
from pathlib import Path
import streamlit as st
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from telecom_vision.inference import load_model, predict_pil

st.set_page_config(page_title="Telecom Visual Inspection", layout="wide")
st.title("Telecom Site & Equipment Visual Inspection")
st.warning("Synthetic-pattern demo only. Not trained on real telecom photographs; do not use for safety, readiness or maintenance decisions.")

@st.cache_resource
def get_model():
    return load_model()

uploaded = st.file_uploader("Upload an authorized JPEG, PNG or WebP image", type=["jpg", "jpeg", "png", "webp"])
if uploaded is not None:
    image = Image.open(uploaded)
    st.image(image, caption="Uploaded image", use_container_width=True)
    try:
        result = predict_pil(image, get_model())
        st.metric("Synthetic pattern class", result["prediction"])
        st.metric("Model confidence", str(round(result["confidence"] * 100, 1)) + "%")
        st.json(result["probabilities"])
        st.info(result["decision_boundary"])
    except FileNotFoundError:
        st.error("Model weights are missing. Run scripts/train.py first.")
