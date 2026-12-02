# 🛡️ ModeraAI - Auditor e Moderador de Conteúdo com IA Multimodal

Trabalho prático desenvolvido para a disciplina de **Programação Web** do curso de Ciência da Computação da **Universidade Federal de Ouro Preto (UFOP)**.

### 👥 Integrantes do Grupo 
- Ciro Junio 
- Estefanio Miko
- Joao Pedro
- Samara Paloma

---

## 📌 Sobre o projeto

O **ModeraAI** é uma solução Full-Stack de Inteligência e Segurança Digital que utiliza IA Generativa e Visão Computacional para moderar e auditar publicações em redes sociais e plataformas. Através de uma arquitetura baseada em FastAPI e React, a aplicação automatiza o ciclo completo desde a coleta de dados de uma publicação até a geração de relatórios de segurança e toxicidade. O sistema utiliza o **Google Gemini** para processar simultaneamente a imagem, a legenda e os comentários da publicação, garantindo uma análise contextual profunda sobre discursos de ódio, conteúdo ofensivo, sensacionalismo e adequação etária.

---

## 🧠 Funcionalidades

O fluxo de dados foi projetado para ser linear, seguro e eficiente:

1. **Entrada:** O usuário insere a URL de um post do Instagram na interface web.
2. **Coleta (Scraping):** O backend via FastAPI aciona a API do Apify para extrair os dados da publicação (legenda, URL da imagem e comentários recentes).
3. **Processamento Multimodal:** A legenda, os comentários e o elemento visual do post são enviados ao Google Gemini. A IA analisa o conteúdo visual e textual de forma integrada.
4. **Inteligência de Moderação:** O sistema calcula o **Toxicity & Harm Score** (Score de Toxicidade e Risco), classifica categorias sensíveis (discurso de ódio, violência, profanação, assédio) e sugere a indicação etária.
5. **Entrega:** O frontend renderiza um dashboard com alertas visuais de segurança, trechos destacados de comentários ofensivos, justificativas da IA e recomendações de moderação.

---

## 🏗️ Arquitetura do Sistema

A aplicação segue uma arquitetura cliente-servidor desacoplada:

`Frontend (React - Vercel)` ➔ `Backend (FastAPI)` ➔ `API de IA (Google Gemini)` ➔ `Coleta de dados (Apify)`

---

### 🔄 Fluxo da Aplicação

1. O usuário insere a URL de um post do Instagram no frontend.
2. O frontend envia a requisição de análise para o backend.
3. O backend coleta mídias, legenda e comentários via Apify.
4. Os dados coletados são submetidos ao Google Gemini com diretrizes estritas de moderação.
5. A IA gera o diagnóstico de segurança, pontuação de toxicidade e recomendações.
6. O backend estrutura os dados retornados.
7. O frontend exibe os alertas e métricas no dashboard de moderação.

---

### 🧱 Estrutura do backend (arquitetura em camadas)

```
backend/app/
├── api/              # Apresentação: routes/ (FastAPI) e schemas/ (DTOs)
├── services/         # Casos de uso (AnalysisService, AuditService, MediaService)
├── domain/           # Regras puras: interfaces/ (contratos), scoring, normalizers
├── repositories/     # Persistência (SQLAlchemy)
├── infrastructure/   # Adaptadores: ai/ (Gemini), scraping/ (Apify), cache/, database/
├── core/             # config, exceções e injeção de dependências (dependencies.py)
└── utils/
```

Fluxo de dependências: `api → services → domain ← infrastructure / repositories`.
Os serviços dependem apenas de interfaces (`domain/interfaces`); as implementações concretas são ligadas em `core/dependencies.py` (princípios SOLID, em especial DIP e SRP).

## ⚙️ Tecnologias Utilizadas

### Frontend
- React
- Vite
- Axios
- Vercel (deploy)

### Backend
- Python
- FastAPI
- SQLAlchemy + PostgreSQL (usuários e histórico de auditorias)

### Inteligência Artificial
- Google Gemini

### Coleta de Dados
- Apify

### Infraestrutura
- Docker e Docker Compose
- pgAdmin (interface web do banco de dados)

---

## 🐳 Como rodar com Docker (recomendado)

Com o Docker, **frontend, backend e a interface do banco sobem juntos com um único comando**, sem instalar Python ou Node na sua máquina.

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

# 3. Abra o .env e preencha GEMINI_API_KEY, APIFY_API_KEY, POSTGRES_PASSWORD,
#    PGADMIN_EMAIL e PGADMIN_PASSWORD

