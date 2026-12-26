"""Startet den Wyoming-Server."""

import argparse
import asyncio
import logging
from functools import partial

from wyoming.server import AsyncServer

from . import __version__
from .engine import EMOTIONS, KartoffelEngine
from .handler import Defaults, KartoffelHandler, build_info

_LOGGER = logging.getLogger("wyoming_kartoffel")


def parse_args(argv=None):
    parser = argparse.ArgumentParser(prog="wyoming_kartoffel")
    parser.add_argument("--uri", default="tcp://0.0.0.0:10200")
    parser.add_argument("--model-dir", required=True)
    parser.add_argument("--voice", default="m10")
    parser.add_argument("--emotion", default="neutral", choices=EMOTIONS)
    parser.add_argument("--emotion-strength", type=float, default=1.0)
    parser.add_argument("--speed", type=float, default=1.0)
    parser.add_argument("--sentence-silence", type=float, default=0.15)
    parser.add_argument("--threads", type=int, default=0, help="0 = automatisch")
    parser.add_argument("--debug", action="store_true")
    return parser.parse_args(argv)


async def main():
    args = parse_args()
    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    engine = KartoffelEngine(args.model_dir, args.threads)
    if args.voice not in engine.voices:
        raise SystemExit(f"Unbekannte Stimme {args.voice!r}. Verfügbar: {', '.join(engine.voices)}")

    # Ein Probesatz lädt Wörterbuch und Modell vor, damit die erste Ansage schnell kommt.
    engine.synthesize("Bereit.", args.voice)

    defaults = Defaults(args.voice, args.emotion, args.emotion_strength, args.speed, args.sentence_silence)
    server = AsyncServer.from_uri(args.uri)
    _LOGGER.info("Kartoffel TTS %s bereit auf %s (Stimme %s)", __version__, args.uri, args.voice)
    await server.run(partial(
        KartoffelHandler, engine, build_info(engine.voices).event(), defaults, asyncio.Lock()))


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
