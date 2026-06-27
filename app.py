import os
import time
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv
from openai import OpenAI

from examiner import grade_prompt
from levels import LEVELS
from runner import run_student_prompt

# Load environment variables from the project folder
load_dotenv(dotenv_path=Path(__file__).parent / ".env")

st.set_page_config(page_title="Prompt Doctor + Model Comparison", layout="wide")

# Shared OpenRouter client for the model comparison tool
api_key = os.getenv("OPENROUTER_API_KEY")
client = OpenAI(api_key=api_key, base_url="https://openrouter.ai/api/v1")

MODELS = [
    "deepseek/deepseek-r1",
    "google/gemma-4-31b-it:free",
    "nvidia/nemotron-3-super-120b-a12b:free",
    "nvidia/nemotron-nano-9b-v2:free",
]

PRICES = {
    "deepseek/deepseek-r1": {"in": 0.0, "out": 0.0},
    "google/gemma-4-31b-it:free": {"in": 0.0, "out": 0.0},
    "nvidia/nemotron-3-super-120b-a12b:free": {"in": 0.0, "out": 0.0},
    "nvidia/nemotron-nano-9b-v2:free": {"in": 0.0, "out": 0.0},
}

COLORS = {
    "deepseek/deepseek-r1": "#4F8EF7",
    "google/gemma-4-31b-it:free": "#34A853",
    "nvidia/nemotron-3-super-120b-a12b:free": "#76B900",
    "nvidia/nemotron-nano-9b-v2:free": "#FF6D00",
}

# Prompt Doctor state setup
if "current_level" not in st.session_state:
    st.session_state.current_level = 1
if "cleared_levels" not in st.session_state:
    st.session_state.cleared_levels = set()
if "student_prompt" not in st.session_state:
    st.session_state.student_prompt = ""
if "verdict" not in st.session_state:
    st.session_state.verdict = None
if "live_output" not in st.session_state:
    st.session_state.live_output = ""
if "domain" not in st.session_state:
    st.session_state.domain = "General"
if "judge_model" not in st.session_state:
    st.session_state.judge_model = "openai/gpt-4o"
if "grading_in_progress" not in st.session_state:
    st.session_state.grading_in_progress = False


def ask(question: str, model: str) -> dict:
    start = time.time()
    try:
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": question}],
            timeout=60,
        )
        latency = time.time() - start
        answer = response.choices[0].message.content
        in_tok = response.usage.prompt_tokens
        out_tok = response.usage.completion_tokens
        price = PRICES.get(model, {"in": 0.0, "out": 0.0})
        cost = (in_tok * price["in"] + out_tok * price["out"]) / 1_000_000
        return {
            "answer": answer,
            "latency": latency,
            "in_tok": in_tok,
            "out_tok": out_tok,
            "cost": cost,
            "error": None,
        }
    except Exception as e:
        return {
            "answer": None,
            "latency": time.time() - start,
            "in_tok": 0,
            "out_tok": 0,
            "cost": 0.0,
            "error": str(e),
        }


def get_api_key() -> str:
    key = os.getenv("OPENROUTER_API_KEY", "")
    if not key and "api_key_input" in st.session_state:
        key = st.session_state.api_key_input
    return key


def run_and_grade():
    api_key_value = get_api_key()
    level = st.session_state.current_level
    level_data = LEVELS[level]
    student_prompt = st.session_state.student_prompt.strip()

    if not student_prompt:
        st.session_state.verdict = {
            "level": level,
            "principles": [],
            "ran_ok": False,
            "verdict": "error",
            "error": "Write a prompt first!",
        }
        st.session_state.live_output = ""
        return

    st.session_state.grading_in_progress = True

    live_output = run_student_prompt(
        api_key=api_key_value,
        student_prompt=student_prompt,
        sample_input=level_data["sample_input"],
        model=st.session_state.judge_model,
    )
    st.session_state.live_output = live_output

    verdict = grade_prompt(
        api_key=api_key_value,
        level=level,
        principles=level_data["principles"],
        student_prompt=student_prompt,
        sample_input=level_data["sample_input"],
        live_output=live_output,
        judge_model=st.session_state.judge_model,
    )
    st.session_state.verdict = verdict

    if verdict.get("verdict") == "pass":
        st.session_state.cleared_levels.add(level)

    st.session_state.grading_in_progress = False


