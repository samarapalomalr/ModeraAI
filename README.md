# 🛡️ ModeraAI - Auditor e Moderador de Conteúdo com IA Multimodal

Trabalho prático desenvolvido para a disciplina de **Programação Web** do curso de Ciência da Computação da **Universidade Federal de Ouro Preto (UFOP)**.

### 👥 Integrantes do Grupo
- Ciro Junio
- Estefanio Miko
- Joao Pedro
- Samara Paloma

---

## 📌 Sobre o projeto

O **ModeraAI** é uma aplicação web Full-Stack que audita publicações de redes sociais com **IA generativa multimodal**. O usuário cola o link de um post do Instagram e, em cerca de alguns segundos, recebe um **laudo de moderação**: o **Google Gemini** analisa juntos a **imagem ou vídeo**, a **legenda** e os **comentários** e aponta nível de risco, toxicidade, faixa etária indicativa, alertas por categoria (discurso de ódio, violência, assédio etc.), comentários ofensivos e recomendações de moderação.

Cada análise fica salva no **histórico privado** do usuário e pode ser **exportada em PDF**.

| Problema | Como o ModeraAI resolve |
|---|---|
| Moderar manualmente posts com milhares de comentários é lento e inconsistente | Coleta automática do post e análise por IA com o mesmo critério para todos |
| Ferramentas comuns analisam só o texto e perdem o contexto da imagem | Análise **multimodal**: imagem, legenda e comentários avaliados juntos |
| A IA pode inventar informações (alucinação) | Comentários ofensivos são apontados pelo número; o texto exibido é sempre o original |
| Decisões de moderação precisam ser registradas | Histórico por usuário e laudo exportável em PDF |

---

## 🧠 Funcionalidades

### Análise multimodal de posts
- Aceita links de **posts e reels do Instagram** (`instagram.com/p/...` e `instagram.com/reel/...`).
- Coleta via **Apify**: legenda, curtidas, comentários (até os 30 mais curtidos) e imagem do post.
- O **Gemini** recebe a imagem, a legenda e os comentários juntos e devolve um diagnóstico estruturado em JSON.
- **Troca automática de modelo**: se o modelo configurado estiver indisponível, outros modelos do Gemini são tentados.
- **Cache de 10 minutos**: repetir o mesmo link é instantâneo e não gasta cota das APIs.
- **Falha honesta**: se a IA não responder, o laudo mostra "Análise indisponível" em vez de afirmar que o post é seguro.

### Laudo de moderação
- **Selo geral:** ✅ Conteúdo Seguro · ⚠️ Requer Atenção · ⛔ Perigoso.
- **Indicadores:** classificação de risco, toxicidade (0 a 100), nota de conformidade, faixa etária (Livre a 18+), tom, tipo de conteúdo e alcance.
- **Alertas por categoria:** discurso de ódio, violência, assédio/bullying, conteúdo sexual, linguagem ofensiva e desinformação, cada uma com nível *Nenhum*, *Baixo*, *Moderado* ou *Alto*.
- **Comentários ofensivos em destaque**, com categoria e motivo.
- **Relatório de moderação e recomendações** escritos pela IA.
- **Aviso de vídeo:** em reels, informa que foram analisados a capa, a legenda e os comentários.

### Histórico e exportação
- **Histórico privado** (`#/historico`): cada usuário vê apenas as próprias auditorias, com o nome do post, data, nota de conformidade e resumo.
- O laudo salvo reabre completo, com link para o post original.
- **Exportar laudo em PDF:** botão no resultado e no histórico. O PDF traz a imagem do post, o selo, os indicadores, as categorias, os comentários ofensivos e as recomendações.

### Contas e segurança
- Cadastro e login com **JWT**; senhas armazenadas com hash **scrypt**.
- Análise, histórico e PDF exigem login; um usuário não acessa auditorias de outro.
- **Proxy de imagens** restrito ao CDN do Instagram (evita SSRF), sem seguir redirecionamentos e com limite de 10 MB.
- Chave do Apify enviada no header, nunca na URL ou em mensagens de erro.
- Em `ENVIRONMENT=production`, o backend não sobe com chaves faltando ou `JWT_SECRET` fraco.

---

## 🏗️ Arquitetura do Sistema

Aplicação cliente-servidor desacoplada. Em desenvolvimento, tudo roda com Docker Compose.

