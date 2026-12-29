"""Thread-safe, low-cardinality in-process HTTP request metrics."""
from __future__ import annotations

from collections import Counter
import threading
import time
from typing import Any


class MetricsRegistry:
    """Track aggregate request counts and latency without storing request data.

    Metric labels are restricted to HTTP methods and response status codes.
    Paths, query strings, client addresses, and request bodies are deliberately
    excluded to avoid collecting sensitive data and unbounded label cardinality.
    """

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._started_at = time.monotonic()
        self._requests_total = 0
        self._requests_in_flight = 0
        self._requests_without_response = 0
        self._requests_by_method: Counter[str] = Counter()
        self._responses_by_status: Counter[str] = Counter()
        self._duration_total_ms = 0.0

    def start_request(self) -> float:
        """Mark a request as in flight and return its monotonic start time."""
        started_at = time.monotonic()
        with self._lock:
            self._requests_in_flight += 1
        return started_at

    def finish_request(self, method: str | None, status: int, started_at: float) -> None:
        """Record a completed request; status zero denotes no HTTP response."""
        elapsed_ms = max(0.0, (time.monotonic() - started_at) * 1000.0)
        normalized_method = (method or "UNKNOWN").upper()
        with self._lock:
            self._requests_in_flight = max(0, self._requests_in_flight - 1)
            self._requests_total += 1
            self._requests_by_method[normalized_method] += 1
            if status > 0:
                self._responses_by_status[str(status)] += 1
            else:
                self._requests_without_response += 1
            self._duration_total_ms += elapsed_ms

    def snapshot(self) -> dict[str, Any]:
        """Return a consistent, JSON-safe snapshot of aggregate counters."""
        now = time.monotonic()
        with self._lock:
            total = self._requests_total
            duration_total = self._duration_total_ms
            return {
                "uptime_seconds": round(max(0.0, now - self._started_at), 3),
                "requests_total": total,
                "requests_in_flight": self._requests_in_flight,
                "requests_without_response": self._requests_without_response,
                "requests_by_method": dict(sorted(self._requests_by_method.items())),
                "responses_by_status": dict(sorted(self._responses_by_status.items())),
                "duration_total_ms": round(duration_total, 3),
                "average_duration_ms": round(duration_total / total, 3) if total else 0.0,
            }
