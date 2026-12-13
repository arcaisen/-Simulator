import json
import os
from datetime import datetime
import streamlit as st
from ai_service import generate_followup, evaluate_answer, transcribe_audio

st.set_page_config(page_title="PrepRoom - AI Interview Trainer", page_icon="🎙️", layout="wide")

HISTORY_DIR = "historial"
os.makedirs(HISTORY_DIR, exist_ok=True)


def save_session(data: dict) -> str:
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    path = os.path.join(HISTORY_DIR, f"session_{ts}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return path


def list_sessions() -> list[str]:
    return sorted(
        [f for f in os.listdir(HISTORY_DIR) if f.endswith(".json")],
        reverse=True,
    )


def load_session(filename: str) -> dict:
    with open(os.path.join(HISTORY_DIR, filename), "r", encoding="utf-8") as f:
        return json.load(f)


SCENARIOS_BY_TRACK = {
    "University & Admissions": [
        "University Technology Club",
        "Undergraduate Admissions",
        "Scholarship & Research Fellowship",
    ],
    "White-Collar & Office": [
        "Software & Product Engineering",
        "Business, Finance & Operations",
        "Healthcare & Patient Administration",
    ],
    "Blue-Collar & Trades": [
        "Electrician & HVAC Technician",
        "Automotive & Diesel Mechanic",
        "Warehouse & Logistics Lead",
        "Culinary & Hospitality Shift Lead",
    ],
    "Custom Scenario": [],
}

LANGUAGES = ["English", "中文 (Chinese)"]
DIFFICULTIES = ["Warm-Up (Guided)", "Standard (Realistic)", "Rigorous (Panel)"]

if "session_started" not in st.session_state:
    st.session_state.session_started = False
if "comparison" not in st.session_state:
    st.session_state.comparison = None
if "audio_clips" not in st.session_state:
    st.session_state.audio_clips = {}

# ---------------------------------------------------------
# 1. INITIAL SETUP INTERFACE & SAVED HISTORY LOADER
# ---------------------------------------------------------
if not st.session_state.session_started:
    st.title("Configure Your Interview Practice Environment")
    st.caption("Enter a name, select a scenario, choose English or Chinese, and set difficulty.")

    col_setup, col_hist = st.columns([2, 1])

    with col_setup:
        candidate_name = st.text_input("Candidate Name (use a sample name for demos)", value="Alex Chen")
        track = st.selectbox("Interview Track", list(SCENARIOS_BY_TRACK.keys()))
        if track == "Custom Scenario":
            scenario = st.text_input("Custom Role or Program", value="Automotive & Diesel Mechanic")
        else:
            scenario = st.selectbox("Scenario", SCENARIOS_BY_TRACK[track])

        objective = st.text_input(
            "Practice Objective / Context",
            value="Practice answering with concrete facts and clear structure",
        )

        c1, c2 = st.columns(2)
        with c1:
            language = st.selectbox("Interview Language", LANGUAGES)
        with c2:
            difficulty = st.select_slider("Difficulty", options=DIFFICULTIES, value="Standard (Realistic)")

        context = (
            f"Scenario: {scenario} | Candidate: {candidate_name} | Objective: {objective} | "
            f"Language: {language} | Difficulty: {difficulty}. "
            f"Respond strictly in {language}. Quote fragments of the user's answer when evaluating."
        )

        if st.button("Enter Interview Room", type="primary", use_container_width=True):
            if not candidate_name.strip() or not scenario.strip():
                st.warning("Please enter a candidate name and scenario before starting.")
            else:
                greeting = (
                    f"你好 {candidate_name.strip()}，欢迎参加 {scenario} 的模拟面试。首先请谈谈你为什么对这个机会感兴趣，以及你有哪些相关经历？"
                    if language.startswith("中文")
                    else f"Hello {candidate_name.strip()}, welcome to your {scenario} interview. To start, what draws you to this opportunity and what relevant experience do you bring?"
                )
                st.session_state.config = {
                    "name": candidate_name.strip(),
                    "scenario": scenario,
                    "objective": objective,
                    "language": language,
                    "difficulty": difficulty,
                    "context": context,
                }
                st.session_state.messages = [{"role": "assistant", "content": greeting}]
                st.session_state.comparison = None
                st.session_state.audio_clips = {}
                st.session_state.session_started = True
                st.rerun()

    with col_hist:
        st.subheader("Saved History")
        files = list_sessions()
        if files:
            selected_file = st.selectbox("Select a saved session", files)
            if st.button("Load Session", use_container_width=True):
                try:
                    data = load_session(selected_file)
                    if "config" not in data or "messages" not in data:
                        raise ValueError("Incompatible JSON format (delete old test files if needed).")
                    st.session_state.config = data["config"]
                    st.session_state.messages = data["messages"]
                    st.session_state.comparison = data.get("comparison")
                    st.session_state.audio_clips = {}
                    st.session_state.session_started = True
                    st.rerun()
                except Exception as err:
                    st.error(f"Could not load session: {err}")
        else:
            st.info("No saved JSON sessions in historial/ yet.")
    st.stop()


# ---------------------------------------------------------
# HELPER: SUBMIT ANSWER (FROM TEXT OR VOICE TRANSCRIPT)
# ---------------------------------------------------------
def submit_answer(answer_text: str, audio_bytes: bytes | None = None):
    if not answer_text.strip():
        st.warning("Empty answers are not allowed—your conversation progress is preserved.")
        return

    msg_index = len(st.session_state.messages)
    st.session_state.messages.append({"role": "user", "content": answer_text})
    if audio_bytes is not None:
        st.session_state.audio_clips[msg_index] = audio_bytes

    with st.spinner("Thinking of a follow-up..."):
        ok, ai_reply = generate_followup(st.session_state.messages, cfg["context"])

    if ok:
        st.session_state.messages.append({"role": "assistant", "content": ai_reply})
        st.rerun()
    else:
        # Remove unanswered prompt so history stays valid, while keeping all prior progress
        st.session_state.messages.pop()
        st.session_state.audio_clips.pop(msg_index, None)
        st.error(f"{ai_reply} (Your previous progress has been preserved.)")


# ---------------------------------------------------------
# 2. ACTIVE INTERVIEW ROOM + VOICE + COMPARISON + ERRORS
# ---------------------------------------------------------
cfg = st.session_state.config
st.title(f"Interview Room — {cfg['scenario']}")
st.caption(f"{cfg['name']} · {cfg['language']} · {cfg['difficulty']}")

b1, b2, b3, b4 = st.columns(4)
with b1:
    if st.button("Edit Setup"):
        st.session_state.session_started = False
        st.rerun()
with b2:
    if st.button("Restart Chat"):
        st.session_state.messages = st.session_state.messages[:1]
        st.session_state.comparison = None
        st.session_state.audio_clips = {}
        st.rerun()
with b3:
    eval_clicked = st.button("Evaluate Last Answer")
with b4:
    if st.button("Save Session (JSON)"):
        saved_path = save_session({
            "config": cfg,
            "messages": st.session_state.messages,
            "comparison": st.session_state.comparison,
        })
        st.success(f"Saved to {saved_path}")

# Display chat messages + any recorded voice playback
for idx, msg in enumerate(st.session_state.messages):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if idx in st.session_state.audio_clips:
            st.audio(st.session_state.audio_clips[idx], format="audio/wav")

# Evaluate last answer
if eval_clicked:
    last_user, prev_question = None, None
    for i in range(len(st.session_state.messages) - 1, -1, -1):
        if st.session_state.messages[i]["role"] == "user":
            last_user = st.session_state.messages[i]["content"]
            if i > 0 and st.session_state.messages[i - 1]["role"] == "assistant":
                prev_question = st.session_state.messages[i - 1]["content"]
            break

    if not last_user or not prev_question:
        st.warning("Answer at least one question before evaluating.")
    else:
        with st.spinner("Evaluating with evidence..."):
            ok, feedback = evaluate_answer(prev_question, last_user, cfg["context"])
        if ok:
            st.session_state.comparison = {
                "question": prev_question,
                "answer1": last_user,
                "feedback1": feedback,
                "answer2": None,
                "feedback2": None,
            }
        else:
            st.error(f"{feedback} (Your progress has been preserved.)")

# Retry & Side-by-Side Comparison
if st.session_state.comparison:
    comp = st.session_state.comparison
    st.divider()
    st.subheader("Evidence-Based Feedback & Side-by-Side Comparison")
    st.caption(f"Question: {comp['question']}")

    if comp["answer2"] is None:
        st.info(comp["feedback1"])
        retry_text = st.text_area("Retry this question with concrete details to compare:")
        if st.button("Evaluate Improved Answer"):
            if not retry_text.strip():
                st.warning("Please enter an improved answer.")
            else:
                with st.spinner("Evaluating improved answer..."):
                    ok2, fb2 = evaluate_answer(comp["question"], retry_text.strip(), cfg["context"])
                if ok2:
                    comp["answer2"] = retry_text.strip()
                    comp["feedback2"] = fb2
                    st.rerun()
                else:
                    st.error(f"{fb2} (Your progress has been preserved.)")
    else:
        col_left, col_right = st.columns(2)
        with col_left:
            st.markdown("**First Attempt**")
            st.write(comp["answer1"])
            st.info(comp["feedback1"])
        with col_right:
            st.markdown("**Improved Attempt**")
            st.write(comp["answer2"])
            st.success(comp["feedback2"])

# Optional Voice Input & Playback
if hasattr(st, "audio_input"):
    with st.expander("🎙️ Voice Answer & Playback (Optional)", expanded=False):
        audio_file = st.audio_input("Record your spoken interview answer")
        if audio_file is not None:
            raw_audio = audio_file.getvalue()
            st.audio(raw_audio, format="audio/wav")
            if st.button("Transcribe & Send Voice Answer"):
                with st.spinner("Transcribing audio..."):
                    ok_stt, transcript = transcribe_audio(raw_audio, cfg["language"])
                if ok_stt:
                    submit_answer(transcript, audio_bytes=raw_audio)
                else:
                    st.warning(transcript)

# Text Chat Input
prompt = st.chat_input("Type your interview answer here...")
if prompt is not None:
    submit_answer(prompt)
    