def advance_level():
    next_level = st.session_state.current_level + 1
    if next_level <= 5:
        st.session_state.current_level = next_level
        st.session_state.verdict = None
        st.session_state.live_output = ""
        st.session_state.student_prompt = st.session_state.get(f"saved_prompt_{next_level}", "")
        st.rerun()


def load_prompt_for_level():
    saved = st.session_state.get(f"saved_prompt_{st.session_state.current_level}", "")
    st.session_state.student_prompt = saved


st.title("🩺 Prompt Doctor + 🧪 Multi-Model Comparison")
st.caption("Practice prompt engineering and compare model outputs in one place.")

prompt_tab, compare_tab = st.tabs(["Prompt Doctor", "Multi-Model Comparison"])

with prompt_tab:
    st.markdown(
        "Write a prompt → the examiner grades it → you revise → you level up. "
        "The AI diagnoses — you write the cure."
    )

    with st.sidebar:
        st.header("🔑 Configuration")
        existing_key = os.getenv("OPENROUTER_API_KEY", "")
        if existing_key:
            st.success("✅ API key loaded from .env")
            st.session_state.api_key_input = existing_key
        else:
            st.text_input(
                "OpenRouter API Key",
                type="password",
                key="api_key_input",
                placeholder="sk-or-v1-...",
                help="Get yours at https://openrouter.ai/keys",
            )

        st.session_state.judge_model = st.selectbox(
            "Judge Model",
            options=[
                "openai/gpt-4o",
                "openai/gpt-4o-mini",
                "anthropic/claude-3.5-sonnet",
                "google/gemini-2.0-flash-001",
                "meta-llama/llama-3.2-3b-instruct:free",
                "mistralai/mistral-7b-instruct:free",
            ],
            index=4 if st.session_state.get("free_tier", False) else 0,
        )

        st.session_state.domain = st.text_input(
            "Your Domain (optional)",
            value=st.session_state.domain,
            help="Legal, healthcare, customer support, etc.",
        )

        st.divider()
        st.markdown("**Levels Cleared:**")
        for lvl in range(1, 6):
            if lvl in st.session_state.cleared_levels:
                st.markdown(f"✅ **Level {lvl}** — {LEVELS[lvl]['name']}")
            else:
                st.markdown(f"- Level {lvl}: {LEVELS[lvl]['name']}")

    left_col, right_col = st.columns([1, 1], gap="large")

    with left_col:
        current_level = st.session_state.current_level
        level_data = LEVELS[current_level]

        st.subheader(f"📋 Level {current_level}: {level_data['name']}")
        st.markdown(f"**{level_data['description']}**")
        st.markdown(f"*Technique: {level_data['technique']}*")

        col_progress_left, col_progress_right = st.columns([3, 1])
        with col_progress_left:
            st.caption(f"Pass criteria: {level_data['pass_criteria']}")
        with col_progress_right:
            if current_level in st.session_state.cleared_levels:
                st.success("✅ CLEARED")
            else:
                st.info("🔒 Not yet cleared")

        with st.expander("📏 Grading Principles", expanded=False):
            for i, principle in enumerate(level_data["principles"], 1):
                st.markdown(f"{i}. {principle}")

        with st.expander("📝 Sample Input", expanded=False):
            st.code(level_data["sample_input"], language="text")

        nav_cols = st.columns([1, 1, 1])
        with nav_cols[0]:
            if current_level > 1:
                if st.button("◀ Prev Level"):
                    st.session_state.current_level = current_level - 1
                    st.session_state.verdict = None
                    st.session_state.live_output = ""
                    st.session_state.student_prompt = st.session_state.get(
                        f"saved_prompt_{st.session_state.current_level}", ""
                    )
                    st.rerun()
        with nav_cols[2]:
            if current_level < 5 and current_level in st.session_state.cleared_levels:
                if st.button("Next Level ▶"):
                    advance_level()

        st.divider()
        st.markdown("### ✍️ Your Prompt")

        prompt_placeholder = (
            f"Write a Level {current_level} prompt for {st.session_state.domain or 'your domain'}...\n\n"
            f"Example: You are a [role]. Your task is to [instruction]."
        )

        st.session_state.student_prompt = st.text_area(
            label="Prompt Editor",
            value=st.session_state.student_prompt,
            placeholder=prompt_placeholder,
            height=250,
            label_visibility="collapsed",
            key=f"prompt_editor_{current_level}",
        )

        action_cols = st.columns([1, 1])
        with action_cols[0]:
            run_label = "⏳ Grading..." if st.session_state.grading_in_progress else "▶ Run & Grade"
            disabled = st.session_state.grading_in_progress or not get_api_key()
            if st.button(run_label, disabled=disabled, use_container_width=True):
                run_and_grade()
                st.rerun()

        with action_cols[1]:
            if st.button("Clear Prompt", use_container_width=True):
                st.session_state.student_prompt = ""
                st.session_state[f"saved_prompt_{current_level}"] = ""
                st.rerun()

    with right_col:
        st.subheader("🔍 Examiner Verdict")
        verdict = st.session_state.verdict

        if verdict is None:
            st.info(
                "📌 Write a prompt on the left, then click **Run & Grade**.\n\n"
                "The examiner will score your prompt against this level's principles."
            )
        elif verdict.get("verdict") == "error":
            st.error(f"⚠️ {verdict.get('error', 'Unknown error')}")
            if "raw" in verdict:
                with st.expander("Raw response", expanded=False):
                    st.code(verdict["raw"], language="text")
        else:
            if verdict.get("verdict") == "pass":
                st.success("🎉 **PASSED!** All principles satisfied.")
                st.balloons()
            else:
                st.warning("🔄 **REVISE** — some principles not yet satisfied.")

            st.markdown("#### Per-Principle Results")
            for p in verdict.get("principles", []):
                passed = p.get("pass", False)
                name = p.get("name", "Unknown principle")

                if passed:
                    st.markdown(f"✅ **{name}** — ✓ Pass")
                else:
                    weakness = p.get("weakness", "No specific weakness identified.")
                    question = p.get("question", "")
                    st.markdown(f"❌ **{name}** — ✗ Fail")
                    st.markdown(f"> 📎 *Weakness:* {weakness}")
                    if question:
                        st.markdown(f"> ❓ *Question:* {question}")

                st.divider()

        st.divider()
        st.subheader("📤 Live Output")

        if st.session_state.live_output:
            if st.session_state.live_output.startswith("ERROR:"):
                st.error(st.session_state.live_output)
            else:
                st.code(st.session_state.live_output, language="text")
        else:
            st.caption("Run your prompt to see the live output here.")

    st.divider()
    st.caption("Prompt Doctor — The AI diagnoses, you write the cure.")

