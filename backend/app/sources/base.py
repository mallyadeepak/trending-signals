from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class RawTopic:
    source_name: str
    raw_text: str
    collected_at: datetime
    url: str | None = None
    score: int = 0
    comment_count: int = 0
    metadata: dict = field(default_factory=dict)


class BaseSource(ABC):
    name: str  # must be set on subclass

    @abstractmethod
    async def fetch(self) -> list[RawTopic]:
        """Fetch trending topics from this source."""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Return True if source is reachable and auth is valid."""
        ...

    def get_schedule_interval_seconds(self) -> int:
        """Override to customize fetch cadence per source."""
        return 900  # 15 minutes default
