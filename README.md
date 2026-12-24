# Personal Chef

Assistente de cozinha construído com LangChain e LangGraph. Um supervisor coordena dois subagentes: um pesquisa receitas com Tavily e extrai o conteúdo das páginas com TinyFish, e o outro calcula as informações nutricionais da receita encontrada. A aplicação oferece uma API HTTP com FastAPI, com cadastro de usuários em PostgreSQL e autenticação JWT, e um script de exemplo que executa uma pesquisa pelo terminal.

## Requisitos

- Python 3.10 ou superior
- Chaves de API da [Groq](https://console.groq.com/keys), do [Google Gemini](https://aistudio.google.com/apikey) e da [Tavily](https://app.tavily.com/home)
- Acesso ao TinyFish MCP com autenticação OAuth
- PostgreSQL. O `docker-compose.yml` do repositório sobe uma instância local com Docker

As dependências Python estão listadas em `requirements.txt`. Os modelos são configurados no `agent.py` de cada agente, em `app/agents/`.

## Configuração

No PowerShell, na raiz do repositório, crie e ative um ambiente virtual:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Crie o arquivo local de variáveis de ambiente a partir do exemplo:

```powershell
Copy-Item .env.example .env
```

Edite `.env` e informe as chaves, a conexão com o banco e a configuração do JWT:

```dotenv
TAVILY_API_KEY=sua-chave-tavily
GROQ_API_KEY=sua-chave-groq
GOOGLE_API_KEY=sua-chave-google

# Opcional: mantém o login do TinyFish entre reinicializações
MCP_TOKEN_ENCRYPTION_KEY=sua-chave-fernet

# PostgreSQL
DB_HOST=localhost
DB_PORT=5432
DB_NAME=PersonalChiefAssistant
DB_USER=admin
DB_PASSWORD=sua-senha-do-banco

# Autenticação JWT
JWT_SECRET_KEY=uma-chave-secreta-longa
JWT_ALGORITHM=HS256
JWT_EXPIRE_MINUTES=60

# Opcionais: tracing e observabilidade com LangSmith
LANGSMITH_TRACING=false
LANGSMITH_API_KEY=sua-chave-langsmith
LANGSMITH_PROJECT=personal-chef
```

`.env` é um arquivo local e não deve ser commitado. O exemplo versionado não contém credenciais reais.

Os valores `DB_*` do `.env.example` (`personal_chef`, `postgres`) não correspondem ao container do `docker-compose.yml`. Para usar o banco do Docker, mantenha `DB_NAME=PersonalChiefAssistant` e `DB_USER=admin`, como no exemplo acima.

`JWT_SECRET_KEY` é obrigatória para login e para as rotas autenticadas. Gere um valor aleatório com:

```powershell
python -c "import secrets; print(secrets.token_urlsafe(64))"
```

`JWT_ALGORITHM` usa `HS256` por padrão, e `JWT_EXPIRE_MINUTES` define a validade do token (padrão: 60 minutos).

### Login do TinyFish

Na primeira conexão, o TinyFish abre o navegador para autenticação OAuth, com retorno em `http://localhost:8765/callback`. Para não repetir o login a cada reinicialização, defina `MCP_TOKEN_ENCRYPTION_KEY` com uma chave gerada por:

```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Com a chave definida, os tokens são gravados cifrados em `data/mcp-oauth`, pasta ignorada pelo Git. Sem ela, deixe a variável vazia ou remova a linha: os tokens ficam apenas na memória do processo. Se a chave for trocada, os tokens antigos são ignorados e um novo login é solicitado.

## Banco de dados

O `docker-compose.yml` sobe um PostgreSQL 18 na porta `5432`, com usuário `admin` e banco `PersonalChiefAssistant`. A senha é lida do arquivo `docker/postgres/postgres_password.txt`, e os dados ficam em `data/postgres`.

Crie o arquivo de senha (use a mesma senha em `DB_PASSWORD`) e inicie o container:

```powershell
New-Item -ItemType Directory -Force docker/postgres
Set-Content -NoNewline -Encoding ascii docker/postgres/postgres_password.txt "sua-senha-do-banco"
docker compose up -d
```

As tabelas são criadas automaticamente quando a API inicia.

## Executar a API

Com o ambiente virtual ativado, `.env` preenchido e o banco em execução, inicie o servidor na raiz do repositório:

```powershell
python -m app.api.main
```

Para desenvolvimento, com recarga automática ao salvar arquivos:

```powershell
uvicorn app.api.main:app --port 5000 --reload
```

A API estará em `http://127.0.0.1:5000`.

- Documentação interativa: `http://127.0.0.1:5000/docs`
- OpenAPI: `http://127.0.0.1:5000/openapi.json`
| Método | Rota | Autenticação | Descrição |
|--------|------|--------------|-----------|
| `POST` | `/users/` | Não | Cadastro de usuário |
| `POST` | `/auth/login` | Não | Login, retorna um token JWT |
| `GET` | `/users/me` | Bearer | Dados do usuário autenticado |
| `POST` | `/chat` | Bearer | Conversa com o agente |

A inicialização conecta-se ao banco e aos servidores MCP. Se algum deles estiver indisponível, a API não sobe.

O fluxo de uso é: cadastrar um usuário, fazer login para obter o token e enviá-lo no cabeçalho `Authorization: Bearer <token>` das rotas autenticadas.

### Cadastro de usuário

```powershell
$body = @{
  name = "Maria Silva"
  username = "mariasilva"
  password = "uma-senha-forte"
} | ConvertTo-Json

Invoke-RestMethod `
  -Uri "http://127.0.0.1:5000/users/" `
  -Method Post `
  -ContentType "application/json" `
  -Body $body
```

`name` e `username` exigem pelo menos 5 caracteres, e `password` aceita de 1 a 128. Campos extras são rejeitados. A senha é armazenada como hash Argon2id (via `pwdlib`), nunca em texto puro, e não aparece na resposta:

```json
{
  "id": 1,
  "name": "Maria Silva",
  "username": "mariasilva"
}
```

| Status | Situação |
|--------|----------|
| `201` | Usuário criado |
| `409` | `username` já está em uso |
| `422` | Corpo inválido |

### Login

```powershell
$body = @{
  username = "mariasilva"
  password = "uma-senha-forte"
} | ConvertTo-Json

$login = Invoke-RestMethod `
  -Uri "http://127.0.0.1:5000/auth/login" `
  -Method Post `
  -ContentType "application/json" `
  -Body $body

$headers = @{ Authorization = "Bearer $($login.access_token)" }
```

Resposta:

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIs...",
  "token_type": "bearer",
  "expires_in": 3600
}
```

`expires_in` está em segundos. Usuário inexistente e senha errada retornam o mesmo `401` (`Usuário ou senha inválidos.`), sem revelar qual dos dois falhou.

### Usuário autenticado

```powershell
Invoke-RestMethod -Uri "http://127.0.0.1:5000/users/me" -Headers $headers
```

Retorna `id`, `name` e `username` do dono do token. Token ausente, inválido, expirado ou de usuário removido retorna `401`.

### Conversa com o agente

Exemplo de requisição (usa o `$headers` do login):

```powershell
$body = @{
  message = "Sugira uma receita de lasanha à bolonhesa e informe os ingredientes."
  thread_id = "cozinha-1"
} | ConvertTo-Json

