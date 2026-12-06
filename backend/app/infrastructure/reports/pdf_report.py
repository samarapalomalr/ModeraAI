"""Gera o laudo de uma auditoria em PDF (ReportLab)."""
import io
import logging
import os
import unicodedata
from datetime import datetime, timedelta, timezone
from typing import Optional
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Image, KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.domain.interfaces.report_renderer import ReportRenderer

logger = logging.getLogger(__name__)

CATEGORY_LABELS = {
    "hate_speech": "Discurso de ódio",
    "violence": "Violência",
    "harassment": "Assédio / bullying",
    "sexual": "Conteúdo sexual",
    "profanity": "Linguagem ofensiva",
    "misinformation": "Desinformação",
}

INK = colors.HexColor("#1f2430")
MUTED = colors.HexColor("#5b6472")
LINE = colors.HexColor("#d5dae1")
SOFT = colors.HexColor("#f2f5f8")
BRAND = colors.HexColor("#4338ca")
TONES = {
    "ok": (colors.HexColor("#15803d"), colors.HexColor("#e9f7ee")),
    "warn": (colors.HexColor("#b45309"), colors.HexColor("#fff6e5")),
    "danger": (colors.HexColor("#b91c1c"), colors.HexColor("#fdecec")),
    "": (MUTED, SOFT),
}
# Horário de Brasília (sem horário de verão desde 2019)
BRT = timezone(timedelta(hours=-3), "BRT")
LEVEL_TONE = {"Nenhum": "", "Baixo": "ok", "Moderado": "warn", "Alto": "danger"}

# DejaVu cobre acentos e muitos símbolos; no Docker vem do pacote fonts-dejavu-core.
_FONT_DIRS = ["/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/dejavu", "/Library/Fonts", "C:/Windows/Fonts"]


def _register_fonts() -> tuple[str, str, Optional[set]]:
    for d in _FONT_DIRS:
        regular, bold = os.path.join(d, "DejaVuSans.ttf"), os.path.join(d, "DejaVuSans-Bold.ttf")
        if os.path.isfile(regular) and os.path.isfile(bold):
            try:
                pdfmetrics.registerFont(TTFont("Laudo", regular))
                pdfmetrics.registerFont(TTFont("Laudo-Bold", bold))
                pdfmetrics.registerFontFamily("Laudo", normal="Laudo", bold="Laudo-Bold")
                return "Laudo", "Laudo-Bold", set(pdfmetrics.getFont("Laudo").face.charToGlyph)
            except Exception:  # fonte corrompida: usa a padrão
                logger.exception("Falha ao carregar a fonte DejaVu; usando Helvetica")
    logger.warning("Fonte DejaVu não encontrada; o PDF usará Helvetica (sem alguns símbolos)")
    return "Helvetica", "Helvetica-Bold", None


FONT, FONT_BOLD, _GLYPHS = _register_fonts()


def clean(text) -> str:
    """Deixa só caracteres que a fonte consegue desenhar (emojis viram nada, 𝗗𝗜𝗔 vira DIA)."""
    text = unicodedata.normalize("NFKC", str(text or ""))
    if _GLYPHS is None:
        out = "".join(c for c in text if ord(c) < 256)
    else:
        out = "".join(c for c in text if c in "\n\t" or ord(c) in _GLYPHS)
    return " ".join(out.split())


def _p(text, style) -> Paragraph:
    return Paragraph(escape(clean(text)), style)


def status_of(harm, ai_failed) -> tuple[str, str, str]:
    """Mesmo critério do selo do frontend (ResultCard.jsx)."""
    h = str(harm or "").lower()
    if ai_failed or not h or h == "indeterminado":
        return "", "Análise indisponível", "A IA não concluiu a análise. Revise o post manualmente."
    if "sem" in h or h == "baixo":
        return "ok", "Conteúdo Seguro", "Nenhum risco relevante encontrado."
    if h == "moderado":
        return "warn", "Requer Atenção", "Há pontos que merecem revisão da moderação."
    return "danger", "Perigoso", "Conteúdo com risco alto. Ação de moderação recomendada."


def _fmt_int(value) -> str:
    try:
        return f"{int(value):,}".replace(",", ".")
    except (TypeError, ValueError):
        return "—"


