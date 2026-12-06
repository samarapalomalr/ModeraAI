import { useState } from "react";
import { useAuth } from "../context/AuthContext";
import api, { downloadAuditReport } from "../services/api";

// Nomes das categorias de risco devolvidas pelo backend (domain/normalizers.py)
export const CATEGORY_LABELS = {
  hate_speech: "Discurso de ódio",
  violence: "Violência",
  harassment: "Assédio / bullying",
  sexual: "Conteúdo sexual",
  profanity: "Linguagem ofensiva",
  misinformation: "Desinformação",
};

const LEVEL_TONE = { Nenhum: "", Baixo: "ok", Moderado: "warn", Alto: "danger" };

// Selo geral do post, derivado do nível de risco
function statusOf(harm, aiFailed) {
  const h = String(harm || "").toLowerCase();
  if (aiFailed || !h || h === "indeterminado") {
    return { tone: "", icon: "❔", label: "Análise indisponível", text: "A IA não concluiu a análise. Revise manualmente." };
  }
  if (h.includes("sem") || h === "baixo") {
    return { tone: "ok", icon: "✅", label: "Conteúdo Seguro", text: "Nenhum risco relevante encontrado." };
  }
  if (h === "moderado") {
    return { tone: "warn", icon: "⚠️", label: "Requer Atenção", text: "Há pontos que merecem revisão da moderação." };
  }
  return { tone: "danger", icon: "⛔", label: "Perigoso", text: "Conteúdo com risco alto. Ação de moderação recomendada." };
}

// Cor do indicador conforme a classificação de risco
function riskTone(harm) {
  const h = String(harm || "").toLowerCase();
  if (h.includes("sem") || h === "baixo") return "ok";
  if (h === "moderado") return "warn";
  if (h === "alto" || h.includes("cr")) return "danger";
  return "";
}

function toxicityTone(score) {
  if (score < 25) return "ok";
  if (score < 60) return "warn";
  return "danger";
}