```mermaid
flowchart LR
    U[Usuário<br/>navegador] --> F[Frontend<br/>React + Vite]
    F -- "REST + JWT" --> B[Backend<br/>FastAPI]
    B --> A[Apify<br/>coleta do post]
    B --> G[Google Gemini<br/>análise multimodal]
    B --> C[CDN do Instagram<br/>imagem do post]
    B -- SQLAlchemy --> D[(PostgreSQL)]
    P[pgAdmin] --> D
```

### 🔄 Fluxo de uma análise

1. O usuário (logado) cola o link do post no frontend.
2. O frontend envia `POST /analyze` com o token JWT.
3. O backend valida o link e consulta o cache.
4. Sem cache, o **Apify** coleta legenda, métricas, imagem e comentários.
5. O **Gemini** recebe imagem + legenda + comentários numerados e devolve o diagnóstico em JSON.
6. O backend normaliza a resposta (níveis, categorias, comentários ofensivos), salva a auditoria no **PostgreSQL** e devolve o laudo.
7. O frontend exibe o laudo; o usuário pode reabri-lo no histórico e baixá-lo em PDF.

### 🧱 Backend em camadas (SOLID)

```
backend/app/
├── api/              # Apresentação: routes/ (FastAPI), schemas/ (DTOs Pydantic), auth_deps.py
├── services/         # Casos de uso: AnalysisService, AuditService, AuthService, MediaService
├── domain/           # Regras puras: interfaces/ (contratos), normalizers, scoring
├── repositories/     # Persistência (SQLAlchemy): usuários e auditorias
├── infrastructure/   # Adaptadores: ai/ (Gemini), scraping/ (Apify), cache/, database/,
│                     #              security/ (JWT, scrypt), reports/ (PDF)
├── core/             # config, exceções e injeção de dependências (dependencies.py)
└── utils/
```

Fluxo de dependências: `api → services → domain ← infrastructure / repositories`.
Os serviços dependem apenas de interfaces (`domain/interfaces`: `PostScraper`, `ContentAnalyzer`, `ResultCache`, `AuditRepository`, `UserRepository`, `PasswordHasher`, `TokenService`, `ReportRenderer`). As implementações concretas são ligadas em um único lugar, `core/dependencies.py` (princípios **DIP** e **SRP**). Assim é possível trocar o Apify ou o Gemini sem alterar as regras de negócio.

### 🖥️ Frontend

```
frontend/src/
├── pages/            # Landing, Login, Register, History
├── components/       # ResultCard, Demo, Loader, AuthLayout, Field, TextInput, ThemeToggle
├── context/          # AuthContext (sessão do usuário)
├── hooks/            # useAnalyze, useHashRoute, useTheme
├── services/api.js   # cliente Axios (token JWT em toda requisição, download do PDF)
└── styles/
```

Rotas (por hash): `#/` (início e demonstração), `#/login`, `#/cadastro`, `#/historico`.

### 🔌 Endpoints da API

Documentação interativa (Swagger) em http://localhost:8000/docs.

| Método | Rota | Login | Descrição |
|---|---|---|---|
| `POST` | `/auth/register` | ❌ | Cria a conta e devolve o token |
| `POST` | `/auth/login` | ❌ | Autentica e devolve o token |
| `GET` | `/auth/me` | ✅ | Dados do usuário logado |
| `POST` | `/analyze` | ✅ | Analisa um post e salva a auditoria (devolve o laudo e o `audit_id`) |
| `GET` | `/audits?skip=&limit=` | ✅ | Histórico paginado do usuário |
| `GET` | `/audits/{id}` | ✅ | Detalhe de uma auditoria |
| `GET` | `/audits/{id}/report.pdf` | ✅ | Laudo da auditoria em PDF |
| `GET` | `/media?url=` | ❌ | Proxy da imagem do post (apenas CDN do Instagram) |

---

## ⚙️ Tecnologias Utilizadas

| Área | Tecnologias |
|---|---|
| Frontend | React 18, Vite, Axios |
| Backend | Python 3.12, FastAPI, Uvicorn, Pydantic, SQLAlchemy |
| Banco de dados | PostgreSQL 17, pgAdmin 4 |
| Inteligência Artificial | Google Gemini (SDK `google-genai`) |
| Coleta de dados | Apify (`apify/instagram-scraper`) |
| Segurança | PyJWT, scrypt (biblioteca padrão do Python) |
| Relatórios | ReportLab (PDF) |
| Infraestrutura | Docker e Docker Compose |

### 📦 Componentes reutilizados e importados