Invoke-RestMethod `
  -Uri "http://127.0.0.1:5000/chat" `
  -Method Post `
  -Headers $headers `
  -ContentType "application/json" `
  -Body $body
```

Formato da requisição:

```json
{
  "message": "Sugira uma receita de lasanha à bolonhesa.",
  "thread_id": "cozinha-1"
}
```

`message` e `thread_id` são obrigatórios e devem ser strings não vazias. `thread_id` aceita até 128 caracteres. A resposta contém o texto produzido pelo agente e o mesmo identificador:

```json
{
  "response": "...",
  "thread_id": "cozinha-1"
}
```

A conversa é isolada por usuário: internamente o `thread_id` vira `user:<id>:<thread_id>`, então dois usuários com o mesmo `thread_id` não compartilham histórico. O checkpoint atual é `InMemorySaver`: o histórico fica apenas na memória do processo e se perde quando a API reinicia.

O nome e o id do usuário autenticado são passados ao agente como contexto (`UserContext`), e a ferramenta `get_username` permite ao agente de receitas consultar o nome de quem está conversando.

| Status | Situação |
|--------|----------|
| `200` | Resposta do agente |
| `401` | Token ausente ou inválido |
| `422` | Corpo inválido |
| `502` | Falha ao processar a mensagem no agente |

