import json
import logging
import time
from typing import Optional

from app.core.exceptions import InvalidPostURLError, PostDataUnavailableError
from app.domain.interfaces.audit_repository import AuditRepository
from app.domain.interfaces.content_analyzer import ContentAnalyzer
from app.domain.interfaces.post_scraper import PostScraper
from app.domain.interfaces.result_cache import ResultCache
from app.utils.helpers import validate_instagram_url

logger = logging.getLogger(__name__)

SUPPORTED_PLATFORMS = {"instagram"}


class AnalysisService:
    """Caso de uso: validar URL -> cache -> coletar post -> analisar com IA -> persistir auditoria.

    Depende apenas de abstrações (DIP) injetadas pelo construtor.
    """

    def __init__(
        self,
        scraper: PostScraper,
        analyzer: ContentAnalyzer,
        cache: ResultCache,
        audit_repository: Optional[AuditRepository] = None,
    ):
        self._scraper = scraper
        self._analyzer = analyzer
        self._cache = cache
        self._audit_repo = audit_repository

    def analyze_post(self, post_url: str, platform: str = "instagram", user_id: Optional[int] = None) -> dict:
        platform = (platform or "instagram").lower()
        if platform not in SUPPORTED_PLATFORMS:
            raise InvalidPostURLError("Plataforma ainda não suportada. Use um link do Instagram.")
        if not validate_instagram_url(post_url):
            raise InvalidPostURLError("URL inválida. Use um link do Instagram.")

        cache_key = post_url.strip().rstrip("/")
        cached = self._cache.get(cache_key)
        if cached:
            logger.info("Cache: resultado reaproveitado para %s", cache_key)
            result, caption = cached["result"], cached["caption"]
        else:
            t_start = time.time()
            post_data = self._scraper.fetch_post(post_url)
            t_scrape = time.time()

            if not post_data:
                raise PostDataUnavailableError("Não foi possível obter dados do Instagram.")

            result = self._analyzer.analyze(post_data)
            t_ai = time.time()
            caption = post_data.get("caption", "")

            logger.info(
                "Tempo: Apify %.1fs | IA %.1fs | Total %.1fs",
                t_scrape - t_start, t_ai - t_scrape, t_ai - t_start,
            )

            if not result.get("ai_failed"):
                self._cache.set(cache_key, {"result": result, "caption": caption})

        # Toda análise pedida pelo usuário entra no histórico dele (inclusive as do cache).
        audit_id = self._save_audit(user_id, platform, post_url, caption, result)
        # Cópia: o id é desta auditoria e não pode ir para o resultado guardado no cache.
        return {**result, "audit_id": audit_id}

    def _save_audit(
        self, user_id: Optional[int], platform: str, post_url: str, caption: str, result: dict
    ) -> Optional[int]:
        if not self._audit_repo:
            return None
        try:
            # compliance_score = inverso da toxicidade (100 - toxicidade)
            toxicity = result.get("toxicity_score")
            compliance_score = int(max(0, 100 - toxicity)) if toxicity is not None else None

            audit = self._audit_repo.save(
                user_id=user_id,
                platform=platform,
                target_url=post_url,
                raw_content=caption,
                summary=result.get("summary", ""),
                compliance_score=compliance_score,
                result_json=json.dumps(result, ensure_ascii=False),
                status="FAILED" if result.get("ai_failed") else "COMPLETED",
            )
            return getattr(audit, "id", None)
        except Exception:
            logger.exception("Falha ao salvar auditoria no histórico")
            return None
