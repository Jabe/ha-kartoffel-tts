"""Kartoffel-TinyVoca-Nano über ONNX Runtime (ohne PyTorch)."""

import json
import logging
import sys
from pathlib import Path

import numpy as np
import onnxruntime as ort

from .sentences import split_in_half
from .textprep import prepare

_LOGGER = logging.getLogger(__name__)

EMOTIONS = ("neutral", "angry", "happy", "sad")
SAMPLE_RATE = 24000
_PEAK = 0.92
_FADE_SECONDS = 0.01
# Das Modell verträgt höchstens 512 Token und 32 s Audio je Aufruf und prüft das
# nicht selbst. Die langsamste Stimme spricht knapp 10 Token pro Sekunde.
_MAX_TOKENS = 250


class KartoffelEngine:
    def __init__(self, model_dir, threads=0):
        model_dir = Path(model_dir)
        source = str(model_dir / "src")
        if source not in sys.path:
            sys.path.insert(0, source)
        import dizione  # beides liegt dem Modell bei
        from tiny_voca import text as frontend

        frontend.set_frontend("own")
        dizione.default().add_overrides(Path(__file__).with_name("aussprache.txt"))
        self._frontend = frontend
        self.voices = json.loads((model_dir / "config.json").read_text(encoding="utf-8"))["speakers"]

        options = ort.SessionOptions()
        options.intra_op_num_threads = threads
        providers = ["CPUExecutionProvider"]
        self._acoustic = ort.InferenceSession(
            str(model_dir / "onnx" / "acoustic.onnx"), options, providers=providers)
        self._vocoder = ort.InferenceSession(
            str(model_dir / "onnx" / "vocoder.onnx"), options, providers=providers)

    def synthesize(self, text, voice, emotion="neutral", strength=1.0, speed=1.0):
        """Einen Satz als 16-Bit-PCM (mono, 24 kHz) sprechen; b"" ohne sprechbaren Inhalt."""
        speaker = self.voices.index(voice)
        emotion_id = EMOTIONS.index(emotion)
        parts = [
            self._run(tokens, speaker, emotion_id, strength, speed)
            for tokens in self._tokens(prepare(text), int(_MAX_TOKENS * min(1.0, speed)))
        ]
        return b"".join(parts)

    def _tokens(self, text, limit):
        if not text.strip():
            return
        try:
            tokens = self._frontend.phonemize(text)
        except self._frontend.NothingToPronounce:
            _LOGGER.debug("Nichts Sprechbares in %r", text)
            return
        if len(tokens) <= limit or len(text) < 2:
            yield tokens
            return
        for half in split_in_half(text):
            yield from self._tokens(half, limit)

    def _run(self, tokens, speaker, emotion, strength, speed):
        mel, f0, uv, _ = self._acoustic.run(None, {
            "tokens": np.array([tokens.ids], np.int64),
            "stress": np.array([tokens.stress], np.int64),
            "speaker": np.array([speaker], np.int64),
            "emotion": np.array([emotion], np.int64),
            "strength": np.array([strength], np.float32),
            "speed": np.array([speed], np.float32),
            "noise_scale": np.array([1.0], np.float32),
        })
        wave = self._vocoder.run(None, {"mel": mel, "f0": f0, "uv": uv})[0][0]

        # Wie im Original-Wrapper: kurzes Ausblenden gegen Knacken, dann Pegel angleichen
        fade = min(len(wave), int(SAMPLE_RATE * _FADE_SECONDS))
        wave[-fade:] *= 0.5 * (1.0 + np.cos(np.linspace(0.0, np.pi, fade, dtype=np.float32)))
        peak = float(np.abs(wave).max())
        if peak > 1e-6:
            wave = wave * (_PEAK / peak)
        return (np.clip(wave, -1.0, 1.0) * 32767).astype("<i2").tobytes()
