"""
Prompt Doctor
A prompt-grading arena where you write prompts and an AI examiner
grades them against escalating principles.
"""

import streamlit as st
import os
from dotenv import load_dotenv

from levels import LEVELS
from runner import run_student_prompt
from examiner import grade_prompt

# Load environment variables
load_dotenv()

# ─── Page Config ──────────────────────────────────────────────────────

st.set_page_config(
    page_title="Prompt Doctor",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─── Session State ───────────────────────────────────────────────────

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

# ─── Helpers ──────────────────────────────────────────────────────────

def get_api_key() -> str:
    """Get API key from env or session state."""
    key = os.getenv("OPENROUTER_API_KEY", "")
    if not key and "api_key_input" in st.session_state:
        key = st.session_state.api_key_input
    return key


def run_and_grade():
    """Run the student prompt and grade it with the examiner."""
    api_key = get_api_key()
    level = st.session_state.current_level
    level_data = LEVELS[level]
    student_prompt = st.session_state.student_prompt.strip()
    
    if not student_prompt:
        st.session_state.verdict = {
            "level": level,
            "principles": [],
            "ran_ok": False,
            "verdict": "error",
            "error": "Write a prompt first!"
        }
        st.session_state.live_output = ""
        return
    
    st.session_state.grading_in_progress = True
    
    # Step 1: Run the student prompt
    live_output = run_student_prompt(
        api_key=api_key,
        student_prompt=student_prompt,
        sample_input=level_data["sample_input"],
        model=st.session_state.judge_model
    )
    st.session_state.live_output = live_output
    
    # Step 2: Grade the prompt with the examiner
    verdict = grade_prompt(
        api_key=api_key,
        level=level,
        principles=level_data["principles"],
        student_prompt=student_prompt,
        sample_input=level_data["sample_input"],
        live_output=live_output,
        judge_model=st.session_state.judge_model
    )
    st.session_state.verdict = verdict
    
    # Check if passed
    if verdict.get("verdict") == "pass":
        st.session_state.cleared_levels.add(level)
    
    st.session_state.grading_in_progress = False


def advance_level():
    """Move to the next level if current is cleared."""
    next_level = st.session_state.current_level + 1
    if next_level <= 5:
        st.session_state.current_level = next_level
        st.session_state.verdict = None
        st.session_state.live_output = ""
        st.session_state.student_prompt = st.session_state.get(f"saved_prompt_{next_level}", "")
        st.rerun()


def load_prompt_for_level():
    """Load saved prompt when switching levels."""
    saved = st.session_state.get(f"saved_prompt_{st.session_state.current_level}", "")
    st.session_state.student_prompt = saved


# ─── HEADER ───────────────────────────────────────────────────────────

st.title("🩺 Prompt Doctor")
st.markdown(
    "Write a prompt → the examiner grades it → you revise → you level up. "
    "The AI *diagnoses* — you write the cure."
)

# ─── SIDEBAR: API Key ────────────────────────────────────────────────

with st.sidebar:
    st.header("🔑 Configuration")
    
    # API Key input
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
            help="Get yours at https://openrouter.ai/keys"
        )
    
    # Judge model selection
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
    
    # Domain selection
    st.session_state.domain = st.text_input(
        "Your Domain (optional)",
        value=st.session_state.domain,
        help="Legal, healthcare, customer support, etc."
    )
    
    st.divider()
    st.markdown("**Levels Cleared:**")
    for lvl in range(1, 6):
        if lvl in st.session_state.cleared_levels:
            st.markdown(f"✅ **Level {lvl}** — {LEVELS[lvl]['name']}")
        else:
            st.markdown(f"- Level {lvl}: {LEVELS[lvl]['name']}")

# ─── MAIN LAYOUT: Two Columns ─────────────────────────────────────────

left_col, right_col = st.columns([1, 1], gap="large")

# ═══════════════════════════════════════════════════════════════════════
# LEFT PANEL: Prompt Editor + Level Info
# ═══════════════════════════════════════════════════════════════════════

with left_col:
    current_level = st.session_state.current_level
    level_data = LEVELS[current_level]
    
    # Level header
    st.subheader(f"📋 Level {current_level}: {level_data['name']}")
    st.markdown(f"**{level_data['description']}**")
    st.markdown(f"*Technique: {level_data['technique']}*")
    
    # Level progress
    col_progress_left, col_progress_right = st.columns([3, 1])
    with col_progress_left:
        st.caption(f"Pass criteria: {level_data['pass_criteria']}")
    with col_progress_right:
        if current_level in st.session_state.cleared_levels:
            st.success("✅ CLEARED")
        else:
            st.info(f"🔒 Not yet cleared")
    
    # Principles for this level
    with st.expander("📏 Grading Principles", expanded=False):
        for i, principle in enumerate(level_data["principles"], 1):
            st.markdown(f"{i}. {principle}")
    
    # Sample input display
    with st.expander("📝 Sample Input", expanded=False):
        st.code(level_data["sample_input"], language="text")
    
    # Level navigation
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
    
    # Prompt editor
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
    
    # Action buttons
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

# ═══════════════════════════════════════════════════════════════════════
# RIGHT PANEL: Examiner Verdict + Live Output
# ═══════════════════════════════════════════════════════════════════════

with right_col:
    st.subheader("🔍 Examiner Verdict")
    
    verdict = st.session_state.verdict
    
    if verdict is None:
        # No verdict yet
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
        # Display verdict
        all_pass = verdict.get("verdict") == "pass"
        
        if all_pass:
            st.success("🎉 **PASSED!** All principles satisfied.")
            st.balloons()
        else:
            st.warning("🔄 **REVISE** — some principles not yet satisfied.")
        
        # Principles breakdown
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
    
    # Live output section
    st.divider()
    st.subheader("📤 Live Output")
    
    if st.session_state.live_output:
        if st.session_state.live_output.startswith("ERROR:"):
            st.error(st.session_state.live_output)
        else:
            st.code(st.session_state.live_output, language="text")
    else:
        st.caption("Run your prompt to see the live output here.")

# ─── FOOTER ───────────────────────────────────────────────────────────

st.divider()
st.caption(
    "Prompt Doctor — The AI diagnoses, you write the cure. "
    "Built for the GenAI & Agentic AI Engineering Workshop."
)