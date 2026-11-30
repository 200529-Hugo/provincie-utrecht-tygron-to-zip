"""Houd per export bij welke stap bezig is, zodat de browser de voortgang kan tonen."""

from __future__ import annotations

import re
import threading
import time
from collections.abc import Callable, Iterator
from contextlib import contextmanager

STEPS: tuple[tuple[str, str], ...] = (
    ('source', 'Brongegevens ophalen'),
    ('prepare', 'Dossier voorbereiden'),
    ('tables', 'Bronbestanden en tabellen schrijven'),
    ('rasters', 'Rasters ophalen'),
    ('geopackage', 'GeoPackage maken'),
    ('report', 'Rapport schrijven'),
    ('validation', 'Dossier controleren'),
    ('package', 'Manifest en ZIP maken'),
)
STEP_LABELS = dict(STEPS)
STEP_ORDER = {key: index for index, (key, _) in enumerate(STEPS)}
JOB_PATTERN = re.compile(r'[0-9a-f]{16,64}')
JOB_LIFETIME = 3600

ProgressCallback = Callable[[str], None]


class ExportStepError(Exception):
    """Een onverwachte fout tijdens een exportstap, met de naam van die stap."""

    def __init__(self, step: str, cause: BaseException):
        super().__init__(step)
        self.step = step
        self.cause = cause

    @property
    def label(self) -> str:
        return STEP_LABELS.get(self.step, self.step)

    @property
    def code(self) -> str:
        return f'SD-EXPORT-{self.step.upper()}-{type(self.cause).__name__}'


@contextmanager
def export_step(step: str, progress: ProgressCallback | None = None) -> Iterator[None]:
    """Meld de stap en geef onverwachte fouten door met de naam van de stap.

    Invoerfouten (ValueError) hebben al een eigen melding en gaan ongewijzigd door.
    """
    if progress:
        progress(step)
    try:
        yield
    except (ValueError, ExportStepError):
        raise
    except Exception as error:
        raise ExportStepError(step, error) from error


class ProgressRegistry:
    """Bewaart de actieve stap per export-ID in het geheugen van de server."""

    def __init__(self, lifetime: int = JOB_LIFETIME):
        self.lifetime = lifetime
        self._jobs: dict[str, dict] = {}
        self._lock = threading.Lock()

    @staticmethod
    def valid(job_id: str) -> bool:
        return bool(JOB_PATTERN.fullmatch(job_id or ''))

    def update(self, job_id: str, step: str) -> None:
        if not self.valid(job_id):
            return
        now = time.monotonic()
        with self._lock:
            self._prune(now)
            job = self._jobs.setdefault(job_id, {'started': now, 'status': 'running'})
            job.update(step=step, updated=now)

    def finish(self, job_id: str, status: str) -> None:
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id].update(status=status, updated=time.monotonic())

    def callback(self, job_id: str) -> ProgressCallback | None:
        if not self.valid(job_id):
            return None
        return lambda step: self.update(job_id, step)

    def get(self, job_id: str) -> dict:
        now = time.monotonic()
        with self._lock:
            self._prune(now)
            job = self._jobs.get(job_id)
            if job is None:
                return {'status': 'unknown', 'step': '', 'index': 0, 'elapsed': 0}
            step = job.get('step', '')
            return {'status': job['status'], 'step': step, 'index': STEP_ORDER.get(step, 0) + 1,
                    'elapsed': int(now - job['started'])}

    def _prune(self, now: float) -> None:
        for key in [key for key, job in self._jobs.items() if now - job['updated'] > self.lifetime]:
            del self._jobs[key]


EXPORT_PROGRESS = ProgressRegistry()
