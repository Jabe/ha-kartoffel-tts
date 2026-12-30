"""Bereitet Texte aus Home Assistant für die deutsche G2P (dizione) auf.

dizione beherrscht Zahlen, Daten, Uhrzeiten und viele Einheiten. Hier wird nur
ergänzt, was in Smart-Home-Ansagen häufig ist und dort falsch gelesen würde:
Dezimalpunkte aus Templates ("20.5 °C"), Messeinheiten, Bereiche, Markdown.
"""

import re

_MONTHS = (
    "Januar", "Februar", "März", "April", "Mai", "Juni",
    "Juli", "August", "September", "Oktober", "November", "Dezember",
)

# Einheit -> (Einzahl, Mehrzahl, Artikel). Groß-/Kleinschreibung zählt (mW/MW).
_UNITS = {
    "W": ("Watt", "Watt", "ein"),
    "mW": ("Milliwatt", "Milliwatt", "ein"),
    "Wh": ("Wattstunde", "Wattstunden", "eine"),
    "MWh": ("Megawattstunde", "Megawattstunden", "eine"),
    "kWp": ("Kilowatt Peak", "Kilowatt Peak", "ein"),
    "W/m²": ("Watt pro Quadratmeter", "Watt pro Quadratmeter", "ein"),
    "V": ("Volt", "Volt", "ein"),
    "mV": ("Millivolt", "Millivolt", "ein"),
    "A": ("Ampere", "Ampere", "ein"),
    "mA": ("Milliampere", "Milliampere", "ein"),
    "Ah": ("Amperestunde", "Amperestunden", "eine"),
    "Pa": ("Pascal", "Pascal", "ein"),
    "hPa": ("Hektopascal", "Hektopascal", "ein"),
    "kPa": ("Kilopascal", "Kilopascal", "ein"),
    "mbar": ("Millibar", "Millibar", "ein"),
    "K": ("Kelvin", "Kelvin", "ein"),
    "lx": ("Lux", "Lux", "ein"),
    "lm": ("Lumen", "Lumen", "ein"),
    "dB": ("Dezibel", "Dezibel", "ein"),
    "ct": ("Cent", "Cent", "ein"),
    "ct/kWh": ("Cent pro Kilowattstunde", "Cent pro Kilowattstunde", "ein"),
    "€/kWh": ("Euro pro Kilowattstunde", "Euro pro Kilowattstunde", "ein"),
    "µg/m³": ("Mikrogramm pro Kubikmeter", "Mikrogramm pro Kubikmeter", "ein"),
    "mg/m³": ("Milligramm pro Kubikmeter", "Milligramm pro Kubikmeter", "ein"),
    "g/m³": ("Gramm pro Kubikmeter", "Gramm pro Kubikmeter", "ein"),
    "m³/h": ("Kubikmeter pro Stunde", "Kubikmeter pro Stunde", "ein"),
    "l/h": ("Liter pro Stunde", "Liter pro Stunde", "ein"),
    "l/min": ("Liter pro Minute", "Liter pro Minute", "ein"),
    "mm/h": ("Millimeter pro Stunde", "Millimeter pro Stunde", "ein"),
    "kbit/s": ("Kilobit pro Sekunde", "Kilobit pro Sekunde", "ein"),
    "Mbit/s": ("Megabit pro Sekunde", "Megabit pro Sekunde", "ein"),
    "Gbit/s": ("Gigabit pro Sekunde", "Gigabit pro Sekunde", "ein"),
}
_UNIT_RE = re.compile(
    r"(?<![\w.,])(-?\d+(?:[.,]\d+)*)\s*("
    + "|".join(re.escape(u) for u in sorted(_UNITS, key=len, reverse=True))
    + r")(?![\w/²³])"
)

_CHARS = str.maketrans({
    "−": "-", "μ": "µ", "₂": "2", "*": " ", "_": " ", "`": " ", "#": " ", "|": " ", "~": " ",
    "\u00a0": " ", "\u202f": " ", "\u2009": " ",
})


