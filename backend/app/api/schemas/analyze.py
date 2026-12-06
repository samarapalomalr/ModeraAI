from pydantic import BaseModel, Field, computed_field
from typing import Dict, List, Optional
from datetime import datetime

from app.utils.helpers import post_title


# -----------------------------
# REQUEST
# -----------------------------
class AnalyzeRequest(BaseModel):
    post_url: str
    platform: Optional[str] = "instagram"


# -----------------------------
# METRICS
# -----------------------------
class Metrics(BaseModel):
    likes: int = 0
    comments: int = 0


class OffensiveComment(BaseModel):
    text: str
    category: str   # chave de RISK_CATEGORIES (hate_speech, violence, ...)
    reason: str


# -----------------------------
# RESPONSE
# -----------------------------
class AnalyzeResponse(BaseModel):
    audit_id: Optional[int] = None      # id no histórico (usado para baixar o laudo em PDF)
    metrics: Metrics
    display_url: Optional[str] = None
    media_type: str = "imagem"          # imagem, video ou carrossel
    engagement_score: float
    viral_classification: str
    content_type: str
    sentiment: str
    age_rating: str = "Indeterminado"   # Livre, 10+, 12+, 14+, 16+, 18+
    toxicity_score: Optional[float] = None       # 0-100, estimado pela IA (None se a IA falhar)
    harm_classification: str = "Indeterminado"   # Sem Risco, Baixo, Moderado, Alto, Crítico
    categories: Dict[str, str] = {}     # categoria -> Nenhum, Baixo, Moderado, Alto ({} se a IA falhar)
    offensive_comments: List[OffensiveComment] = []
    ai_failed: bool = False             # True quando a IA não conseguiu analisar
    summary: Optional[str] = "Resumo não disponível."
    insights: List[str]
    recommendations: List[str]


class AuditHistoryItem(BaseModel):
    id: int
    platform: str
    target_url: Optional[str] = None
    compliance_score: Optional[int] = None
    summary: Optional[str] = None
    status: str
    created_at: datetime
    # A legenda só é usada para gerar o título; não vai na resposta da lista.
    raw_content: Optional[str] = Field(default=None, exclude=True)

    @computed_field
    @property
    def title(self) -> Optional[str]:
        return post_title(self.raw_content)

    class Config:
        from_attributes = True


class AuditDetailResponse(AuditHistoryItem):
    raw_content: Optional[str] = None
    result_json: str
