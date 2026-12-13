import os
import tempfile
from dotenv import load_dotenv
from openai import OpenAI

# Load environment variables from .env
load_dotenv()

_LOCAL_STT_MODEL = None


def _get_client() -> OpenAI:
    api_key = os.getenv("AI_API_KEY")
    base_url = os.getenv("AI_BASE_URL", "https://api.deepseek.com")

    if not api_key or api_key == "your_real_api_key_here":
        raise ValueError("No valid AI_API_KEY found in the .env file.")

    return OpenAI(api_key=api_key, base_url=base_url)


def _get_local_whisper():
    global _LOCAL_STT_MODEL
    if _LOCAL_STT_MODEL is None:
        from faster_whisper import WhisperModel

        # "tiny" (~75 MB) is fast; change to "base" (~150 MB) for higher accuracy
        _LOCAL_STT_MODEL = WhisperModel("tiny", device="cpu", compute_type="int8")
    return _LOCAL_STT_MODEL


def generate_followup(history: list, context: str = "University Technology Club") -> tuple[bool, str]:
    """
    Takes the message history [{"role": "user"/"assistant", "content": "..."}]
    and returns (True, followup_question) or (False, error_message).
    """
    model = os.getenv("AI_MODEL", "deepseek-chat")

    system_prompt = (
        f"You are a realistic interviewer conducting a practice interview with this configuration:\n{context}\n\n"
        "Rules:\n"
        "1. Strictly respond in the Language specified in the configuration above.\n"
        "2. Read the candidate's latest answer and ask ONE follow-up question directly connected to specific details they just mentioned (avoid a fixed checklist).\n"
        "3. If the candidate goes completely off-topic, politely point it out and redirect them back to the interview question.\n"
        "4. Do NOT evaluate or lecture yet; keep your tone natural, professional, and concise."
    )

    messages = [{"role": "system", "content": system_prompt}] + history

    try:
        client = _get_client()
        response = client.chat.completions.create(
            model=model,
            messages=messages,
            temperature=0.7,
        )
        text = response.choices[0].message.content.strip()
        return True, text
    except Exception as e:
        return False, f"AI connection error: {e}"


def evaluate_answer(question: str, user_answer: str, context: str = "University Technology Club") -> tuple[bool, str]:
    """
    Evaluates a specific candidate answer across 3 criteria, quoting real fragments
    and distinguishing stated facts from unverified claims.
    """
    model = os.getenv("AI_MODEL", "deepseek-chat")

    system_prompt = (
        f"You are an interview and communication coach evaluating an answer with this configuration:\n{context}\n\n"
        "Rules:\n"
        "1. Strictly respond in the Language specified in the configuration above.\n"
        "2. Evaluate these 3 exact criteria:\n"
        "   - Relevance: Did they stay on topic and directly answer the question?\n"
        "   - Evidence & Facts: Did they give concrete facts/examples? Clearly distinguish stated facts from vague claims.\n"
        "   - Clarity: Was the response well-organized and easy to follow?\n"
        "3. Mandatory: Quote exact fragments from the candidate's answer as evidence (no empty praise or unexplained scores), and give 2 actionable improvement tips."
    )

    user_content = (
        f"Interview Question:\n{question}\n\n"
        f"Candidate's Answer:\n{user_answer}"
    )

    try:
        client = _get_client()
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            temperature=0.4,
        )
        text = response.choices[0].message.content.strip()
        return True, text
    except Exception as e:
        return False, f"AI evaluation error: {e}"


def transcribe_audio(audio_bytes: bytes, language: str = "English") -> tuple[bool, str]:
    """
    Transcribes recorded WAV audio locally using faster-whisper.
    Returns (True, transcript) or (False, error_message).
    """
    lang_code = "zh" if language.startswith("中文") else "en"
    temp_path = None

    try:
        model = _get_local_whisper()
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp.write(audio_bytes)
            temp_path = tmp.name

        segments, _ = model.transcribe(temp_path, language=lang_code)
        text = " ".join(seg.text.strip() for seg in segments).strip()

        if not text:
            return False, "No speech detected in the recording. Please try speaking again or type your answer."
        return True, text
    except ImportError:
        return False, "Missing dependency: run 'pip install faster-whisper' to enable voice transcription."
    except Exception as e:
        return False, (
            f"Voice transcription failed ({e}). "
            "Your audio playback is still saved above—you can type your answer below without losing progress."
        )
    finally:
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)