def _unit(match):
    number, unit = match.groups()
    singular, plural, article = _UNITS[unit]
    if number == "1":
        return f"{article} {singular}"
    return f"{number} {plural}"


def _iso_date(match):
    year, month, day = (int(g) for g in match.groups())
    if not (1 <= month <= 12 and 1 <= day <= 31):
        return match[0]
    return f"{day}.{month}.{year}"


def _short_date(match):
    before, day, month = match[1] or "", int(match[2]), int(match[3])
    if not (1 <= month <= 12 and 1 <= day <= 31):
        return match[0]
    # "Es sind 20.5." am Textende ist ein Messwert, "am 20.5." ein Datum.
    if not before and len(match[3]) == 1 and not match.string[match.end():].strip():
        return match[0]
    return f"{before}{day}. {_MONTHS[month - 1]}"


def prepare(text):
    """Text so umschreiben, dass dizione ihn richtig ausspricht."""
    text = re.sub(r"\[([^\]]+)\]\([^)\s]+\)", r"\1", text)  # Markdown-Links
    text = text.translate(_CHARS)

    # Die "2" steht für das englische "to" und ginge sonst verloren
    text = re.sub(r"\bZigbee\s?2\s?MQTT\b", "Zigbee tu MQTT", text, flags=re.IGNORECASE)

    # Zusammen, damit "Z" nicht als deutscher Buchstabe gelesen wird
    text = re.sub(r"\bZ-Wave\b", "Zwave", text, flags=re.IGNORECASE)

    # Datum und Uhrzeit
    text = re.sub(r"(?<![\d-])(\d{4})-(\d{2})-(\d{2})(?![\d-])", _iso_date, text)
    text = re.sub(
        r"(\b(?:am|vom|zum|bis|ab|seit|den|dem|der)\s+)?(?<![\d.,])([0-3]?\d)\.([01]?\d)\.(?!\d)",
        _short_date, text, flags=re.IGNORECASE,
    )
    text = re.sub(
        r"(?<![\d:])(\d{1,2}:\d{2})(?:\s*Uhr)?\s*[-–]\s*(\d{1,2}:\d{2})(?![\d:])",
        r"\1 bis \2", text,
    )
    text = re.sub(
        r"(?<![\d:])(\d{1,2}:\d{2}):(\d{2})(?![\d:])(?:\s*Uhr)?",
        lambda m: f"{m[1]} Uhr" + ("" if m[2] == "00" else f" und {int(m[2])} Sekunden"),
        text,
    )
    text = re.sub(r"(?<![\d.,:-])1 Uhr\b", "ein Uhr", text)

    # Dezimalpunkt -> Komma. Drei Nachkommastellen bleiben ein Tausenderpunkt
    # ("1.234"), außer nach einer Null ("0.125").
    text = re.sub(
        r"(?<![\d.,])(\d+)\.(\d{1,2}|\d{4,})(?!\d|\.\d|\s*Uhr)", r"\1,\2", text)
    text = re.sub(r"(?<![\d.,])0\.(\d{3})(?!\d|\.\d)", r"0,\1", text)

    # Bereiche vor einer Einheit: "5-7 °C", "8–10 Uhr"
    text = re.sub(
        r"(?<![\w.,-])(-?\d+(?:,\d+)?)\s?[-–]\s?(\d+(?:,\d+)?)(?=\s*(?:[°%€]|[^\W\d_]))",
        r"\1 bis \2", text,
    )
    text = _UNIT_RE.sub(_unit, text)
    text = re.sub(r"(?<![\w.,-])1 (?=(?:Grad|Prozent|Euro)\b)", "ein ", text)

    # "CO2", "PM10", "Zone3": dizione überspringt Ziffern, die an Buchstaben kleben
    text = re.sub(r"([^\W\d_])(\d)", r"\1 \2", text)
    return re.sub(r"[ \t]+", " ", text).strip()
