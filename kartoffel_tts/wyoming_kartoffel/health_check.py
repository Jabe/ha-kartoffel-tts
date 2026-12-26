"""Healthcheck: fragt den Server nach seinen Infos."""

import asyncio
import sys

from wyoming.client import AsyncClient
from wyoming.info import Describe, Info


async def check(uri):
    async with AsyncClient.from_uri(uri) as client:
        await client.write_event(Describe().event())
        event = await client.read_event()
        return event is not None and Info.is_type(event.type)


if __name__ == "__main__":
    try:
        ok = asyncio.run(asyncio.wait_for(check("tcp://127.0.0.1:10200"), 10))
    except (OSError, asyncio.TimeoutError):
        ok = False
    sys.exit(0 if ok else 1)
