"""Lädt beim Image-Build die festgelegte Modellversion und prüft jede Datei."""

import hashlib
import sys
import urllib.request
from pathlib import Path

REPO = "https://huggingface.co/SebastianBodza/Kartoffel-TinyVoca-Nano/resolve"
REVISION = "4e3b377dc0228210e5d05a4d775f3dd297d9fe18"  # v0.3.4


def main(sums, target):
    for line in Path(sums).read_text(encoding="utf-8").splitlines():
        expected, name = line.split(maxsplit=1)
        with urllib.request.urlopen(f"{REPO}/{REVISION}/{name}", timeout=60) as response:
            data = response.read()
        if hashlib.sha256(data).hexdigest() != expected:
            raise SystemExit(f"Prüfsumme falsch: {name}")
        path = Path(target, name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        print(f"OK {name} ({len(data)} Bytes)", flush=True)


if __name__ == "__main__":
    main(*sys.argv[1:])
