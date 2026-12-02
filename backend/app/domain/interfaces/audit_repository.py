from abc import ABC, abstractmethod
from typing import Any, Optional


class AuditRepository(ABC):
    """Contrato de leitura do histórico de auditorias."""

    @abstractmethod
    def list(self, user_id: int, skip: int, limit: int) -> list[Any]: ...

    @abstractmethod
    def get(self, user_id: int, audit_id: int) -> Optional[Any]: ...

    @abstractmethod
    def save(
        self,
        user_id: Optional[int],
        platform: str,
        target_url: str,
        raw_content: Optional[str],
        summary: Optional[str],
        compliance_score: Optional[int],
        result_json: str,
        status: str = "COMPLETED",
    ) -> Any: ...
