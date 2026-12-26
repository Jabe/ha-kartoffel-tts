"""Wyoming-Protokoll: beantwortet Describe, Synthesize und Streaming-Anfragen."""

import asyncio
import logging
import time
from dataclasses import dataclass

from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.error import Error
from wyoming.event import Event
from wyoming.info import Attribution, Describe, Info, TtsProgram, TtsVoice, TtsVoiceSpeaker
from wyoming.server import AsyncEventHandler
from wyoming.tts import (
    Synthesize,
    SynthesizeChunk,
    SynthesizeStart,
    SynthesizeStop,
    SynthesizeStopped,
)

from . import __version__
from .engine import EMOTIONS, SAMPLE_RATE
from .sentences import SentenceSplitter

_LOGGER = logging.getLogger(__name__)

_FORMAT = {"rate": SAMPLE_RATE, "width": 2, "channels": 1}
_CHUNK_BYTES = 4096
_VOICE_KINDS = {"f": "Weiblich", "m": "Männlich", "s": "Studio"}
# Nach Gehör anders eingeordnet, als der Name aus dem Modell vermuten lässt.
_VOICE_KIND_OVERRIDES = {
    **dict.fromkeys(("m02", "m06", "m11", "m25", "m27"), "Weiblich"),
    "f11": "Männlich",
}
# Vom Modellautor vorgestellte Stimmen. Home Assistant sortiert nach Bezeichnung
# und wählt oft die erste vor; die Nummer hält m10 deshalb ganz oben.
_RECOMMENDED = {
    "m10": "tief",
    "f01": "klar",
    "m22": "locker",
    "f29": "warm, Geschichten",
    "m07": "Erzähler",
    "s01": "Nachrichten",
}


def describe_voice(voice):
    kind = _VOICE_KIND_OVERRIDES.get(voice) or _VOICE_KINDS.get(voice[0], "Stimme")
    if voice in _RECOMMENDED:
        rank = list(_RECOMMENDED).index(voice) + 1
        return f"Empfohlen {rank}: {kind} {voice} ({_RECOMMENDED[voice]})"
    return f"{kind} {voice}"


@dataclass(frozen=True)
class Defaults:
    voice: str
    emotion: str = "neutral"
    strength: float = 1.0
    speed: float = 1.0
    sentence_silence: float = 0.15


def build_info(voices):
    attribution = Attribution(
        name="Sebastian Bodza (CC-BY-4.0)",
        url="https://huggingface.co/SebastianBodza/Kartoffel-TinyVoca-Nano",
    )
    return Info(tts=[TtsProgram(
        name="Kartoffel TTS",
        description="Deutsche Sprachausgabe mit Kartoffel-TinyVoca-Nano",
        attribution=attribution,
        installed=True,
        version=__version__,
        supports_synthesize_streaming=True,
        voices=[
            TtsVoice(
                name=voice,
                description=describe_voice(voice),
                attribution=attribution,
                installed=True,
                version=None,
                languages=["de"],
                # Home Assistant kennt keine Emotionen, reicht aber "speaker" durch.
                speakers=[TtsVoiceSpeaker(name=emotion) for emotion in EMOTIONS],
            )
            for voice in voices
        ],
    )])


class KartoffelHandler(AsyncEventHandler):
    def __init__(self, engine, info_event, defaults, lock, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._engine = engine
        self._info_event = info_event
        self._defaults = defaults
        self._lock = lock
        self._reset()

    def _reset(self):
        self._streaming = False
        self._failed = False
        self._audio_started = False
        self._splitter = SentenceSplitter()
        self._voice = None

    async def handle_event(self, event: Event) -> bool:
        if Describe.is_type(event.type):
            await self.write_event(self._info_event)
            return True
        try:
            await self._handle_tts(event)
        except ConnectionError:
            return False
        except Exception as error:  # pylint: disable=broad-except
            _LOGGER.exception("Sprachausgabe fehlgeschlagen")
            await self.write_event(Error(text=str(error), code=type(error).__name__).event())
            # Nach einem Fehler im Stream die restlichen Stücke verwerfen.
            self._failed = self._streaming
        return True

    async def _handle_tts(self, event):
        if SynthesizeStart.is_type(event.type):
            self._reset()
            self._streaming = True
            self._voice = SynthesizeStart.from_event(event).voice
        elif SynthesizeChunk.is_type(event.type):
            if self._streaming and not self._failed:
                await self._speak(self._splitter.add(SynthesizeChunk.from_event(event).text))
        elif SynthesizeStop.is_type(event.type):
            if self._streaming and not self._failed:
                await self._speak(self._splitter.finish())
                await self._end_audio()
            self._reset()
            await self.write_event(SynthesizeStopped().event())
        elif Synthesize.is_type(event.type):
            # Beim Streaming schickt Home Assistant den ganzen Text zur
            # Abwärtskompatibilität noch einmal mit.
            if self._streaming:
                return
            request = Synthesize.from_event(event)
            self._reset()
            self._voice = request.voice
            splitter = SentenceSplitter()
            await self._speak(splitter.add(request.text) + splitter.finish())
            await self._end_audio()
            self._reset()

    def _selection(self):
        voice, emotion = self._defaults.voice, self._defaults.emotion
        if self._voice is not None:
            if self._voice.name in self._engine.voices:
                voice = self._voice.name
            elif self._voice.name:
                _LOGGER.warning("Unbekannte Stimme %r, nutze %s", self._voice.name, voice)
            if self._voice.speaker in EMOTIONS:
                emotion = self._voice.speaker
            elif self._voice.speaker:
                _LOGGER.warning("Unbekannte Emotion %r, nutze %s", self._voice.speaker, emotion)
        return voice, emotion

    async def _speak(self, sentences):
        if not sentences:
            return
        voice, emotion = self._selection()
        for sentence in sentences:
            started = time.monotonic()
            async with self._lock:
                audio = await asyncio.to_thread(
                    self._engine.synthesize, sentence, voice, emotion,
                    self._defaults.strength, self._defaults.speed)
            if not audio:
                continue
            _LOGGER.debug("%s/%s: %.2f s Audio in %.2f s: %s", voice, emotion,
                          len(audio) / 2 / SAMPLE_RATE, time.monotonic() - started, sentence)
            if self._audio_started:
                audio = _silence(self._defaults.sentence_silence) + audio
            await self._send_audio(audio)

    async def _send_audio(self, audio):
        if not self._audio_started:
            await self.write_event(AudioStart(**_FORMAT).event())
            self._audio_started = True
        for start in range(0, len(audio), _CHUNK_BYTES):
            await self.write_event(
                AudioChunk(audio=audio[start:start + _CHUNK_BYTES], **_FORMAT).event())

    async def _end_audio(self):
        if not self._audio_started:
            # Nur Emojis o. Ä.: kurze Stille, damit Home Assistant eine gültige Datei erhält
            await self._send_audio(_silence(0.1))
        await self.write_event(AudioStop().event())


def _silence(seconds):
    return bytes(2 * int(SAMPLE_RATE * seconds))
