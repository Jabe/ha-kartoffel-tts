"""Zerlegt (auch stückweise eintreffenden) Text in Sätze."""

import re

_ABBREVIATIONS = frozenset(
    "dr prof hr fr st dipl ing nr kap abs abb bd tel ca bzw usw etc vs evtl ggf inkl exkl max min "
    "vgl sog mio mrd tsd jh std sek str jan feb mär apr jun jul aug sep sept okt nov dez chr co".split()
)
# Nach "21." beginnt nur mit einem dieser Wörter sicher ein neuer Satz,
# sonst ist es eher eine Ordnungszahl ("24. Dezember").
_STARTERS = frozenset(
    "Der Die Das Es Ich Du Er Sie Wir Ihr Ein Eine Im In Am An Auf Bei Bitte Und Aber Heute Morgen "
    "Jetzt Draußen Außerdem Danach Dann Soll Möchtest Hier".split()
)
_BOUNDARY = re.compile(r"[.!?…]+[\"'“”»)\]*_]*(?=\s)|\n+")


def _is_boundary(text, match):
    if match[0][0] != ".":
        return True
    before = text[:match.start()]
    if match[0].startswith(".."):
        return True
    number = re.search(r"\d$", before)
    if number:
        following = re.match(r"\s+([^\W\d_]+)", text[match.end():])
        return bool(following) and following[1] in _STARTERS
    if re.search(r"[°\d]\s*[^\W\d_]$", before):  # Einheit: "21 °C.", "16 A."
        return True
    word = re.search(r"([^\W\d_]+)$", before)
    return not (word and (len(word[1]) == 1 or word[1].lower() in _ABBREVIATIONS))


class SentenceSplitter:
    """Nimmt Textstücke an und gibt fertige Sätze zurück."""

    def __init__(self):
        self._buffer = ""

    def add(self, chunk):
        self._buffer += chunk
        return self._take(final=False)

    def finish(self):
        done = self._take(final=True)
        rest, self._buffer = self._buffer.strip(), ""
        return done + ([rest] if rest else [])

    def _take(self, final):
        sentences, start = [], 0
        for match in _BOUNDARY.finditer(self._buffer):
            # Das Folgewort entscheidet mit und kann beim Streaming noch unvollständig sein.
            if not final and not re.match(r"\s*\S+\s", self._buffer[match.end():]):
                if re.search(r"\d$", self._buffer[:match.start()]):
                    break
            if not _is_boundary(self._buffer, match):
                continue
            sentence = self._buffer[start:match.end()].strip()
            start = match.end()
            if sentence:
                sentences.append(sentence)
        self._buffer = self._buffer[start:]
        return sentences


def split_in_half(text):
    """Teilt einen überlangen Satz an der günstigsten Stelle nahe der Mitte."""
    middle = len(text) / 2
    for pattern in (r"[,;:—]\s", r"\s"):
        cuts = [m.end() for m in re.finditer(pattern, text)
                if len(text) * 0.15 < m.end() < len(text) * 0.85]
        if cuts:
            cut = min(cuts, key=lambda c: abs(c - middle))
            return text[:cut].strip(), text[cut:].strip()
    cut = len(text) // 2
    return text[:cut], text[cut:]
