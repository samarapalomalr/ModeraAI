"""Normalização e validação dos campos retornados pela IA (sem I/O)."""
import re
from difflib import SequenceMatcher

VALID_AGE_RATINGS = ["Livre", "10+", "12+", "14+", "16+", "18+"]


def normalize_age_rating(value) -> str:
    """Garante que a faixa etária seja um dos valores válidos."""
    text = str(value or "").strip().lower()
    if text in ("livre", "l", "todos", "0+"):
        return "Livre"
    match = re.search(r"\d+", text)
    if match:
        n = int(match.group(0))
        for rating, limit in (("10+", 10), ("12+", 12), ("14+", 14), ("16+", 16), ("18+", 18)):
            if n <= limit:
                return rating
        return "18+"
    return "Indeterminado"


# -----------------------------
# TOXICIDADE E RISCO
# -----------------------------
VALID_HARM = {"sem risco": "Sem Risco", "baixo": "Baixo", "moderado": "Moderado", "alto": "Alto", "crítico": "Crítico", "critico": "Crítico"}


def normalize_toxicity(value):
    """Número entre 0 e 100 (arredondado), ou None se inválido."""
    try:
        n = float(str(value).replace("%", "").replace(",", ".").strip())
    except (TypeError, ValueError):
        return None
    return round(min(max(n, 0.0), 100.0), 2)


def normalize_harm(value) -> str:
    return VALID_HARM.get(str(value or "").strip().lower(), "Indeterminado")


# -----------------------------
# DETECÇÃO DE CÓPIA DA LEGENDA
# -----------------------------
def _normalize(text: str) -> str:
    text = re.sub(r"#\w+|http\S+", "", text or "")
    text = re.sub(r"[^\w\s]", "", text.lower())
    return re.sub(r"\s+", " ", text).strip()


def is_copy_of_caption(summary: str, caption: str) -> bool:
    """True se o resumo é praticamente a legenda (cópia ou paráfrase muito próxima)."""
    s, c = _normalize(summary), _normalize(caption)
    if not s or not c:
        return False
    if c in s or s in c:
        return True
    return SequenceMatcher(None, s, c).ratio() > 0.75


# -----------------------------
# CATEGORIAS DE RISCO
# -----------------------------
# Chaves estáveis (usadas no JSON e no frontend) -> descrição para o prompt.
RISK_CATEGORIES = {
    "hate_speech": "discurso de ódio / preconceito (raça, religião, gênero, orientação, origem etc.)",
    "violence": "violência, ameaças ou incentivo a agressão",
    "harassment": "assédio, bullying ou ataques pessoais",
    "sexual": "conteúdo sexual ou nudez",
    "profanity": "palavrões e linguagem ofensiva",
    "misinformation": "desinformação nociva",
}
CATEGORY_LEVELS = ["Nenhum", "Baixo", "Moderado", "Alto"]
_LEVEL_ALIASES = {
    "nenhum": "Nenhum", "nenhuma": "Nenhum", "none": "Nenhum", "não": "Nenhum", "nao": "Nenhum", "false": "Nenhum", "0": "Nenhum",
    "baixo": "Baixo", "baixa": "Baixo", "low": "Baixo",
    "moderado": "Moderado", "moderada": "Moderado", "médio": "Moderado", "medio": "Moderado", "medium": "Moderado", "true": "Moderado",
    "alto": "Alto", "alta": "Alto", "high": "Alto", "crítico": "Alto", "critico": "Alto",
}


def normalize_level(value) -> str:
    if isinstance(value, bool):
        return "Moderado" if value else "Nenhum"
    return _LEVEL_ALIASES.get(str(value or "").strip().lower(), "Nenhum")


def normalize_categories(raw) -> dict[str, str]:
    """Sempre devolve todas as categorias conhecidas, com um nível válido."""
    raw = raw if isinstance(raw, dict) else {}
    return {key: normalize_level(raw.get(key)) for key in RISK_CATEGORIES}


def normalize_category_key(value) -> str:
    key = str(value or "").strip().lower()
    return key if key in RISK_CATEGORIES else "profanity"


# -----------------------------
# COMENTÁRIOS OFENSIVOS
# -----------------------------
MAX_OFFENSIVE_COMMENTS = 8


def normalize_offensive_comments(raw, comments: list[str]) -> list[dict]:
    """Converte a lista da IA (índices dos comentários enviados) em comentários reais.

    A IA responde só com o índice; o texto vem da nossa lista. Assim ela não
    consegue inventar comentários que não existem no post.
    """
    if not isinstance(raw, list):
        return []
    result, seen = [], set()
    for item in raw:
        if not isinstance(item, dict):
            continue
        try:
            index = int(item.get("index"))
        except (TypeError, ValueError):
            continue
        # O prompt numera a partir de 1.
        if not 1 <= index <= len(comments) or index in seen:
            continue
        seen.add(index)
        reason = str(item.get("reason") or "").strip()[:240]
        result.append(
            {
                "text": comments[index - 1],
                "category": normalize_category_key(item.get("category")),
                "reason": reason or "Comentário sinalizado pela IA.",
            }
        )
        if len(result) >= MAX_OFFENSIVE_COMMENTS:
            break
    return result


# -----------------------------
# TIPO DE MÍDIA
# -----------------------------
def normalize_media_type(value) -> str:
    """Tipos do Apify: Image, Video, Sidecar (carrossel)."""
    text = str(value or "").strip().lower()
    if "video" in text or "clip" in text or "reel" in text:
        return "video"
    if "sidecar" in text or "carousel" in text or "album" in text:
        return "carrossel"
    return "imagem"
