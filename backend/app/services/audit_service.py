import json
import logging
from typing import Any, Callable, Optional

from app.core.exceptions import AuditNotFoundError, DomainError
from app.domain.interfaces.audit_repository import AuditRepository
from app.domain.interfaces.report_renderer import ReportRenderer
from app.utils.helpers import post_title

logger = logging.getLogger(__name__)

# Recebe a URL da imagem do post e devolve os bytes (ou lança DomainError).
ImageLoader = Callable[[str], bytes]


class AuditService:
    """Casos de uso: consulta do histórico de auditorias e geração do laudo."""

    def __init__(
        self,
        repository: AuditRepository,
        renderer: Optional[ReportRenderer] = None,
        image_loader: Optional[ImageLoader] = None,
    ):
        self._repository = repository
        self._renderer = renderer
        self._image_loader = image_loader

    def list_audits(self, user_id: int, skip: int, limit: int) -> list[Any]:
        return self._repository.list(user_id, skip, limit)

    def get_audit(self, user_id: int, audit_id: int) -> Any:
        record = self._repository.get(user_id, audit_id)
        if not record:
            raise AuditNotFoundError("Auditoria não encontrada")
        return record

    def build_report(self, user_id: int, audit_id: int) -> tuple[bytes, str]:
        """Gera o laudo da auditoria. Devolve (conteúdo, nome do arquivo)."""
        if not self._renderer:
            raise RuntimeError("Gerador de laudo não configurado")
        audit = self.get_audit(user_id, audit_id)
        try:
            result = json.loads(audit.result_json or "{}")
        except ValueError:
            result = {}
        if not isinstance(result, dict):
            result = {}
        result.setdefault("summary", audit.summary)

        content = self._renderer.render(
            audit_id=audit.id,
            title=post_title(audit.raw_content) or "Post do Instagram",
            target_url=audit.target_url,
            platform=audit.platform or "instagram",
            created_at=audit.created_at,
            result=result,
            image=self._load_image(result.get("display_url")),
        )
        return content, f"laudo-moderaai-{audit.id}.pdf"

    def _load_image(self, url: Optional[str]) -> Optional[bytes]:
        # A imagem é opcional: links do CDN expiram, e o laudo sai sem ela.
        if not url or not self._image_loader:
            return None
        try:
            return self._image_loader(url)
        except DomainError:
            logger.info("Laudo: imagem do post indisponível; gerando sem imagem")
            return None
