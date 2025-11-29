import logging
from pathlib import Path
from typing import Optional

from gtts import gTTS

LOGGER = logging.getLogger(__name__)


class TextToSpeechService:
    """
    Wrap gTTS synthesis into a reusable service.
    """

    def __init__(self, output_dir: Path, language: str = "en") -> None:
        self.output_dir = output_dir
        self.language = language
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def synthesize(self, message: str, filename: Optional[str] = None, language: Optional[str] = None) -> Path:
        import hashlib
        import time
        
        if not filename:
            # Create unique filename with language and hash to avoid conflicts
            message_hash = hashlib.md5(message.encode()).hexdigest()[:8]
            lang = language if language is not None else self.language
            timestamp = int(time.time())
            safe_fragment = "_".join(message.lower().split()[:3])
            filename = f"tts_{lang}_{safe_fragment}_{message_hash}_{timestamp}.mp3"
        output_path = self.output_dir / filename

        lang = language if language is not None else self.language
        LOGGER.info("Generating speech audio at %s in language %s", output_path, lang)
        try:
            speech = gTTS(text=message, lang=lang, slow=False)
            speech.save(str(output_path))
            LOGGER.info("Successfully saved audio file: %s", output_path)
            return output_path
        except Exception as exc:
            LOGGER.error("gTTS failed for language %s: %s", lang, exc)
            # Try fallback to English if other language fails
            if lang != "en":
                LOGGER.info("Retrying with English language as fallback")
                try:
                    output_path_fallback = self.output_dir / filename.replace(f"_{lang}_", "_en_")
                    speech = gTTS(text=message, lang="en", slow=False)
                    speech.save(str(output_path_fallback))
                    LOGGER.info("Successfully saved audio file with fallback: %s", output_path_fallback)
                    return output_path_fallback
                except Exception as fallback_exc:
                    LOGGER.error("Fallback to English also failed: %s", fallback_exc)
                    raise exc
            raise


