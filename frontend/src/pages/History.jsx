import { useCallback, useEffect, useState } from "react";
import Loader from "../components/Loader";
import ResultCard from "../components/ResultCard";
import ThemeToggle from "../components/ThemeToggle";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../hooks/useTheme";
import api from "../services/api";

const PAGE_SIZE = 20;

function formatDate(value) {
  // O backend grava em UTC sem fuso; o "Z" faz o navegador converter para o horário local.
  const date = new Date(/[zZ]|[+-]\d\d:\d\d$/.test(value) ? value : `${value}Z`);
  return date.toLocaleString("pt-BR", { dateStyle: "short", timeStyle: "short" });
}

function shortUrl(url) {
  if (!url) return "Post sem link";
  try {
    const { hostname, pathname } = new URL(url);
    return `${hostname.replace(/^www\./, "")}${pathname}`;
  } catch {
    return url;
  }
}

function postTitle(audit) {
  return audit?.title || "Post do Instagram";
}

function complianceTone(score) {
  if (score === null || score === undefined) return "";
  if (score >= 75) return "ok";
  if (score >= 40) return "warn";
  return "danger";
}

function parseResult(json) {
  try {
    const data = JSON.parse(json);
    return data && typeof data === "object" ? data : null;
  } catch {
    return null;
  }
}

export default function History() {
  const { theme, toggle } = useTheme();
  const { isAuthenticated, user, logout, clearSession } = useAuth();

  const [items, setItems] = useState([]);
  const [hasMore, setHasMore] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const [selected, setSelected] = useState(null); // { audit, data }
  const [openingId, setOpeningId] = useState(null);
  const detailLoading = openingId !== null;

  const handleError = useCallback(
    (err, fallback) => {
      if (err.response?.status === 401) {
        clearSession();
        setError("Sua sessão expirou. Faça login novamente.");
      } else {
        setError(err.response?.data?.detail || fallback);
      }
    },
    [clearSession],
  );

  const loadPage = useCallback(
    async (skip) => {
      setLoading(true);
      setError("");
      try {
        const res = await api.get("/audits", { params: { skip, limit: PAGE_SIZE } });
        setItems((prev) => (skip === 0 ? res.data : [...prev, ...res.data]));
        setHasMore(res.data.length === PAGE_SIZE);
      } catch (err) {
        handleError(err, "Não foi possível carregar o histórico.");
      } finally {
        setLoading(false);
      }
    },
    [handleError],
  );

  useEffect(() => {
    if (isAuthenticated) loadPage(0);
  }, [isAuthenticated, loadPage]);

  const openAudit = async (id) => {
    setOpeningId(id);
    setError("");
    try {
      const res = await api.get(`/audits/${id}`);
      setSelected({ audit: res.data, data: parseResult(res.data.result_json) });
      window.scrollTo({ top: 0, behavior: "smooth" });
    } catch (err) {
      handleError(err, "Não foi possível abrir esta auditoria.");
    } finally {
      setOpeningId(null);
    }
  };

  const closeAudit = () => {
    setSelected(null);
    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  return (
    <div className="history">
      <div className="history-top">
        <a href="#" className="nav-brand" onClick={() => (window.location.hash = "")}>
          <span className="nav-logo">🛡️</span> ModeraAI
        </a>
        <div className="history-top-actions">
          <ThemeToggle theme={theme} onToggle={toggle} inline />
          {isAuthenticated && (
            <>
              <span className="history-date">👤 {user?.name?.split(" ")[0]}</span>
              <button type="button" className="button ghost" style={{ padding: "6px 14px", fontSize: "0.85rem" }} onClick={logout}>
                Sair
              </button>
            </>
          )}
        </div>
      </div>

      {!isAuthenticated ? (
        <div className="card demo-locked">
          <h3>Entre para ver seu histórico</h3>
          <p className="subtitle">{error || "As análises que você fizer ficam salvas aqui."}</p>
          <div className="demo-locked-actions">
            <a href="#/login" className="button ghost">Entrar</a>
            <a href="#/cadastro" className="button">Criar conta grátis</a>
          </div>
        </div>
      ) : selected ? (
        <div key={`audit-${selected.audit.id}`} className="history-view">
          <div className="history-head history-back">
            <button type="button" className="link-button" onClick={closeAudit}>
              ← Voltar ao histórico
            </button>
          </div>
          <div className="history-detail-head">
            <div>
              <h1 className="history-detail-title">{postTitle(selected.audit)}</h1>
              <p className="history-date">Analisado em {formatDate(selected.audit.created_at)}</p>
            </div>
            {selected.audit.target_url && (
              <a
                className="button ghost history-open-link"
                href={selected.audit.target_url}
                target="_blank"
                rel="noopener noreferrer"
                title={shortUrl(selected.audit.target_url)}
              >
                🔗 Abrir post no Instagram ↗
              </a>
            )}
          </div>
          {selected.data ? (
            <ResultCard data={selected.data} title="Auditoria salva" auditId={selected.audit.id} />
          ) : (
            <div className="card">
              <p className="summary">{selected.audit.summary || "Detalhes indisponíveis para esta auditoria."}</p>
            </div>
          )}
        </div>
      ) : (
        <div key="list" className="history-view">
          <div className="history-head">
            <h1>Histórico de auditorias</h1>
            <p className="subtitle">Todas as análises feitas com a sua conta, das mais recentes para as mais antigas.</p>
          </div>

          {error && (
            <div className="card error-card">
              <span style={{ fontSize: 20 }}>⚠️</span>
              <div>
                <h4>Algo deu errado</h4>
                <p>{error}</p>
              </div>
            </div>
          )}

          {!loading && !error && items.length === 0 && (
            <div className="card history-empty">
              <p className="summary">Você ainda não analisou nenhum post.</p>
              <a href="#demo" className="button">
                Analisar um post
              </a>
            </div>
          )}

          <ul className="history-list">
            {items.map((audit, i) => {
              const failed = audit.status !== "COMPLETED";
              const tone = complianceTone(audit.compliance_score);
              return (
                <li key={audit.id} style={{ animationDelay: `${Math.min(i, 10) * 0.04}s` }}>
                  <button
                    type="button"
                    className={`history-item${openingId === audit.id ? " is-opening" : ""}`}
                    onClick={() => openAudit(audit.id)}
                    disabled={detailLoading}
                    aria-busy={openingId === audit.id}
                  >
                    <div>
                      <div className="history-title">{postTitle(audit)}</div>
                      <div className="history-date">{formatDate(audit.created_at)}</div>
                    </div>
                    <div className="history-badges">
                      {openingId === audit.id ? (
                        <span className="history-spinner" aria-label="Abrindo" />
                      ) : failed ? (
                        <span className="badge">Análise incompleta</span>
                      ) : (
                        audit.compliance_score !== null && (
                          <span className={`badge ${tone}`}>Conformidade {audit.compliance_score}</span>
                        )
                      )}
                    </div>
                    {audit.summary && <p className="history-summary">{audit.summary}</p>}
                  </button>
                </li>
              );
            })}
          </ul>

          {loading && <Loader title="Carregando histórico..." subtitle="" />}

          {hasMore && !loading && (
            <div className="actions">
              <button type="button" className="button ghost" onClick={() => loadPage(items.length)}>
                Carregar mais
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
