"""LOT 4 — limite proactive de débit de l'assistant d'explication.

Deux fenêtres glissantes par utilisateur : minute et jour. Le compteur est en
mémoire du processus ; il protège un déploiement mono-worker et reste un filet
de sécurité, pas une garantie distribuée. Une limite dépassée renvoie 429 avant
tout appel fournisseur, avec ``Retry-After``.
"""
from __future__ import annotations

import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from threading import Lock

from app.config import settings


class SlidingWindowLimiter:
    def __init__(self, per_minute: int, per_day: int):
        self.per_minute = max(0, int(per_minute))
        self.per_day = max(0, int(per_day))
        self._events: dict[str, deque[float]] = defaultdict(deque)
        self._lock = Lock()

    def _retry_after_day(self, now: float) -> int:
        current = datetime.fromtimestamp(now, tz=timezone.utc)
        tomorrow = (current + timedelta(days=1)).replace(
            hour=0, minute=0, second=0, microsecond=0
        )
        return max(1, int((tomorrow - current).total_seconds()))

    def hit(self, key: str, *, now: float | None = None) -> int | None:
        """Enregistre une requête et retourne le délai d'attente si refusée."""
        moment = time.time() if now is None else now
        with self._lock:
            events = self._events[key]
            minute_floor = moment - 60
            day_floor = moment - 86400
            while events and events[0] < day_floor:
                events.popleft()

            minute_count = sum(1 for stamp in events if stamp >= minute_floor)
            day_count = len(events)

            if self.per_minute and minute_count >= self.per_minute:
                oldest_minute = next(stamp for stamp in events if stamp >= minute_floor)
                return max(1, int(60 - (moment - oldest_minute)) + 1)
            if self.per_day and day_count >= self.per_day:
                return self._retry_after_day(moment)

            events.append(moment)
            return None

    def reset(self) -> None:
        with self._lock:
            self._events.clear()


_limiter: SlidingWindowLimiter | None = None
_limiter_config: tuple[int, int] | None = None


def _get_limiter(config=settings) -> SlidingWindowLimiter:
    global _limiter, _limiter_config
    wanted = (config.ai_rate_limit_per_minute, config.ai_rate_limit_per_day)
    if _limiter is None or _limiter_config != wanted:
        _limiter = SlidingWindowLimiter(*wanted)
        _limiter_config = wanted
    return _limiter


def check_ai_rate_limit(user_id, config=settings) -> int | None:
    return _get_limiter(config).hit(str(user_id))


def reset_ai_rate_limits() -> None:
    """Utilisé par les tests et après un changement de configuration."""
    global _limiter, _limiter_config
    if _limiter is not None:
        _limiter.reset()
    _limiter = None
    _limiter_config = None
