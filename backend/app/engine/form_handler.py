import asyncio
import random

async def human_delay(min_ms=300, max_ms=800):
    await asyncio.sleep(random.randint(min_ms, max_ms) / 1000)