export default function ResultCard({ data, title = "Diagnóstico de Moderação", auditId }) {
  // 0 = proxy do backend, 1 = URL direta do CDN, 2 = indisponível
  const [imageStage, setImageStage] = useState(0);
  const [pdfState, setPdfState] = useState({ loading: false, error: "" });
  const { clearSession } = useAuth();

  if (!data) return null;

  const reportId = auditId ?? data.audit_id;

  const handleDownload = async () => {
    setPdfState({ loading: true, error: "" });
    try {
      await downloadAuditReport(reportId);
      setPdfState({ loading: false, error: "" });
    } catch (err) {
      const status = err.response?.status;
      if (status === 401) clearSession();
      setPdfState({
        loading: false,
        error:
          status === 401
            ? "Sua sessão expirou. Faça login novamente."
            : status === 404
              ? "Esta auditoria não foi encontrada."
              : "Não foi possível gerar o PDF. Tente novamente.",
      });
    }
  };

  // A imagem passa pelo proxy do backend (o CDN do Instagram bloqueia hotlink).
  const proxySrc = data.display_url
    ? `${api.defaults.baseURL}/media?url=${encodeURIComponent(data.display_url)}`
    : null;
  const imageSrc = imageStage === 0 ? proxySrc : data.display_url;
  const hasImage = Boolean(data.display_url);
  const showImage = hasImage && imageStage < 2;
  const isVideo = data.media_type === "video";

  const metrics = data.metrics;

  // Toxicidade real (estimada pela IA, 0-100). Nunca usa engagement_score.
  const rawToxicity = data.toxicity_score;
  const hasToxicity = rawToxicity !== null && rawToxicity !== undefined && !Number.isNaN(Number(rawToxicity));
  const toxicityScore = hasToxicity ? Math.min(Math.max(Number(rawToxicity), 0), 100) : null;

  const harmClass = data.harm_classification || "Indeterminado";
  const status = statusOf(data.harm_classification, data.ai_failed);
  const viralClass = data.viral_classification;
  const contentType = data.content_category || data.content_type || "Geral";
  const ageRating = data.age_rating || "Indeterminado";
  const tone = data.sentiment;

  const summaryText = data.summary || "Resumo indisponível.";
  const moderationList = data.moderation_report || data.insights || [];
  const recommendationsList = data.recommendations || [];

  const categories = data.categories && typeof data.categories === "object" ? data.categories : {};
  const categoryKeys = Object.keys(CATEGORY_LABELS).filter((k) => k in categories);
  const flaggedCount = categoryKeys.filter((k) => categories[k] && categories[k] !== "Nenhum").length;
  const offensive = Array.isArray(data.offensive_comments) ? data.offensive_comments : [];

  const tox = toxicityScore === null ? "" : toxicityTone(toxicityScore);

  return (
    <div className="card result-card">
      <h2 className="result-title">{title}</h2>

      {reportId && (
        <div className="result-actions">
          <button type="button" className="button ghost pdf-button" onClick={handleDownload} disabled={pdfState.loading}>
            {pdfState.loading ? "Gerando PDF..." : "📄 Baixar laudo (PDF)"}
          </button>
          {pdfState.error && <span className="pdf-error">{pdfState.error}</span>}
        </div>
      )}

      {/* SELO GERAL */}
      <div className={`status-banner ${status.tone}`}>
        <span className="status-icon">{status.icon}</span>
        <div>
          <strong>{status.label}</strong>
          <span>{status.text}</span>
        </div>
      </div>

      {/* IMAGEM + RESUMO */}
      <div className="post-layout" style={hasImage ? undefined : { gridTemplateColumns: "1fr" }}>
        {hasImage && (
          <div>
            {showImage ? (
              <img
                className="post-image"
                src={imageSrc}
                alt="Imagem do post analisado"
                referrerPolicy="no-referrer"
                onError={() => setImageStage((s) => s + 1)}
              />
            ) : (
              <div className="post-image-fallback">🖼️ Imagem indisponível</div>
            )}
            {isVideo && (
              <p className="media-note">
                🎬 Este post é um vídeo. A IA analisou a capa, a legenda e os comentários; o conteúdo do vídeo em si não é analisado.
              </p>
            )}
          </div>
        )}
        <div>
          <h3 className="section-title">Sobre o post</h3>
          <p className="summary">{summaryText}</p>
          <div className="badges" style={{ justifyContent: "flex-start", marginTop: 0 }}>
            <span className={`badge ${riskTone(harmClass)}`}>⚠️ Risco: {String(harmClass)}</span>
            {viralClass && <span className="badge">🔥 {String(viralClass)}</span>}
            <span className="badge">📌 {contentType}</span>
            <span className="badge">Faixa etária: {ageRating}</span>
            {tone && <span className="badge">Tom: {tone}</span>}
          </div>
          {!hasImage && isVideo && (
            <p className="media-note">
              🎬 Este post é um vídeo. A IA analisou a legenda e os comentários; o vídeo em si não é analisado.
            </p>
          )}
        </div>
      </div>

      {/* MÉTRICAS */}
      {metrics && (
        <div className="metrics">
          <div className="metric-card">
            <div className="metric-title">Curtidas</div>
            <div className="metric-value">{metrics.likes?.toLocaleString("pt-BR") || 0}</div>
          </div>
          <div className="metric-card">
            <div className="metric-title">Comentários</div>
            <div className="metric-value">{metrics.comments?.toLocaleString("pt-BR") || 0}</div>
          </div>
          <div className="metric-card">
            <div className="metric-title">Toxicidade</div>
            <div className={`metric-value ${tox ? `tone-${tox}` : ""}`}>
              {toxicityScore === null ? "—" : `${toxicityScore.toFixed(1)}%`}
            </div>
            {toxicityScore !== null && (
              <div className="meter">
                <span className={`tone-${tox}`} style={{ width: `${toxicityScore}%` }} />
              </div>
            )}
          </div>
        </div>
      )}

      {/* ALERTAS POR CATEGORIA */}
      {categoryKeys.length > 0 && (
        <div className="section">
          <h3>🚨 Alertas por categoria</h3>
          <p className="section-sub">
            {flaggedCount === 0
              ? "Nenhuma categoria de risco foi identificada."
              : `${flaggedCount} de ${categoryKeys.length} categorias com sinais de risco.`}
          </p>
          <div className="category-grid">
            {categoryKeys.map((key) => {
              const level = categories[key] || "Nenhum";
              return (
                <div key={key} className={`category-item ${LEVEL_TONE[level] ?? ""}`}>
                  <span className="category-name">{CATEGORY_LABELS[key]}</span>
                  <span className="category-level">{level}</span>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* COMENTÁRIOS OFENSIVOS */}
      {"offensive_comments" in data && (
        <div className="section">
          <h3>💬 Comentários ofensivos em destaque</h3>
          {offensive.length === 0 ? (
            <p className="section-sub">
              {data.ai_failed
                ? "Não foi possível avaliar os comentários."
                : "Nenhum comentário ofensivo encontrado na amostra analisada."}
            </p>
          ) : (
            <ul className="offensive-list">
              {offensive.map((c, i) => (
                <li key={i}>
                  <blockquote>“{c.text}”</blockquote>
                  <div className="offensive-meta">
                    <span className="badge danger">{CATEGORY_LABELS[c.category] || "Ofensivo"}</span>
                    <span>{c.reason}</span>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}

      <hr className="divider" />

      {/* RELATÓRIO DE MODERAÇÃO */}
      <div className="section">
        <h3>📋 Relatório de Moderação</h3>
        <ul className="list">
          {moderationList.length > 0 ? (
            moderationList.map((item, index) => (
              <li key={index} style={{ animationDelay: `${index * 0.1}s` }}>
                {item}
              </li>
            ))
          ) : (
            <li>Nenhum ponto crítico detectado na análise.</li>
          )}
        </ul>
      </div>

      {/* RECOMENDAÇÕES */}
      <div className="section">
        <h3>✅ Recomendações e Diretrizes</h3>
        <ul className="list recs">
          {recommendationsList.length > 0 ? (
            recommendationsList.map((item, index) => (
              <li key={index} style={{ animationDelay: `${(moderationList.length + index) * 0.1}s` }}>
                {item}
              </li>
            ))
          ) : (
            <li>Sem recomendações no momento.</li>
          )}
        </ul>
      </div>
    </div>
  );
}
