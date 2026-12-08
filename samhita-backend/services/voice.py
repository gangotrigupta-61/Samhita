"""Voice service — Sarvam AI STT/TTS + LiveKit token generation."""
import os
import base64
import logging
import httpx

logger = logging.getLogger(__name__)

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "")
SARVAM_BASE = "https://api.sarvam.ai"
LIVEKIT_URL = os.getenv("LIVEKIT_URL", "")
LIVEKIT_API_KEY = os.getenv("LIVEKIT_API_KEY", "")
LIVEKIT_API_SECRET = os.getenv("LIVEKIT_API_SECRET", "")


def generate_livekit_token(identity: str, room: str) -> str:
    """Generate a LiveKit access token for a user to join a room."""
    from livekit import api as lk_api
    token = lk_api.AccessToken(LIVEKIT_API_KEY, LIVEKIT_API_SECRET)
    token.with_identity(identity)
    token.with_grants(lk_api.VideoGrants(room_join=True, room=room))
    return token.to_jwt()


def _groq_whisper_stt(audio_bytes: bytes, language: str, filename: str) -> str:
    """Fallback STT using Groq Whisper models when Sarvam is unavailable."""
    from groq import Groq

    groq_key = os.getenv("GROQ_API_KEY", "") or os.getenv("GROQ_API_KEY_BACKUP", "")
    if not groq_key:
        raise RuntimeError("No GROQ_API_KEY set for Whisper STT fallback")

    lang_code = (language or "hi-IN").split("-")[0].lower()
    # Map Indian regional dialects not explicitly listed in ISO-639-1 to Hindi
    if lang_code not in {"hi", "en", "bn", "ta", "te", "mr", "gu", "kn", "ml", "pa", "ur", "or"}:
        lang_code = "hi"

    client = Groq(api_key=groq_key)
    last_err = None
    for model in ("whisper-large-v3-turbo", "whisper-large-v3"):
        try:
            transcript = client.audio.transcriptions.create(
                file=(filename or "recording.webm", audio_bytes),
                model=model,
                language=lang_code,
            )
            text = (getattr(transcript, "text", "") or "").strip()
            logger.info(f"Groq Whisper STT success (model={model}): {text[:80]}")
            return text
        except Exception as e:
            last_err = e
            logger.warning(f"Groq Whisper STT {model} failed: {e}")
    raise RuntimeError(f"Groq Whisper STT failed: {last_err}")


async def speech_to_text(audio_bytes: bytes, language: str = "hi-IN", filename: str = "recording.wav") -> str:
    """Convert speech audio to text using Sarvam AI with Groq Whisper fallback."""
    # Detect content type from filename
    if filename.endswith(".wav"):
        content_type = "audio/wav"
    elif filename.endswith(".webm"):
        content_type = "audio/webm"
    elif filename.endswith(".mp3"):
        content_type = "audio/mpeg"
    elif filename.endswith(".ogg"):
        content_type = "audio/ogg"
    else:
        content_type = "audio/wav"  # default

    logger.info(f"STT request: filename={filename}, content_type={content_type}, audio_size={len(audio_bytes)} bytes, language={language}")

    models_to_try = ["saarika:v2.5", "saaras:v3"]

    # Sarvam natively supports 10 major languages; fallback regional dialects like Bhojpuri to Hindi for STT
    sarvam_lang = language if language in ["hi-IN", "bn-IN", "gu-IN", "kn-IN", "ml-IN", "mr-IN", "or-IN", "pa-IN", "ta-IN", "te-IN", "en-IN"] else "hi-IN"

    last_error = None
    if SARVAM_API_KEY:
        async with httpx.AsyncClient(timeout=30) as client:
            for model in models_to_try:
                try:
                    resp = await client.post(
                        f"{SARVAM_BASE}/speech-to-text",
                        headers={"api-subscription-key": SARVAM_API_KEY},
                        files={"file": (filename, audio_bytes, content_type)},
                        data={
                            "language_code": sarvam_lang,
                            "model": model,
                        },
                    )

                    if resp.status_code == 200:
                        data = resp.json()
                        logger.info(f"Sarvam STT success (model={model}): {data}")
                        return data.get("transcript", "")
                    else:
                        last_error = f"Model {model} returned {resp.status_code}: {resp.text}"
                        logger.warning(f"Sarvam STT {last_error}")
                except Exception as e:
                    last_error = f"Model {model} exception: {e}"
                    logger.warning(f"Sarvam STT {last_error}")

    logger.info("Falling back to Groq Whisper STT...")
    return _groq_whisper_stt(audio_bytes, language, filename)


async def text_to_speech(text: str, language: str = "hi-IN", gender: str = "female") -> bytes:
    """Convert text to speech audio using Sarvam AI (returns empty bytes on auth/service failure so browser TTS fallback runs)."""
    if not SARVAM_API_KEY:
        logger.warning("SARVAM_API_KEY not set — skipping server TTS (browser fallback will be used)")
        return b""

    # Map language to Sarvam speaker
    default_f = "anushka"
    default_m = "abhilash"
    speaker_map = {
        "hi-IN": default_f if gender == "female" else default_m,
        "en-IN": default_f if gender == "female" else default_m,
        "bn-IN": default_f,
        "ta-IN": default_f,
        "te-IN": default_f,
        "mr-IN": default_f,
        "gu-IN": default_f,
        "kn-IN": default_f,
        "ml-IN": default_f,
        "pa-IN": default_f,
    }
    speaker = speaker_map.get(language, default_f)
    
    # Sarvam natively supports 10 major languages; fallback regional dialects to Hindi for TTS
    sarvam_lang = language if language in ["hi-IN", "bn-IN", "gu-IN", "kn-IN", "ml-IN", "mr-IN", "or-IN", "pa-IN", "ta-IN", "te-IN", "en-IN"] else "hi-IN"

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{SARVAM_BASE}/text-to-speech",
                headers={
                    "api-subscription-key": SARVAM_API_KEY,
                    "Content-Type": "application/json",
                },
                json={
                    "inputs": [text[:500]],  # Sarvam limits text length
                    "target_language_code": sarvam_lang,
                    "speaker": speaker,
                    "model": "bulbul:v1",
                },
            )

            if resp.status_code != 200:
                logger.warning(f"Sarvam TTS returned {resp.status_code}: {resp.text} — falling back to browser TTS")
                return b""

            data = resp.json()
            logger.info(f"Sarvam TTS response keys: {data.keys()}")
            
            # Response format: {"audios": ["base64_encoded_audio"]}
            audios = data.get("audios", [])
            if audios:
                return base64.b64decode(audios[0])
            return b""
    except Exception as e:
        logger.warning(f"Sarvam TTS failed ({e}) — falling back to browser TTS")
        return b""

