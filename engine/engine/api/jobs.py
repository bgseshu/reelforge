"""Background job runner with live progress.

Renders are CPU-heavy, so jobs run one at a time in a worker thread (queued
jobs wait their turn). Progress is pushed to WebSocket subscribers.
"""

from __future__ import annotations

import asyncio
import logging
import threading
import time
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass, field
from typing import Callable

log = logging.getLogger(__name__)


@dataclass
class Job:
    id: str
    kind: str
    project_id: str | None
    status: str = "queued"  # queued | running | done | error
    progress: float = 0.0
    message: str = "Waiting in queue"
    error: str | None = None
    created: float = field(default_factory=time.time)
    log: list[str] = field(default_factory=list)

    def public(self) -> dict:
        d = asdict(self)
        d["log"] = self.log[-20:]
        return d


class JobManager:
    def __init__(self) -> None:
        self.jobs: dict[str, Job] = {}
        self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="render")
        self._subs: dict[str, set[asyncio.Queue]] = {}
        self._lock = threading.Lock()
        self.loop: asyncio.AbstractEventLoop | None = None

    def submit(self, kind: str, project_id: str | None, fn: Callable[[Callable[[float, str], None]], None]) -> Job:
        job = Job(id=uuid.uuid4().hex[:12], kind=kind, project_id=project_id)
        self.jobs[job.id] = job

        def progress(pct: float, msg: str) -> None:
            job.progress = round(max(job.progress, min(100.0, pct)), 1)
            job.message = msg
            if not job.log or job.log[-1] != msg:
                job.log.append(msg)
            self._publish(job)

        def runner() -> None:
            job.status = "running"
            self._publish(job)
            try:
                fn(progress)
                job.status, job.progress, job.message = "done", 100.0, "Done"
            except Exception as e:  # noqa: BLE001
                log.error("job %s failed: %s\n%s", job.id, e, traceback.format_exc())
                job.status, job.error, job.message = "error", str(e), "Failed"
            self._publish(job)

        self._pool.submit(runner)
        return job

    def active_for(self, project_id: str) -> Job | None:
        for j in self.jobs.values():
            if j.project_id == project_id and j.status in ("queued", "running"):
                return j
        return None

    # ---- live updates ----
    def subscribe(self, job_id: str) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=100)
        with self._lock:
            self._subs.setdefault(job_id, set()).add(q)
        return q

    def unsubscribe(self, job_id: str, q: asyncio.Queue) -> None:
        with self._lock:
            self._subs.get(job_id, set()).discard(q)

    def _publish(self, job: Job) -> None:
        if not self.loop:
            return
        data = job.public()
        with self._lock:
            queues = list(self._subs.get(job.id, ()))
        for q in queues:
            self.loop.call_soon_threadsafe(_put_latest, q, data)


def _put_latest(q: asyncio.Queue, data: dict) -> None:
    if q.full():
        try:
            q.get_nowait()
        except asyncio.QueueEmpty:
            pass
    q.put_nowait(data)


jobs = JobManager()