## Executar o exemplo de terminal

O script `scripts/run_agent.py` conecta-se aos servidores MCP, monta os agentes e executa uma solicitação de exemplo sobre lasanha:

```powershell
python -m scripts.run_agent
```

## Agentes e ferramentas

`mount_agents`, em `app/agents/factory.py`, abre as conexões MCP e monta os três agentes. Os subagentes são entregues ao supervisor como ferramentas.

| Agente | Modelo | Ferramentas | Função |
|--------|--------|-------------|--------|
| Supervisor | `openai/gpt-oss-120b` (Groq) | `recipes_agent`, `nutrition_facts_agent`, `get_user_request`, `get_recipe` | Interpreta o pedido, delega e monta a resposta final |
| Receitas | `gemini-3.8-flash` (Google) | `tavily_search`, `tinyFish_fetch_content`, `get_username`, `get_food_allergies` | Pesquisa uma receita na web e a devolve como `RecipeSchema` |
| Informações nutricionais | `gemini-3.8-flash` (Google) | Nenhuma | Analisa os ingredientes da receita e devolve `NutritionAnalysisSchema` |

O supervisor chama primeiro o agente de receitas. A receita fica salva no estado do supervisor, de onde o agente de informações nutricionais a lê. Sem receita no estado, ele não executa a análise.

O supervisor também usa três middlewares:

- **Resumo do histórico**, com `openai/gpt-oss-20b`.
- **Seleção de ferramentas**, com `qwen/qwen3.8-27b`. Os dois subagentes estão sempre disponíveis.
- **Intervenção humana (human-in-the-loop)**: chamadas a `recipes_agent` são interrompidas à espera de uma decisão do tipo `respond`.

As ferramentas externas têm wrappers próprios:

- **Tavily** encontra páginas relevantes, com limite de cinco pesquisas por execução. A API e o script definem o contador em `tavily_state`; no LangGraph CLI, cada execução recebe um contador próprio.
- **TinyFish** extrai o conteúdo das páginas pelo servidor MCP, com OAuth.

## Estrutura do projeto

```text
.
├── app/
│   ├── agents/
│   │   ├── supervisor/                # Orquestrador
│   │   │   ├── agent.py               # Modelos, middlewares e construção do agente
│   │   │   ├── prompts.py
│   │   │   ├── state.py               # Estado compartilhado com os subagentes
│   │   │   └── tools.py               # Ferramentas de leitura do estado
│   │   ├── recipes/                   # Subagente de receitas
│   │   │   ├── agent.py
│   │   │   ├── prompts.py
│   │   │   ├── schemas.py             # Resposta estruturada
│   │   │   └── tool_wrapper.py        # Expõe o subagente como ferramenta
│   │   ├── nutrition_facts/           # Subagente de informações nutricionais
│   │   │   ├── agent.py
│   │   │   ├── prompts.py
│   │   │   ├── schemas.py
│   │   │   └── tool_wraper.py
│   │   └── factory.py                 # Montagem dos agentes
│   ├── api/
│   │   ├── dtos/                      # Contratos de entrada e saída (Pydantic)
│   │   │   ├── chat_dto.py
│   │   │   ├── login_dto.py
│   │   │   └── user_dto.py
│   │   ├── models/                    # Tabelas do banco (SQLModel)
│   │   │   └── user_model.py
│   │   ├── providers/                 # Conexão com o PostgreSQL
│   │   │   └── database_provider.py
│   │   ├── repositories/              # Acesso a dados
│   │   │   └── user_repository.py
│   │   ├── routes/                    # Rotas FastAPI
│   │   │   ├── auth_router.py
│   │   │   ├── chat_router.py
│   │   │   └── users_router.py
│   │   ├── services/                  # Regras de negócio
│   │   │   ├── auth_service.py
│   │   │   └── user_service.py
│   │   ├── deps.py                    # Dependências injetadas (sessão, services, usuário atual)
│   │   ├── lifespan.py                # Inicialização do banco, MCP e agente
│   │   └── main.py                    # Aplicação FastAPI
│   ├── core/
│   │   ├── context.py                 # Usuário repassado aos agentes
│   │   └── state.py                   # Contador de pesquisas Tavily
│   ├── mcp/
│   │   └── connections.py             # Conexões MCP e armazenamento dos tokens OAuth
│   └── tools/                         # Wrappers e controles das ferramentas
│       ├── tavily_tool.py
│       ├── tinyfish_tool.py
│       ├── tool_registry.py           # Abre as conexões e distribui as ferramentas
│       └── user_tool.py
├── docker/                            # Arquivos de suporte ao Docker (senha do Postgres)
├── scripts/
│   └── run_agent.py                   # Execução de exemplo pelo terminal
├── config.py                          # Leitura de variáveis de ambiente obrigatórias
├── .env.example                       # Modelo de variáveis de ambiente
├── docker-compose.yml
├── langgraph.json                     # Configuração do LangGraph CLI
└── requirements.txt
```

