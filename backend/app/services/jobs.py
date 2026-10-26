"""Run blocking analysis work off the event loop, with a cap on concurrent jobs."""
import asyncio
from typing import Callable, TypeVar

from fastapi.concurrency import run_in_threadpool

from app.config import get_settings

T = TypeVar("T")
_semaphore = asyncio.Semaphore(get_settings().max_concurrent_analyses)


async def run_limited(fn: Callable[..., T], *args) -> T:
    async with _semaphore:
        return await run_in_threadpool(fn, *args)
