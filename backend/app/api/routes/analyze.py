import logging

from fastapi import APIRouter, Depends, HTTPException, Query, Response

from app.api.auth_deps import get_current_user
from app.api.schemas.analyze import (
    AnalyzeRequest,
    AnalyzeResponse,
    AuditDetailResponse,
    AuditHistoryItem,
)
from app.core.dependencies import get_analysis_service, get_audit_service
from app.core.exceptions import (
    AuditNotFoundError,
    InvalidPostURLError,
    PostDataUnavailableError,
)
from app.services.analysis_service import AnalysisService
from app.services.audit_service import AuditService

logger = logging.getLogger(__name__)

router = APIRouter()


@router.post("/analyze", response_model=AnalyzeResponse)
def analyze_post(
    request: AnalyzeRequest,
    user=Depends(get_current_user),
    service: AnalysisService = Depends(get_analysis_service),
):
    try:
        return service.analyze_post(request.post_url, request.platform or "instagram", user_id=user.id)
    except InvalidPostURLError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except PostDataUnavailableError as e:
        # Falha no serviço externo de coleta (Apify): 502 Bad Gateway.
        raise HTTPException(status_code=502, detail=str(e))
    except Exception:
        # Nunca devolve str(e) ao cliente: pode conter URLs, chaves ou detalhes internos.
        logger.exception("Erro inesperado na análise")
        raise HTTPException(status_code=500, detail="Erro interno na análise. Tente novamente mais tarde.")


@router.get("/audits", response_model=list[AuditHistoryItem])
def list_audits(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    user=Depends(get_current_user),
    service: AuditService = Depends(get_audit_service),
):
    """Retorna a lista paginada de auditorias do usuário logado."""
    return service.list_audits(user.id, skip, limit)


@router.get("/audits/{audit_id}", response_model=AuditDetailResponse)
def get_audit(
    audit_id: int,
    user=Depends(get_current_user),
    service: AuditService = Depends(get_audit_service),
):
    """Retorna os detalhes completos de uma auditoria do usuário logado."""
    try:
        return service.get_audit(user.id, audit_id)
    except AuditNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get(
    "/audits/{audit_id}/report.pdf",
    response_class=Response,
    responses={200: {"content": {"application/pdf": {}}, "description": "Laudo da auditoria em PDF"}},
)
def get_audit_report(
    audit_id: int,
    user=Depends(get_current_user),
    service: AuditService = Depends(get_audit_service),
):
    """Gera o laudo da auditoria em PDF (só para o dono da auditoria)."""
    try:
        content, filename = service.build_report(user.id, audit_id)
    except AuditNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception:
        logger.exception("Erro ao gerar o laudo em PDF")
        raise HTTPException(status_code=500, detail="Não foi possível gerar o laudo. Tente novamente.")
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"', "Cache-Control": "no-store"},
    )