with compare_tab:
    st.markdown("Ask one question — compare answers, speed, and cost across models.")

    st.markdown(
        """
        <style>
        .model-card {
            border: 1px solid #e0e0e0;
            border-radius: 12px;
            padding: 0;
            margin-bottom: 12px;
            overflow: hidden;
            box-shadow: 0 2px 8px rgba(0,0,0,0.07);
            background: #ffffff;
        }
        .card-header {
            padding: 12px 16px;
            color: #ffffff;
            font-weight: 700;
            font-size: 0.95rem;
            letter-spacing: 0.02em;
        }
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
        """,
        unsafe_allow_html=True,
    )

    question = st.text_area(
        "Your question",
        placeholder="e.g. What is the capital of France, and why is it historically significant?",
        height=90,
    )

    with st.expander("Models being compared"):
        for model_name in MODELS:
            color = COLORS.get(model_name, "#888")
            st.markdown(
                f'<span style="display:inline-block;width:10px;height:10px;border-radius:50%;background:{color};margin-right:8px;"></span>`{model_name}`',
                unsafe_allow_html=True,
            )

    run = st.button("Compare →", type="primary", disabled=not question.strip())

    if run and question.strip():
        st.divider()
        st.subheader(f"Results for: *{question.strip()}*")
        cols = st.columns(len(MODELS))

        for col, model_name in zip(cols, MODELS):
            with col:
                short_name = model_name.split("/")[-1]
                color = COLORS.get(model_name, "#555")

                with st.spinner(f"Asking {short_name}…"):
                    result = ask(question.strip(), model_name)

                if result["error"]:
                    st.markdown(
                        f"""
                        <div class="model-card">
                            <div class="card-header" style="background:{color};">{short_name}</div>
                            <div class="card-error">⚠ {result['error'][:280]}</div>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
                else:
                    st.markdown(
                        f"""
                        <div class="model-card">
                            <div class="card-header" style="background:{color};">{short_name}</div>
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
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
