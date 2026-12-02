import logging

import requests

from app.core.exceptions import PostDataUnavailableError
from app.domain.interfaces.post_scraper import PostScraper

# Endpoint do Apify Instagram Scraper
APIFY_URL = "https://api.apify.com/v2/acts/apify~instagram-scraper/run-sync-get-dataset-items"

MAX_COMMENTS_FOR_AI = 30

logger = logging.getLogger(__name__)


def _safe_int(value) -> int:
    """Converte para int. O Apify devolve -1 quando o dado está oculto; tratamos como 0."""
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def _extract_top_comments(post: dict) -> list[dict]:
    """
    Pega os comentários que o Apify devolve em 'latestComments' e ordena
    pelos mais curtidos. Mantém só o necessário para a análise da IA.
    """
    raw = post.get("latestComments") or []
    if not isinstance(raw, list):
        return []

    comments = []
    for c in raw:
        if not isinstance(c, dict):
            continue
        text = (c.get("text") or "").strip()
        if not text:
            continue
        comments.append(
            {
                "text": text,
                "owner": c.get("ownerUsername") or "",
                "likes": _safe_int(c.get("likesCount")),
            }
        )

    comments.sort(key=lambda c: c["likes"], reverse=True)
    return comments[:MAX_COMMENTS_FOR_AI]


class ApifyPostScraper(PostScraper):
    """Coleta dados de posts do Instagram via Apify."""

    def __init__(self, api_key: str | None):
        self._api_key = api_key

    def fetch_post(self, url: str) -> dict:
        """
        Busca dados do Instagram via Apify.
        Captura a imagem de exibição e os comentários para a análise multimodal da IA.
        """

        if not self._api_key:
            raise PostDataUnavailableError("Coleta de dados indisponível: APIFY_API_KEY não configurada.")

        # Payload otimizado para um post específico
        payload = {
            "directUrls": [url],
            "resultsType": "posts",
            "resultsLimit": 1,
        }

        # O token vai no header (e não na query string) para nunca aparecer
        # em mensagens de erro, logs de proxy ou respostas da API.
        try:
            response = requests.post(
                APIFY_URL,
                json=payload,
                headers={"Authorization": f"Bearer {self._api_key}"},
                timeout=60,
            )
        except requests.exceptions.RequestException as e:
            logger.warning("Falha de rede ao acessar o Apify: %s", type(e).__name__)
            raise PostDataUnavailableError("Não foi possível acessar o serviço de coleta do Instagram.")

        if not response.ok:
            logger.warning("Apify respondeu status=%s", response.status_code)
            raise PostDataUnavailableError("O serviço de coleta do Instagram retornou um erro.")

        try:
            data = response.json()
        except ValueError:
            raise PostDataUnavailableError("Resposta inválida do serviço de coleta do Instagram.")

        if not isinstance(data, list) or not data or not isinstance(data[0], dict) or data[0].get("error"):
            raise PostDataUnavailableError(
                "Post não encontrado. Verifique se o link está correto e se a publicação é pública."
            )

        post = data[0]

        return {
            "caption": post.get("caption", "") or "",
            "likes": _safe_int(post.get("likesCount")),
            "comments": _safe_int(post.get("commentsCount")),
            "hashtags": post.get("hashtags", []) or [],
            "display_url": post.get("displayUrl") or (post.get("images") or [None])[0],
            # Campos usados pela IA para inferir o contexto do post
            "top_comments": _extract_top_comments(post),
            "owner": post.get("ownerUsername") or post.get("ownerFullName") or "",
            "type": post.get("type") or post.get("productType") or "",
            "alt": post.get("alt") or "",
        }