**Bibliotecas e serviços externos**

| Componente | Onde é usado | Para quê |
|---|---|---|
| [React](https://react.dev) + [Vite](https://vitejs.dev) | `frontend/` | Interface e servidor de desenvolvimento com hot reload |
| [Axios](https://axios-http.com) | `frontend/src/services/api.js` | Requisições à API, com interceptor que envia o token JWT |
| [FastAPI](https://fastapi.tiangolo.com) + [Uvicorn](https://www.uvicorn.org) | `backend/app/main.py`, `api/routes/` | API REST, validação e documentação automática (Swagger) |
| [Pydantic](https://docs.pydantic.dev) | `backend/app/api/schemas/` | Validação dos dados de entrada e saída da API |
| [SQLAlchemy](https://www.sqlalchemy.org) + [psycopg](https://www.psycopg.org) | `infrastructure/database/`, `repositories/` | ORM e driver do PostgreSQL |
| [PyJWT](https://pyjwt.readthedocs.io) | `infrastructure/security/jwt_service.py` | Emissão e validação dos tokens de login |
| `hashlib.scrypt` (Python) | `infrastructure/security/scrypt_hasher.py` | Hash das senhas |
| [google-genai](https://ai.google.dev) | `infrastructure/ai/gemini_client.py` | Chamadas ao Gemini com imagem + texto |
| [Apify Instagram Scraper](https://apify.com/apify/instagram-scraper) | `infrastructure/scraping/apify_scraper.py` | Coleta dos dados públicos do post |
| [requests](https://requests.readthedocs.io) | scraper, proxy de imagens | Chamadas HTTP ao Apify e ao CDN |
| [ReportLab](https://www.reportlab.com) + fonte DejaVu | `infrastructure/reports/pdf_report.py` | Geração do laudo em PDF |
| [python-dotenv](https://pypi.org/project/python-dotenv/) | `core/config.py` | Leitura do `.env` |
| Imagens Docker `postgres:17-alpine` e `dpage/pgadmin4:9` | `docker-compose.yml` | Banco de dados e interface web do banco |

**Componentes próprios reutilizados no sistema**

| Componente | Reutilizado em |
|---|---|
| `ResultCard` (laudo) | Resultado da demonstração (`Demo`) e auditoria salva (`History`) |
| `AuthLayout`, `Field`, `TextInput` | Telas de login e cadastro |
| `ThemeToggle` + `useTheme` | Página inicial, histórico, login e cadastro (tema claro/escuro) |
| `Loader` | Análise em andamento e carregamento do histórico |
| `AuthContext` | Sessão compartilhada por todas as páginas |
| `downloadAuditReport` (`services/api.js`) | Botão de PDF no resultado e no histórico |
| Interfaces de `domain/interfaces` | Permitem trocar Apify, Gemini, banco e gerador de PDF sem mudar os serviços |

---

## 🐳 Como rodar com Docker (recomendado)

Com o Docker, **frontend, backend, banco de dados e pgAdmin sobem juntos com um único comando**, sem instalar Python ou Node na sua máquina.

### Pré-requisitos
- [Docker](https://docs.docker.com/get-docker/) com Docker Compose v2 (`docker compose version`)
- Chave da API do **Google Gemini**: https://aistudio.google.com/app/apikey
- Token da API do **Apify**: https://console.apify.com/account/integrations

### Passo a passo

```bash
# 1. Clone o repositório
git clone https://github.com/samarapalomalr/ModeraAI.git
cd ModeraAI

# 2. Crie o arquivo .env a partir do modelo
cp .env.example .env        # Windows (PowerShell): Copy-Item .env.example .env

# 3. Abra o .env e preencha GEMINI_API_KEY, APIFY_API_KEY, JWT_SECRET,
#    POSTGRES_PASSWORD, PGADMIN_EMAIL e PGADMIN_PASSWORD

# 4. Suba tudo (a primeira vez demora por causa do build)
docker compose up --build
```

Depois, acesse http://localhost:5173, crie uma conta e cole o link de um post público do Instagram.

### Serviços disponíveis

| Serviço | URL | Descrição |
|---|---|---|
| Frontend (React + Vite) | http://localhost:5173 | Interface da aplicação |
| Backend (FastAPI) | http://localhost:8000 | API (Swagger em http://localhost:8000/docs) |
| pgAdmin | http://localhost:5050 | Interface web do PostgreSQL (login com `PGADMIN_EMAIL` / `PGADMIN_PASSWORD`) |
| PostgreSQL | `localhost:5432` | Banco de dados (só na sua máquina, para psql/DBeaver) |

> As portas podem ser alteradas no `.env` (`FRONTEND_PORT`, `BACKEND_PORT`, `POSTGRES_PORT`, `PGADMIN_PORT`).

### Variáveis de ambiente (`.env`)

| Variável | Obrigatória | Descrição |
|---|---|---|
| `GEMINI_API_KEY` | ✅ | Chave da API do Google Gemini |
| `APIFY_API_KEY` | ✅ | Token da API do Apify |
| `JWT_SECRET` | ⚠️ | Segredo dos tokens de login. Gere com `openssl rand -hex 32`. Obrigatório (32+ caracteres) quando `ENVIRONMENT=production` |
| `POSTGRES_PASSWORD` | ✅ | Senha do PostgreSQL. Use só letras e números (`openssl rand -hex 24`) |
| `PGADMIN_EMAIL` / `PGADMIN_PASSWORD` | ✅ | Login do pgAdmin. Só valem na primeira subida (ficam salvos no volume `pgadmin_data`) |
| `ENVIRONMENT` | ❌ | `development` (padrão) ou `production` |
| `GEMINI_MODEL` | ❌ | Modelo do Gemini (padrão: `gemini-3.5-flash-lite`) |
| `POSTGRES_USER` / `POSTGRES_DB` | ❌ | Usuário e nome do banco (padrão: `moderaai`) |
| `FRONTEND_PORT` / `BACKEND_PORT` / `POSTGRES_PORT` / `PGADMIN_PORT` | ❌ | Portas expostas na sua máquina |
| `CHOKIDAR_USEPOLLING` | ❌ | `true` no Windows/macOS para o hot reload do frontend funcionar; pode ser `false` no Linux |

⚠️ **O arquivo `.env` contém chaves secretas e nunca deve ser versionado.** Apenas o `.env.example` vai para o GitHub.

### Comandos úteis

```bash
docker compose up -d --build        # sobe em segundo plano
docker compose logs -f backend      # acompanha os logs de um serviço
docker compose ps                   # status dos containers
docker compose down                 # para e remove os containers (mantém o banco)
docker compose down -v              # ⚠️ também apaga o volume do banco de dados

# Popula o banco com auditorias de teste (sem gastar cota das APIs).
# Crie uma conta no app antes: as auditorias vão para o primeiro usuário cadastrado.
docker compose exec backend python seed.py
```

### 🗄️ Banco de dados

O projeto usa **PostgreSQL** (via SQLAlchemy + psycopg). No Docker, os dados ficam no **volume nomeado** `postgres_data` e persistem entre reinicializações. As tabelas `users` e `audits` são criadas automaticamente quando o backend sobe.

Para explorar o banco, acesse o **pgAdmin** em http://localhost:5050 e entre com `PGADMIN_EMAIL` / `PGADMIN_PASSWORD`. O servidor **ModeraAI** já aparece cadastrado; na primeira conexão o pgAdmin pede a senha do banco (`POSTGRES_PASSWORD`).

> Dentro do pgAdmin, o host do banco é `postgres` e a porta é `5432` (não `localhost`). O PostgreSQL e o pgAdmin são expostos apenas em `127.0.0.1`, nunca na rede. Se você já tem um Postgres local na porta 5432, troque `POSTGRES_PORT` no `.env`.

<details>
<summary><b>Migrando dados de uma versão antiga (SQLite)</b></summary>

Se você usava o projeto antes da troca para o PostgreSQL, os dados antigos continuam no volume `moderaai_sqlite_data`. Para copiá-los (contas e histórico, com os mesmos IDs):

```bash
docker compose run --rm -v moderaai_sqlite_data:/sqlite:ro backend python scripts/migrate_sqlite_to_postgres.py /sqlite/moderaai.db
```

O script só copia se as tabelas do PostgreSQL estiverem vazias.
</details>

### 🔧 Solução de problemas

- **`Defina GEMINI_API_KEY no arquivo .env`** (ou outra variável): o `.env` não existe ou está com a chave vazia. Veja os passos 2 e 3.
- **Porta já em uso**: altere a porta correspondente no `.env`.
- **Instalei uma dependência nova (`requirements.txt` ou `package.json`)**: rode `docker compose up --build -V` para reconstruir as imagens e renovar o `node_modules` do container.
- **Hot reload do frontend não funciona (Windows/macOS)**: confirme `CHOKIDAR_USEPOLLING=true` no `.env`.
- **"Sua sessão expirou"**: o `JWT_SECRET` mudou ou o token venceu (24 h). Faça login novamente.

---

## ▶️ Como rodar o projeto localmente (sem Docker)

Você precisará de **dois terminais**: um para o Backend e outro para o Frontend. Requer Python 3.10+ e Node.js 18+.

### 🔹 1. Clone o repositório e configure o `.env`
```bash
git clone https://github.com/samarapalomalr/ModeraAI.git
cd ModeraAI
cp .env.example .env   # preencha GEMINI_API_KEY, APIFY_API_KEY e JWT_SECRET
```

### 🔹 2. Terminal 1: Backend (FastAPI)
```bash
cd backend

# Crie e ative o ambiente virtual
python -m venv venv
source venv/bin/activate        # Linux/macOS
# .\venv\Scripts\Activate      # Windows (PowerShell)

# Instale as dependências e inicie o servidor (permaneça na pasta backend/)
pip install -r requirements.txt
uvicorn app.main:app --reload
```
O backend estará em http://localhost:8000.

> Sem a variável `DATABASE_URL`, o backend usa um banco SQLite local (`backend/moderaai.db`), útil para testes rápidos. Para usar o PostgreSQL do Docker, defina por exemplo `DATABASE_URL=postgresql+psycopg://moderaai:<senha>@localhost:5432/moderaai`.

### 🔹 3. Terminal 2: Frontend (React / Vite)
```bash
cd frontend
npm install
npm run dev
```
O frontend estará em http://localhost:5173.

---

## 📋 Status do projeto

| Funcionalidade | Status | Issue / PR |
|---|---|---|
| Coleta de posts do Instagram (Apify) | ✅ Funcionando | #9 |
| Análise multimodal com Gemini e troca de modelo | ✅ Funcionando | #8 |
| Laudo com selo, categorias e comentários ofensivos | ✅ Funcionando | PR #31 |
| Cadastro, login e rotas protegidas (JWT) | ✅ Funcionando | PRs #23, #30 |
| Histórico privado por usuário | ✅ Funcionando | #12, #24 · PRs #19, #32 |
| PostgreSQL + pgAdmin no Docker | ✅ Funcionando | #27 · PR #33 |
| Endpoint principal de análise (`POST /analyze`) | ✅ Funcionando | #10 |
| Exportação do laudo em PDF | ✅ Funcionando | #28 · PR #34 |
| Seletor de plataformas | ✅ Entregue com Instagram (TikTok e YouTube em trabalho futuro) | #15 |
| Novas páginas (histórico e diretrizes) | 🟡 Parcial: histórico feito, diretrizes em trabalho futuro | #17 |
| Migrações versionadas (Alembic) | ⏳ Pendente | #27 |
| Suporte a TikTok e YouTube | ⏳ Pendente | #16, #25, #26 |
| Painel de gráficos e insights | ⏳ Pendente | #18 |
| Deploy em produção (Vercel + Render) | ⏳ Pendente | #13 |

### ⚠️ Limitações conhecidas
- A IA analisa uma amostra de até 30 comentários (os mais curtidos), não todos.
- Em vídeos e reels, apenas a capa é analisada visualmente.
- Os resultados dependem da cota e da disponibilidade do Apify e do Gemini.
- Links de imagem do Instagram expiram: laudos antigos podem aparecer sem a imagem.
- O laudo é gerado por IA e serve como apoio; decisões de moderação devem ser revisadas por uma pessoa.

---

## 🗂️ Planejamento e acompanhamento

- **Issues:** planejamento das tarefas por área (`[FRONT]`, `[BACK]`, `[AI]`, `[DB]`, `[DEPLOY]`, `[DOC]`) e registro do feedback de cada entrega.
- **Pull requests:** cada funcionalidade foi desenvolvida em uma branch própria e integrada à `main` por pull request.
- **Quadro kanban:** acompanhamento no [GitHub Projects](https://github.com/users/samarapalomalr/projects/6/views/1), com as colunas *Backlog do Produto*, *Sprint Backlog*, *Doing* e *Done*. Cada card tem um responsável do grupo, e as issues fechadas vão automaticamente para *Done*.
- **Trabalho futuro:** as issues que continuam abertas (#13, #16, #18, #25, #26 e o Alembic da #27), além da página de diretrizes da #17, registram o que fica para as próximas versões.
