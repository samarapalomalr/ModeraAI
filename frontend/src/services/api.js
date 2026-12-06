import axios from "axios";

export const TOKEN_KEY = "moderaai_token";
export const USER_KEY = "moderaai_user";

// URL do backend: definida via VITE_API_URL (docker-compose) ou localhost por padrão
const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://localhost:8000",
});

// Envia o token em toda requisição (lido na hora, então nunca fica desatualizado).
api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export const wakeUpBackend = async () => {
  try {
    await api.get("/");
  } catch (err) {
    console.warn("Aguardando o backend responder...", err.message);
  }
};

// Baixa o laudo da auditoria em PDF (precisa do token, por isso não é um link direto).
export async function downloadAuditReport(auditId) {
  const res = await api.get(`/audits/${auditId}/report.pdf`, { responseType: "blob" });
  const match = /filename="([^"]+)"/.exec(res.headers["content-disposition"] || "");
  const url = URL.createObjectURL(res.data);
  const link = document.createElement("a");
  link.href = url;
  link.download = match ? match[1] : `laudo-moderaai-${auditId}.pdf`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export default api;
