import re
from urllib.parse import urlparse


def clean_text(text: str) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", text).strip()


def extract_hashtags(text: str):
    return re.findall(r"#\w+", text or "")


def host_matches(host: str, allowed_domains) -> bool:
    """True se host é um dos domínios ou subdomínio deles (evita 'evilinstagram.com')."""
    host = (host or "").lower().rstrip(".")
    return any(host == d or host.endswith("." + d) for d in allowed_domains)


def validate_instagram_url(url: str) -> bool:
    try:
        parsed = urlparse((url or "").strip())
    except Exception:
        return False
    return parsed.scheme in ("http", "https") and host_matches(parsed.hostname, ("instagram.com",))


def build_ai_prompt(post_data: dict) -> str:
    return f"""
Você é a inteligência analítica do sistema ModeraAI.

Sua tarefa é analisar **a imagem e a legenda** fornecidas para redigir um **resumo inteligente e interpretativo** sobre o que se trata a publicação.

🚨 REGRAS ABSOLUTAS PARA O CAMPO "summary":
- Comece explicando diretamente o assunto da publicação (por exemplo: "A publicação aborda...", "O post trata de...", "A imagem e o texto retratam...").
- Faça uma síntese unindo o que a imagem mostra com o contexto da legenda, explicando o fato, notícia ou assunto principal.
- NUNCA copie a legenda crua de forma idêntica e nunca faça apenas um "copy-paste" do texto do autor.
- O texto deve ter de 2 a 4 frases, sendo totalmente analítico e descritivo sobre o conteúdo exibido.

ESTRUTURA JSON OBRIGATÓRIA:
{{
  "summary": "A publicação é sobre [explique detalhadamente o contexto visual e textual do post em 2 a 4 frases, sem copiar a legenda pura].",
  "sentiment": "positivo | neutro | negativo",
  "content_type": "Humor | Educativo | Notícia | Lifestyle | Entretenimento",
  "insights": [
    "Ponto de moderação ou análise de risco 1",
    "Ponto de moderação ou análise de risco 2"
  ],
  "recommendations": [
    "Recomendação de diretriz 1",
    "Recomendação de diretriz 2"
  ]
}}

📌 DADOS DA PUBLICAÇÃO PARA ANÁLISE:
Legenda Bruta: {post_data.get("caption", "Sem legenda disponível")}
Hashtags: {", ".join(post_data.get("hashtags", []))}   
"""

def to_int(value) -> int:
    """Converte para int de forma segura (aceita número, string ou lista)."""
    if isinstance(value, (list, tuple)):
        return len(value)
    try:
        return int(value)
    except (TypeError, ValueError):
        return 0
