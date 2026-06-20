import os
import time
from pathlib import Path
from dotenv import load_dotenv
from openai import OpenAI
import streamlit as st

# ── Setup ──────────────────────────────────────────────────────────────────
load_dotenv(dotenv_path=Path(__file__).parent / ".env")
api_key = os.getenv("OPENROUTER_API_KEY")

client = OpenAI(api_key=api_key, base_url="https://openrouter.ai/api/v1")

MODELS = [
    "deepseek/deepseek-r1",
    "google/gemma-4-31b-it:free",
    "nvidia/nemotron-3-super-120b-a12b:free",
    "nvidia/nemotron-nano-9b-v2:free",
]

PRICES = {
    "deepseek/deepseek-r1":                   {"in": 0.0, "out": 0.0},
    "google/gemma-4-31b-it:free":             {"in": 0.0, "out": 0.0},
    "nvidia/nemotron-3-super-120b-a12b:free": {"in": 0.0, "out": 0.0},
    "nvidia/nemotron-nano-9b-v2:free":        {"in": 0.0, "out": 0.0},
}

# Accent colour per model (used in the card header strip)
COLORS = {
    "deepseek/deepseek-r1":                   "#4F8EF7",
    "google/gemma-4-31b-it:free":             "#34A853",
    "nvidia/nemotron-3-super-120b-a12b:free": "#76B900",
    "nvidia/nemotron-nano-9b-v2:free":        "#FF6D00",
}


def ask(question, model):
    start = time.time()
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": question}],
            timeout=60,
        )
        latency = time.time() - start
        answer  = response.choices[0].message.content
        in_tok  = response.usage.prompt_tokens
        out_tok = response.usage.completion_tokens
        price   = PRICES.get(model, {"in": 0.0, "out": 0.0})
        cost    = (in_tok * price["in"] + out_tok * price["out"]) / 1_000_000
        return {"answer": answer, "latency": latency,
                "in_tok": in_tok, "out_tok": out_tok, "cost": cost, "error": None}
    except Exception as e:
        return {"answer": None, "latency": time.time() - start,
                "in_tok": 0, "out_tok": 0, "cost": 0.0, "error": str(e)}


# ── Page config ────────────────────────────────────────────────────────────
st.set_page_config(page_title="Multi-Model Comparison", layout="wide")

st.markdown("""
<style>
/* Card wrapper */
.model-card {
    border: 1px solid #e0e0e0;
    border-radius: 12px;
    padding: 0;
    margin-bottom: 12px;
    overflow: hidden;
    box-shadow: 0 2px 8px rgba(0,0,0,0.07);
    background: #ffffff;
}
/* Coloured header strip */
.card-header {
    padding: 12px 16px;
    color: #ffffff;
    font-weight: 700;
    font-size: 0.95rem;
    letter-spacing: 0.02em;
}
/* Stats bar */
.card-stats {
    display: flex;
    gap: 0;
    border-bottom: 1px solid #e0e0e0;
    background: #f8f9fa;
}
.stat {
    flex: 1;
    padding: 10px 14px;
    border-right: 1px solid #e0e0e0;
    text-align: center;
}
.stat:last-child { border-right: none; }
.stat-label {
    font-size: 0.7rem;
    color: #888;
    text-transform: uppercase;
    letter-spacing: 0.05em;
}
.stat-value {
    font-size: 1rem;
    font-weight: 700;
    color: #222;
    margin-top: 2px;
}
/* Answer body */
.card-body {
    padding: 16px;
    font-size: 0.88rem;
    line-height: 1.65;
    color: #333;
    max-height: 420px;
    overflow-y: auto;
}
.card-error {
    padding: 16px;
    color: #c0392b;
    font-size: 0.85rem;
}
</style>
""", unsafe_allow_html=True)

st.title("Multi-Model Comparison Tool")
st.caption("Ask one question — compare answers, speed, and cost across models.")

# ── Before state: question input ───────────────────────────────────────────
question = st.text_area(
    "Your question",
    placeholder="e.g. What is the capital of France, and why is it historically significant?",
    height=90,
)

with st.expander("Models being compared"):
    for m in MODELS:
        color = COLORS.get(m, "#888")
        st.markdown(
            f'<span style="display:inline-block;width:10px;height:10px;'
            f'border-radius:50%;background:{color};margin-right:8px;"></span>'
            f'`{m}`',
            unsafe_allow_html=True,
        )

run = st.button("Compare →", type="primary", disabled=not question.strip())

# ── After state: results in cards ─────────────────────────────────────────
if run and question.strip():
    st.divider()
    st.subheader(f"Results for: *{question.strip()}*")

    cols = st.columns(len(MODELS))

    for col, model in zip(cols, MODELS):
        with col:
            short  = model.split("/")[-1]
            color  = COLORS.get(model, "#555")

            with st.spinner(f"Asking {short}…"):
                result = ask(question.strip(), model)

            if result["error"]:
                st.markdown(f"""
                <div class="model-card">
                    <div class="card-header" style="background:{color};">{short}</div>
                    <div class="card-error">⚠ {result['error'][:280]}</div>
                </div>""", unsafe_allow_html=True)
            else:
                st.markdown(f"""
                <div class="model-card">
                    <div class="card-header" style="background:{color};">{short}</div>
                    <div class="card-stats">
                        <div class="stat">
                            <div class="stat-label">⏱ Latency</div>
                            <div class="stat-value">{result['latency']:.1f}s</div>
                        </div>
                        <div class="stat">
                            <div class="stat-label">🔢 Tokens</div>
                            <div class="stat-value">{result['in_tok']}+{result['out_tok']}</div>
                        </div>
                        <div class="stat">
                            <div class="stat-label">💰 Cost</div>
                            <div class="stat-value">${result['cost']:.4f}</div>
                        </div>
                    </div>
                    <div class="card-body">{result['answer'].replace('<','&lt;').replace('>','&gt;').replace(chr(10),'<br>')}</div>
                </div>""", unsafe_allow_html=True)
