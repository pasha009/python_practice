import asyncio
import logging
from collections import defaultdict
from datetime import datetime, timedelta
from typing import List

logger = logging.getLogger(__name__)


class AnalyticsService:
    """Tracks post views and surfaces trending/popular content."""

    def __init__(self) -> None:
        self._views: dict[str, List[datetime]] = defaultdict(list)
        self._lock = asyncio.Lock()

    async def record_view(self, post_id: str) -> None:
        async with self._lock:
            self._views[post_id].append(datetime.utcnow())
            logger.debug("View recorded for post %s", post_id)

    async def get_view_count(self, post_id: str, since_hours: int = 24) -> int:
        cutoff = datetime.utcnow() - timedelta(hours=since_hours)
        async with self._lock:
            return sum(1 for ts in self._views.get(post_id, []) if ts >= cutoff)

    async def get_popular_posts(
        self, top_n: int = 10, since_hours: int = 24
    ) -> List[dict]:
        cutoff = datetime.utcnow() - timedelta(hours=since_hours)
        async with self._lock:
            counts = {
                post_id: sum(1 for ts in timestamps if ts >= cutoff)
                for post_id, timestamps in self._views.items()
            }
        ranked = sorted(counts.items(), key=lambda x: x[1], reverse=True)[:top_n]
        return [{"post_id": pid, "views": count} for pid, count in ranked if count > 0]

    async def purge_old_views(self, older_than_hours: int = 168) -> int:
        """Remove view records older than *older_than_hours* to control memory use."""
        cutoff = datetime.utcnow() - timedelta(hours=older_than_hours)
        removed = 0
        async with self._lock:
            for post_id in list(self._views.keys()):
                before = len(self._views[post_id])
                self._views[post_id] = [ts for ts in self._views[post_id] if ts >= cutoff]
                removed += before - len(self._views[post_id])
                if not self._views[post_id]:
                    del self._views[post_id]
        logger.info("Purged %d old view records", removed)
        return removed