# 4. Suba tudo (a primeira vez demora por causa do build)
docker compose up --build
```

> 🔐 **Login obrigatório:** `/analyze` e `/audits` exigem o header `Authorization: Bearer <token>`. Crie uma conta pela interface (ou em `POST /auth/register`). Cada usuário vê apenas o próprio histórico.

### Serviços disponíveis

| Serviço | URL | Descrição |
|---|---|---|
| Frontend (React + Vite) | http://localhost:5173 | Interface da aplicação |
| Backend (FastAPI) | http://localhost:8000 | API (documentação interativa em http://localhost:8000/docs) |
| pgAdmin | http://localhost:5050 | Interface web do PostgreSQL (login com `PGADMIN_EMAIL` / `PGADMIN_PASSWORD`) |
| PostgreSQL | `localhost:5432` | Banco de dados (só na sua máquina, para psql/DBeaver) |

> As portas podem ser alteradas no `.env` (`FRONTEND_PORT`, `BACKEND_PORT`, `POSTGRES_PORT`, `PGADMIN_PORT`).

### Variáveis de ambiente (`.env`)

| Variável | Obrigatória | Descrição |
|---|---|---|
| `GEMINI_API_KEY` | ✅ | Chave da API do Google Gemini |
| `APIFY_API_KEY` | ✅ | Token da API do Apify |
| `JWT_SECRET` | ⚠️ | Segredo dos tokens de login. Gere com `openssl rand -hex 32`. Obrigatório (32+ caracteres) quando `ENVIRONMENT=production` |
| `ENVIRONMENT` | ❌ | `development` (padrão) ou `production`. Em produção o backend não sobe com chaves faltando ou `JWT_SECRET` fraco |
| `GEMINI_MODEL` | ❌ | Modelo do Gemini (padrão: `gemini-3.5-flash-lite`) |
| `POSTGRES_PASSWORD` | ✅ | Senha do PostgreSQL. Use só letras e números (`openssl rand -hex 24`) |
| `POSTGRES_USER` / `POSTGRES_DB` | ❌ | Usuário e nome do banco (padrão: `moderaai`) |
| `PGADMIN_EMAIL` / `PGADMIN_PASSWORD` | ✅ | Login do pgAdmin. Só valem na primeira subida (ficam salvos no volume `pgadmin_data`) |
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

O projeto usa **PostgreSQL** (via SQLAlchemy + psycopg). No Docker, os dados ficam no **volume nomeado** `postgres_data` e persistem entre reinicializações. As tabelas (`users`, `audits`) são criadas automaticamente quando o backend sobe.

Para explorar o banco, acesse o **pgAdmin** em http://localhost:5050 e entre com `PGADMIN_EMAIL` / `PGADMIN_PASSWORD`. O servidor **ModeraAI** já aparece cadastrado; na primeira conexão o pgAdmin pede a senha do banco (`POSTGRES_PASSWORD`).

> O PostgreSQL e o pgAdmin são expostos apenas em `127.0.0.1`, nunca na rede. Se você já tem um Postgres local na porta 5432, troque `POSTGRES_PORT` no `.env`.

**Migrando dados de uma versão antiga (SQLite):** se você usava o projeto antes da troca para o PostgreSQL, os dados antigos continuam no volume `moderaai_sqlite_data`. Para copiá-los (contas e histórico, com os mesmos IDs):

```bash
docker compose run --rm -v moderaai_sqlite_data:/sqlite:ro backend python scripts/migrate_sqlite_to_postgres.py /sqlite/moderaai.db
```

O script só copia se as tabelas do PostgreSQL estiverem vazias.

### 🔧 Solução de problemas

- **`Defina GEMINI_API_KEY no arquivo .env`**: o `.env` não existe ou está com a chave vazia. Veja o passo 2 e 3.
- **Porta já em uso**: altere a porta correspondente no `.env`.
- **Instalei uma dependência nova (`requirements.txt` ou `package.json`)**: rode `docker compose up --build -V` para reconstruir as imagens e renovar o `node_modules` do container.
- **Hot reload do frontend não funciona (Windows/macOS)**: confirme `CHOKIDAR_USEPOLLING=true` no `.env`.

---

## ▶️ Como rodar o projeto localmente (sem Docker)

Você precisará de **dois terminais**: um para o Backend e outro para o Frontend. Requer Python 3.10+ e Node.js 18+.

### 🔹 1. Clone o repositório e configure o `.env`
```bash
git clone https://github.com/samarapalomalr/ModeraAI.git
cd ModeraAI
cp .env.example .env   # preencha GEMINI_API_KEY e APIFY_API_KEY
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
O backend estará em http://localhost:8000. Sem Docker, o banco é criado automaticamente em `backend/moderaai.db`.

### 🔹 3. Terminal 2: Frontend (React / Vite)
```bash
cd frontend
npm install
npm run dev
```
O frontend estará em http://localhost:5173.