Em `app/api` e `app/tools`, os arquivos seguem o sufixo da pasta em que estão: `*_dto.py`, `*_model.py`, `*_provider.py`, `*_repository.py`, `*_router.py`, `*_service.py` e `*_tool.py`. Em `app/agents`, cada agente tem sua pasta, com os mesmos nomes de arquivo.

Cada requisição recebe sua própria sessão de banco via `Depends`, e as camadas recebem suas dependências pelo construtor: rota → service → repository. As rotas protegidas usam a dependência `CurrentUserDep`, que valida o token Bearer e carrega o usuário.

## LangGraph CLI

`langgraph.json` registra o grafo `personal_chef`, criado por `mount_studio_agent` em `app/agents/factory.py`. Ele inclui o supervisor e os dois subagentes. Para abrir no LangGraph Studio, com o ambiente virtual ativado:

```powershell
langgraph dev
```

O servidor monta o grafo a cada execução, o que reabre as conexões MCP. O histórico usa a persistência do próprio LangGraph no lugar do `InMemorySaver`.

## Solução de problemas

- **Variável de ambiente ausente:** confirme que `.env` existe na raiz e contém `TAVILY_API_KEY`, `GROQ_API_KEY` e `GOOGLE_API_KEY` válidas.
- **`Missing required database environment variables`:** faltam variáveis `DB_*` no `.env`.
- **Falha ao conectar no banco:** confirme que o container está rodando (`docker compose ps`) e que `DB_USER`, `DB_NAME` e `DB_PASSWORD` coincidem com o `docker-compose.yml` e o arquivo de senha.
- **`Missing required environment variable: JWT_SECRET_KEY`:** defina `JWT_SECRET_KEY` no `.env`. Sem ela, o login e as rotas autenticadas falham.
- **`401` nas rotas autenticadas:** envie o cabeçalho `Authorization: Bearer <token>`. Se o token expirou, faça login de novo. Tokens emitidos antes de trocar `JWT_SECRET_KEY` deixam de valer.
- **Falha na inicialização ou ferramenta MCP indisponível:** verifique a conectividade com os servidores Tavily e TinyFish e a autenticação OAuth do TinyFish.
- **Login do TinyFish solicitado a cada reinicialização:** defina `MCP_TOKEN_ENCRYPTION_KEY` no `.env`.
- **Erro 502 em `/chat`:** a API não conseguiu completar a chamada ao agente. Confira os logs do servidor, as chaves e a disponibilidade dos serviços externos.
- **PowerShell bloqueia a ativação do ambiente virtual:** se a política local impedir `Activate.ps1`, execute os comandos usando o interpretador do ambiente diretamente, por exemplo `\.venv\Scripts\python.exe -m pip install -r requirements.txt` e `\.venv\Scripts\python.exe -m uvicorn app.api.main:app --port 5000 --reload`.
