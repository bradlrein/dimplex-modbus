"""Runtime statistics for completed coordinator polling cycles."""
from datetime import datetime, timezone
import logging
from time import perf_counter

_LOGGER = logging.getLogger(__name__)


class CommunicationStatistics:
    def __init__(self):
        self.successful = 0
        self.failed = 0
        self.consecutive_failures = 0
        self.last_duration_ms = None
        self.min_duration_ms = None
        self.max_duration_ms = None
        self._total_duration_ms = 0.0
        self.last_success = None
        self.last_error_type = None
        self._listeners = set()

    def add_listener(self, listener):
        self._listeners.add(listener)
        return lambda: self._listeners.discard(listener)

    def _notify(self):
        for listener in tuple(self._listeners):
            try:
                listener()
            except Exception:
                _LOGGER.exception("Error updating communication diagnostics")

    def record_success(self, elapsed_ms):
        self.successful += 1
        self.consecutive_failures = 0
        self.last_duration_ms = elapsed_ms
        self._total_duration_ms += elapsed_ms
        self.min_duration_ms = (elapsed_ms if self.min_duration_ms is None
                                else min(self.min_duration_ms, elapsed_ms))
        self.max_duration_ms = (elapsed_ms if self.max_duration_ms is None
                                else max(self.max_duration_ms, elapsed_ms))
        self.last_success = datetime.now(timezone.utc)
        self._notify()

    def record_failure(self, error):
        self.failed += 1
        self.consecutive_failures += 1
        # Never export exception messages: they may contain addresses.
        self.last_error_type = type(error).__name__
        self._notify()

    def snapshot(self):
        total = self.successful + self.failed
        return {
            "communication_status": ("offline" if self.consecutive_failures
                                     else "online" if self.successful else None),
            "poll_duration": self.last_duration_ms,
            "poll_duration_average": (self._total_duration_ms / self.successful
                                      if self.successful else None),
            "poll_duration_min": self.min_duration_ms,
            "poll_duration_max": self.max_duration_ms,
            "poll_successful": self.successful,
            "poll_failed": self.failed,
            "poll_success_rate": 100 * self.successful / total if total else None,
            "poll_consecutive_failures": self.consecutive_failures,
            "poll_last_success": self.last_success,
            "poll_last_error": self.last_error_type,
        }

    async def poll(self, reader, disconnect, communication_errors):
        """Record one complete update. Never retry a write or swallow cancellation."""
        start = perf_counter()
        try:
            data = await reader()
        except Exception as error:
            cause = (error if isinstance(error, communication_errors)
                     else error.__cause__ or error)
            self.record_failure(cause)
            if isinstance(cause, communication_errors):
                try:
                    await disconnect()
                except Exception:
                    # Do not mask the original update failure.
                    _LOGGER.debug("Modbus disconnect failed", exc_info=True)
            raise
        self.record_success((perf_counter() - start) * 1000)
        return data
