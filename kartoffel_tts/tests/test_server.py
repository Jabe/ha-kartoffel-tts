"""Spricht den Server so an, wie es die Wyoming-Integration von Home Assistant tut."""

import asyncio
import os
from functools import partial

import numpy as np
import pytest
from wyoming.audio import AudioChunk, AudioStart, AudioStop
from wyoming.client import AsyncTcpClient
from wyoming.error import Error
from wyoming.info import Describe, Info
from wyoming.server import AsyncServer
from wyoming.tts import (
    Synthesize, SynthesizeChunk, SynthesizeStart, SynthesizeStop, SynthesizeStopped, SynthesizeVoice)

from wyoming_kartoffel.engine import KartoffelEngine
from wyoming_kartoffel.handler import Defaults, KartoffelHandler, build_info
from wyoming_kartoffel.textprep import prepare

PORT = 10299


@pytest.fixture(scope="session")
def engine():
    return KartoffelEngine(os.environ["KARTOFFEL_MODEL_DIR"])


def talk(engine, events, until):
    """Ereignisse senden und Antworten bis zum Typ `until` sammeln."""
    async def run():
        server = AsyncServer.from_uri(f"tcp://127.0.0.1:{PORT}")
        await server.start(partial(KartoffelHandler, engine, build_info(engine.voices).event(),
                                   Defaults("m10"), asyncio.Lock()))
        received = []
        try:
            async with AsyncTcpClient("127.0.0.1", PORT) as client:
                for event in events:
                    await client.write_event(event.event())
                while True:
                    event = await asyncio.wait_for(client.read_event(), 30)
                    assert event is not None
                    received.append(event)
                    if until.is_type(event.type):
                        return received
        finally:
            await server.stop()
    return asyncio.run(run())


def samples(events):
    return np.frombuffer(
        b"".join(AudioChunk.from_event(e).audio for e in events if AudioChunk.is_type(e.type)), "<i2")


def count(events, kind):
    return sum(kind.is_type(e.type) for e in events)


def test_info(engine):
    program = Info.from_event(talk(engine, [Describe()], Info)[-1]).tts[0]
    assert len(program.voices) == 74
    assert program.supports_synthesize_streaming
    described = {v.name: v.description for v in program.voices}
    for name in ("m02", "m06", "m11", "m25", "m27", "f02"):
        assert described[name] == f"Weiblich {name}"
    for name in ("m03", "m04", "f11"):
        assert described[name] == f"Männlich {name}"
    # Home Assistant sortiert nach Bezeichnung
    assert sorted(described, key=described.get)[:6] == ["m10", "f01", "m22", "f29", "m07", "s01"]
    assert described["m10"] == "Empfohlen 1: Männlich m10 (tief)"
    assert [s.name for s in program.voices[0].speakers] == ["neutral", "angry", "happy", "sad"]


def test_synthesize(engine):
    events = talk(engine, [Synthesize("Das Licht ist an. Die Tür ist zu.")], AudioStop)
    assert AudioStart.from_event(events[0]).rate == 24000
    assert count(events, AudioStart) == 1
    audio = samples(events)
    assert 1.5 < len(audio) / 24000 < 6
    assert np.abs(audio).max() > 20000


def test_voice_and_emotion(engine):
    voice = SynthesizeVoice(name="f01", speaker="sad")
    assert len(samples(talk(engine, [Synthesize("Hallo zusammen.", voice)], AudioStop))) > 12000


def test_unknown_voice_falls_back(engine):
    voice = SynthesizeVoice(name="gibtsnicht", speaker="x")
    assert len(samples(talk(engine, [Synthesize("Hallo.", voice)], AudioStop))) > 5000


@pytest.mark.parametrize("text", ["", "🎉", "!!!"])
def test_nothing_to_say(engine, text):
    events = talk(engine, [Synthesize(text)], AudioStop)
    assert not count(events, Error)
    assert len(samples(events)) == 2400


def test_streaming_ignores_compat_event(engine):
    text = "Das Licht ist an. Die Tür ist zu."
    chunks = [SynthesizeChunk(text[i:i + 4]) for i in range(0, len(text), 4)]
    events = talk(engine, [SynthesizeStart(), *chunks, Synthesize(text), SynthesizeStop()], SynthesizeStopped)
    assert count(events, AudioStart) == count(events, AudioStop) == 1
    plain = samples(talk(engine, [Synthesize(text)], AudioStop))
    assert abs(len(samples(events)) - len(plain)) < 2400


@pytest.mark.parametrize("speed", [0.5, 1.0])
def test_long_sentence_stays_within_model_limit(engine, speed, monkeypatch):
    lengths = []
    original = engine._vocoder
    monkeypatch.setattr(engine, "_vocoder", type("V", (), {
        "run": lambda self, out, feed: (lengths.append(feed["mel"].shape[1]), original.run(out, feed))[1]})())
    engine.synthesize("Die Heizung läuft und das Fenster ist offen, " * 20, "f05", "sad", speed=speed)
    assert len(lengths) > 1
    assert max(lengths) <= 3000


@pytest.mark.parametrize("word", ["Rollladen", "Rollläden", "Rolläden", "Rollladensteuerung", "Küchenrollladen"])
def test_custom_pronunciation(engine, word):
    assert " ʁ ɔ l l " in f" {' '.join(engine._frontend.phonemize(word).symbols)} "


@pytest.mark.parametrize("word", ["Rollo", "Rollos"])
def test_rollo_is_stressed_on_first_syllable(engine, word):
    tokens = engine._frontend.phonemize(word)
    assert [s for s, level in zip(tokens.symbols, tokens.stress) if level] == ["ɔ"]


@pytest.mark.parametrize("text, expected", [
    ("Home Assistant", "h oː m <sp> ə s ɪ s t ə n t"),
    ("HomeAssistant", "h oː m ə s ɪ s t ə n t"),
    ("Assistent", "a s ɪ s t ɛ n t"),
    ("HomeKit", "h oː m k ɪ t"),
    ("Zigbee-Netzwerk", "z ɪ k b iː <sp> n ɛ ts v ɛ ʁ k"),
    ("Zigbee2MQTT", "z ɪ k b iː <sp> t uː <sp> ɛ m k uː t eː t eː"),
    ("Shelly", "ʃ ɛ l i"),
    ("Area", "ɛː ʁ i a"),
    ("Areas", "ɛː ʁ i a s"),
    ("Wohnzimmer-Area", "v oː n ts ɪ m ɐ <sp> ɛː ʁ i a"),
    ("Areal", "a ʁ e aː l"),
    ("Setup", "s ɛ t a p"),
    ("Add-ons", "ɛ d ɔ n s"),
    ("Z-Wave", "z iː w eː f"),
    ("Z-Wave-Stick", "z iː w eː f <sp> ʃ t ɪ k"),
    ("Assistenzsystem", "a s ɪ s t ɛ n ts z ʏ s t eː m"),
    ("Marketplace", "m a ʁ k ə t p l eː s"),
    ("HACS", "h aː aː ts eː ɛ s"),
    ("YAML", "j a m ə l"),
    ("Raspberry Pi 5", "ʁ aː s b ə ʁ i <sp> p iː <sp> f ʏ n f"),
])
def test_smart_home_names(engine, text, expected):
    symbols = engine._frontend.phonemize(prepare(text)).symbols
    assert " ".join(symbols[1:-1]) == expected
