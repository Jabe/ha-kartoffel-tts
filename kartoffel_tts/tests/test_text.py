import os
import sys

import pytest

from wyoming_kartoffel.sentences import SentenceSplitter
from wyoming_kartoffel.textprep import prepare


@pytest.fixture(scope="session")
def spoken():
    sys.path.insert(0, os.path.join(os.environ["KARTOFFEL_MODEL_DIR"], "src"))
    import dizione

    return lambda text: dizione.default().normalizer.normalize(prepare(text))


@pytest.mark.parametrize("text, expected", [
    ("Im Bad sind es 20.5°C.", "Im Bad sind es zwanzig Komma fünf Grad Celsius."),
    ("Es sind 20.5.", "Es sind zwanzig Komma fünf."),
    ("bis zum 20.5.", "bis zum zwanzigsten Mai"),
    ("−4 °C", "minus vier Grad Celsius"),
    ("zigbee2mqtt läuft", "Zigbee tu MQTT läuft"),
    ("5-7 °C", "fünf bis sieben Grad Celsius"),
    ("8-10 Uhr", "acht bis zehn Uhr"),
    ("8:00-10:30 Uhr", "acht Uhr bis zehn Uhr dreißig"),
    ("18.30 Uhr", "achtzehn Uhr dreißig"),
    ("Es ist 1 Uhr.", "Es ist ein Uhr."),
    ("18:30:15", "achtzehn Uhr dreißig und fünfzehn Sekunden"),
    ("Am 24.12.2026", "Am vierundzwanzigsten Dezember zweitausendsechsundzwanzig"),
    ("am 24.12. kommt", "am vierundzwanzigsten Dezember kommt"),
    ("am 2026-12-24", "am vierundzwanzigsten Dezember zweitausendsechsundzwanzig"),
    ("1.234 W", "eintausendzweihundertvierunddreißig Watt"),
    ("0.125 kWh", "null Komma eins zwei fünf Kilowattstunden"),
    ("1 W, 1 Wh", "ein Watt, eine Wattstunde"),
    ("230 V, 16 A", "zweihundertdreißig Volt, sechzehn Ampere"),
    ("35 µg/m³", "fünfunddreißig Mikrogramm pro Kubikmeter"),
    ("-65 dB", "minus fünfundsechzig Dezibel"),
    ("19.99 €", "neunzehn Euro neunundneunzig"),
    ("28.5 ct/kWh", "achtundzwanzig Komma fünf Cent pro Kilowattstunde"),
    ("CO2", "CO zwei"),
    ("**Licht** ist [an](http://x.de/a)", "Licht ist an"),
])
def test_spoken(spoken, text, expected):
    assert spoken(text) == expected


SENTENCES = [
    ("Hallo. Wie geht es dir? Gut!", ["Hallo.", "Wie geht es dir?", "Gut!"]),
    ("Am 24. Dezember ist Dr. Müller da. Schön.", ["Am 24. Dezember ist Dr. Müller da.", "Schön."]),
    ("Es sind 21. Das Licht ist an.", ["Es sind 21.", "Das Licht ist an."]),
    ("Es sind 20.5 Grad, z. B. hier. Ok", ["Es sind 20.5 Grad, z. B. hier.", "Ok"]),
    ("Es sind 21.5 °C. Die Tür ist zu.", ["Es sind 21.5 °C.", "Die Tür ist zu."]),
    ("Zeile eins\nZeile zwei", ["Zeile eins", "Zeile zwei"]),
    ("", []),
]


@pytest.mark.parametrize("text, expected", SENTENCES)
@pytest.mark.parametrize("size", [1, 3, 1000])
def test_split_is_independent_of_chunking(text, expected, size):
    splitter = SentenceSplitter()
    result = []
    for start in range(0, len(text), size):
        result += splitter.add(text[start:start + size])
    assert result + splitter.finish() == expected
