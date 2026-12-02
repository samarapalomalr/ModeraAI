import logging
from urllib.parse import urlparse

import requests

from app.core.exceptions import InvalidMediaURLError, MediaUnavailableError
from app.utils.helpers import host_matches

logger = logging.getLogger(__name__)

# Apenas CDNs do Instagram/Meta (evita SSRF e uso como proxy aberto).
ALLOWED_HOST_SUFFIXES = ("cdninstagram.com", "fbcdn.net")
MAX_IMAGE_BYTES = 10 * 1024 * 1024


class MediaService:
    """Baixa a imagem do post no servidor, contornando o bloqueio de hotlink do CDN."""

    @staticmethod
    def _validate(url: str) -> None:
        parsed = urlparse(url)
        host = (parsed.hostname or "").lower()
        if parsed.scheme != "https" or not host_matches(host, ALLOWED_HOST_SUFFIXES):
            logger.info("Media: host bloqueado pela allowlist: %r (scheme=%s)", host, parsed.scheme)
            raise InvalidMediaURLError("URL de imagem não permitida.")

    def fetch_image(self, url: str) -> tuple[bytes, str]:
        self._validate(url)
        try:
            res = requests.get(
                url, timeout=10, headers={"User-Agent": "Mozilla/5.0"}, allow_redirects=False, stream=True
            )
        except requests.RequestException as e:
            logger.warning("Media: erro de rede ao baixar imagem: %s", type(e).__name__)
            raise MediaUnavailableError("Falha ao baixar imagem.")

        with res:
            mime = res.headers.get("Content-Type", "").split(";")[0]
            if res.status_code != 200 or not mime.startswith("image/"):
                logger.info("Media: CDN respondeu status=%s content-type=%r", res.status_code, mime)
                raise MediaUnavailableError("Imagem indisponível ou expirada.")

            # Lê em blocos e para assim que passar do limite (não baixa arquivos enormes inteiros).
            chunks, size = [], 0
            try:
                for chunk in res.iter_content(64 * 1024):
                    size += len(chunk)
                    if size > MAX_IMAGE_BYTES:
                        raise MediaUnavailableError("Imagem muito grande.")
                    chunks.append(chunk)
            except requests.RequestException:
                raise MediaUnavailableError("Falha ao baixar imagem.")
        return b"".join(chunks), mime