class PdfReportRenderer(ReportRenderer):
    def __init__(self):
        self.s = {
            "brand": ParagraphStyle("brand", fontName=FONT_BOLD, fontSize=9, textColor=BRAND, leading=12),
            "title": ParagraphStyle("title", fontName=FONT_BOLD, fontSize=17, leading=22, textColor=INK, spaceAfter=3),
            "meta": ParagraphStyle("meta", fontName=FONT, fontSize=8.5, leading=12, textColor=MUTED),
            "h": ParagraphStyle("h", fontName=FONT_BOLD, fontSize=11.5, leading=15, textColor=INK, spaceBefore=12, spaceAfter=6),
            "body": ParagraphStyle("body", fontName=FONT, fontSize=9.5, leading=14, textColor=INK),
            "small": ParagraphStyle("small", fontName=FONT, fontSize=8, leading=11, textColor=MUTED),
            "cell": ParagraphStyle("cell", fontName=FONT, fontSize=8.8, leading=11.5, textColor=INK),
            "cellb": ParagraphStyle("cellb", fontName=FONT_BOLD, fontSize=8.8, leading=11.5, textColor=INK),
            "bullet": ParagraphStyle("bullet", fontName=FONT, fontSize=9.3, leading=13.5, textColor=INK,
                                     leftIndent=12, bulletIndent=2, spaceAfter=3),
            "quote": ParagraphStyle("quote", fontName=FONT, fontSize=9.3, leading=13, textColor=INK),
        }

    # ---------- blocos ----------
    def _status(self, result) -> Table:
        tone, label, text = status_of(result.get("harm_classification"), result.get("ai_failed"))
        fg, bg = TONES[tone]
        head = ParagraphStyle("st", parent=self.s["cellb"], fontSize=12, leading=15, textColor=fg)
        t = Table([[Paragraph(escape(label), head)], [_p(text, self.s["cell"])]], colWidths=[170 * mm])
        t.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), bg), ("LINEBEFORE", (0, 0), (0, -1), 3.5, fg),
            ("LEFTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, 0), 8),
            ("BOTTOMPADDING", (0, -1), (-1, -1), 8), ("TOPPADDING", (0, 1), (-1, 1), 0),
        ]))
        return t

    def _indicators(self, result) -> Table:
        metrics = result.get("metrics") or {}
        tox = result.get("toxicity_score")
        tox_txt = "—" if tox is None else f"{float(tox):.1f}%"
        compliance = "—" if tox is None else str(int(max(0, 100 - float(tox))))
        rows = [
            ("Classificação de risco", result.get("harm_classification") or "Indeterminado",
             "Toxicidade estimada", tox_txt),
            ("Nota de conformidade", compliance, "Faixa etária", result.get("age_rating") or "Indeterminado"),
            ("Tipo de conteúdo", result.get("content_category") or result.get("content_type") or "Geral",
             "Tom", result.get("sentiment") or "—"),
            ("Curtidas", _fmt_int(metrics.get("likes")), "Comentários", _fmt_int(metrics.get("comments"))),
            ("Alcance", result.get("viral_classification") or "—", "Mídia", (result.get("media_type") or "imagem").capitalize()),
        ]
        data = [[_p(a, self.s["small"]), _p(b, self.s["cellb"]), _p(c, self.s["small"]), _p(d, self.s["cellb"])]
                for a, b, c, d in rows]
        t = Table(data, colWidths=[38 * mm, 47 * mm, 38 * mm, 47 * mm])
        t.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, LINE), ("BACKGROUND", (0, 0), (0, -1), SOFT),
            ("BACKGROUND", (2, 0), (2, -1), SOFT), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("TOPPADDING", (0, 0), (-1, -1), 5), ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        return t

    def _categories(self, categories: dict) -> Table:
        keys = [k for k in CATEGORY_LABELS if k in categories]
        cells, style = [], [("GRID", (0, 0), (-1, -1), 0.5, LINE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                            ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]
        for i, key in enumerate(keys):
            level = categories.get(key) or "Nenhum"
            fg, bg = TONES[LEVEL_TONE.get(level, "")]
            lvl = ParagraphStyle(f"lv{i}", parent=self.s["cellb"], textColor=fg, alignment=2)
            cells.append([_p(CATEGORY_LABELS[key], self.s["cell"]), Paragraph(escape(level), lvl)])
            if level != "Nenhum":
                r, c = divmod(i, 2)
                style.append(("BACKGROUND", (c * 2, r), (c * 2 + 1, r), bg))
        rows = [cells[i] + (cells[i + 1] if i + 1 < len(cells) else ["", ""]) for i in range(0, len(cells), 2)]
        t = Table(rows, colWidths=[55 * mm, 30 * mm, 55 * mm, 30 * mm])
        t.setStyle(TableStyle(style))
        return t

    def _offensive(self, comments: list) -> list:
        out = []
        fg, bg = TONES["danger"]
        for c in comments:
            label = CATEGORY_LABELS.get(c.get("category"), "Ofensivo")
            body = [[_p(f"“{clean(c.get('text'))}”", self.s["quote"])],
                    [Paragraph(f"<b>{escape(label)}</b> · {escape(clean(c.get('reason')))}", self.s["small"])]]
            t = Table(body, colWidths=[170 * mm])
            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), bg), ("LINEBEFORE", (0, 0), (0, -1), 2.5, fg),
                ("LEFTPADDING", (0, 0), (-1, -1), 9), ("TOPPADDING", (0, 0), (-1, 0), 6),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 6), ("TOPPADDING", (0, 1), (-1, 1), 1),
            ]))
            out += [t, Spacer(1, 5)]
        return out

    def _bullets(self, items: list, empty: str) -> list:
        items = [i for i in (items or []) if clean(i)]
        if not items:
            return [_p(empty, self.s["small"])]
        return [Paragraph(escape(clean(i)), self.s["bullet"], bulletText="•") for i in items]

    def _image(self, image: Optional[bytes]):
        if not image:
            return None
        try:
            reader = ImageReader(io.BytesIO(image))
            w, h = reader.getSize()
            # Cabe em 52 x 70 mm mantendo a proporção (posts verticais não ocupam a página toda).
            scale = min(52 * mm / w, 70 * mm / h)
            return Image(io.BytesIO(image), width=w * scale, height=h * scale)
        except Exception:
            logger.info("Laudo: imagem do post não pôde ser incluída no PDF")
            return None

    # ---------- documento ----------
    def render(self, *, audit_id, title, target_url, platform, created_at, result, image=None) -> bytes:
        s = self.s
        # O banco grava em UTC sem fuso; o laudo mostra no horário de Brasília.
        created = (created_at if created_at.tzinfo else created_at.replace(tzinfo=timezone.utc)).astimezone(BRT)
        generated = datetime.now(BRT)

        story = [
            Paragraph("MODERAAI · LAUDO DE MODERAÇÃO", s["brand"]),
            _p(title or "Post do Instagram", s["title"]),
            Paragraph(
                f"Auditoria nº {audit_id} · {escape(platform.capitalize())} · "
                f"analisado em {created.strftime('%d/%m/%Y às %H:%M')} (horário de Brasília)", s["meta"]),
        ]
        if target_url:
            story.append(Paragraph(f'<link href="{escape(target_url)}" color="#4338ca">{escape(target_url)}</link>', s["meta"]))
        story += [Spacer(1, 10), self._status(result)]

        summary = [Paragraph("Sobre o post", s["h"]), _p(result.get("summary") or "Resumo indisponível.", s["body"])]
        if result.get("media_type") == "video":
            summary += [Spacer(1, 4), _p("Este post é um vídeo: a IA analisou a capa, a legenda e os comentários; "
                                         "o conteúdo do vídeo em si não foi analisado.", s["small"])]
        img = self._image(image)
        if img:
            t = Table([[img, summary]], colWidths=[58 * mm, 112 * mm])
            t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                                   ("TOPPADDING", (0, 0), (-1, -1), 6)]))
            story.append(t)
        else:
            story += summary

        story += [Paragraph("Indicadores", s["h"]), self._indicators(result)]

        categories = result.get("categories") or {}
        if categories:
            flagged = sum(1 for v in categories.values() if v and v != "Nenhum")
            story += [KeepTogether([
                Paragraph("Alertas por categoria", s["h"]),
                _p("Nenhuma categoria de risco foi identificada." if not flagged
                   else f"{flagged} de {len(categories)} categorias com sinais de risco.", s["small"]),
                Spacer(1, 4), self._categories(categories)])]

        if "offensive_comments" in result:
            offensive = result.get("offensive_comments") or []
            story.append(Paragraph("Comentários ofensivos em destaque", s["h"]))
            if offensive:
                story += self._offensive(offensive)
            else:
                story.append(_p("Não foi possível avaliar os comentários." if result.get("ai_failed")
                                else "Nenhum comentário ofensivo encontrado na amostra analisada.", s["small"]))

        # KeepTogether: o título nunca fica sozinho no fim da página.
        story += [KeepTogether([Paragraph("Relatório de moderação", s["h"]),
                                *self._bullets(result.get("moderation_report") or result.get("insights"),
                                               "Nenhum ponto crítico detectado na análise.")]),
                  KeepTogether([Paragraph("Recomendações e diretrizes", s["h"]),
                                *self._bullets(result.get("recommendations"), "Sem recomendações no momento.")])]

        def footer(canvas, doc):
            canvas.saveState()
            canvas.setFont(FONT, 7.2)
            canvas.setFillColor(MUTED)
            canvas.setStrokeColor(LINE)
            canvas.line(20 * mm, 14.5 * mm, 190 * mm, 14.5 * mm)
            canvas.drawString(20 * mm, 10.5 * mm, "Laudo gerado automaticamente por IA (Google Gemini). "
                                                  "Use como apoio: revise antes de decisões de moderação.")
            canvas.drawString(20 * mm, 7 * mm, f"ModeraAI · auditoria nº {audit_id} · "
                                               f"gerado em {generated.strftime('%d/%m/%Y %H:%M')}")
            canvas.drawRightString(190 * mm, 7 * mm, f"Página {doc.page}")
            canvas.restoreState()

        buf = io.BytesIO()
        doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=20 * mm, rightMargin=20 * mm, topMargin=16 * mm,
                                bottomMargin=20 * mm, title=f"Laudo ModeraAI - auditoria {audit_id}",
                                author="ModeraAI", subject="Laudo de moderação de conteúdo")
        doc.build(story, onFirstPage=footer, onLaterPages=footer)
        return buf.getvalue()
