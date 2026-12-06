from abc import ABC, abstractmethod
from datetime import datetime
from typing import Optional


class ReportRenderer(ABC):
    """Contrato para gerar o laudo de uma auditoria em um arquivo (ex.: PDF)."""

    @abstractmethod
    def render(
        self,
        *,
        audit_id: int,
        title: str,
        target_url: Optional[str],
        platform: str,
        created_at: datetime,
        result: dict,
        image: Optional[bytes] = None,
    ) -> bytes: ...
