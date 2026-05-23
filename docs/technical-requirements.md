# Technical Requirements Document (TRD)
## Client Setup Automation Agent

| Field | Detail |
|---|---|
| Document Version | 1.0 |
| Date | 2026-05-23 |
| Author | Divami Design Labs |
| Status | Draft |

---

## 1. System Overview

The Client Setup Agent is a locally-hosted web application that combines a conversational AI (Google Gemini) with a FastAPI backend to automate the 6-step client onboarding process. The operator interacts through a browser-based chat UI. The backend executes system-level actions (database queries, SSH commands, git operations) on behalf of the operator and reports results back into the conversation.

### Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                     Operator's Machine                      │
│                                                             │
│  ┌──────────────┐     ┌─────────────────────────────────┐  │
│  │  Browser UI  │────▶│       FastAPI Server            │  │
│  │ (chat UI)    │◀────│       main.py (:8001)           │  │
│  └──────────────┘     │                                 │  │
│                       │  ┌──────────┐  ┌─────────────┐ │  │
│                       │  │ agent.py │  │git_manager  │ │  │
│                       │  │ (Gemini) │  │.py (local)  │ │  │
│                       │  └──────────┘  └─────────────┘ │  │
│                       │  ┌──────────┐  ┌─────────────┐ │  │
│                       │  │db_manager│  │ssh_manager  │ │  │
│                       │  │.py       │  │.py          │ │  │
│                       │  └──────────┘  └─────────────┘ │  │
│                       └────────────┬────────────────────┘  │
└────────────────────────────────────┼────────────────────────┘
                                     │
              ┌──────────────────────┼───────────────────────┐
              │                      │                       │
              ▼                      ▼                       ▼
   ┌─────────────────┐   ┌─────────────────────┐  ┌────────────────┐
   │  PostgreSQL DB  │   │  Backend Server      │  │  UI Server     │
   │  (master DB)    │   │  (SSH/ubuntu)        │  │  (SSH/ubuntu)  │
   └─────────────────┘   └─────────────────────┘  └────────────────┘
```

---

## 2. Technology Stack

| Layer | Technology | Version |
|---|---|---|
| Language | Python | 3.11+ |
| Web Framework | FastAPI | 0.136+ |
| ASGI Server | Uvicorn | 0.46+ |
| AI Model | Google Gemini Flash Lite | gemini-flash-lite-latest |
| AI SDK | google-genai | 2.5+ |
| Database Driver | psycopg2-binary | 2.9+ |
| SSH Client | Paramiko | 5.0+ |
| Env Management | python-dotenv | 1.2+ |
| Package Manager | uv | latest |
| Frontend | HTML5 / Vanilla JS | — |
| Markdown Renderer | marked.js (CDN) | latest |

---

## 3. Project Structure

```
my-app/
├── main.py              # FastAPI app — all HTTP endpoints
├── agent.py             # Gemini AI session manager + system prompt
├── git_manager.py       # Local git operations (find, branch, push)
├── db_manager.py        # PostgreSQL connection and query execution
├── ssh_manager.py       # SSH session manager (connect, run commands)
├── static/
│   └── index.html       # Single-page chat UI (self-contained)
├── docs/
│   ├── business-requirements.md
│   └── technical-requirements.md
├── .env                 # Secrets (GEMINI_API_KEY) — not committed
├── pyproject.toml       # Project metadata and dependencies
└── .venv/               # Virtual environment (uv)
```

---

## 4. Component Specifications

### 4.1 agent.py — AI Conversation Manager

**Responsibility**: Maintains per-session conversation history with Gemini and holds the system prompt that encodes the full 6-step workflow.

**Key Design Decisions**:
- Sessions stored in-memory as a Python dict keyed by UUID session ID.
- Session state is lost on server restart — by design, each setup is a single continuous session.
- System prompt uses structured `[ACTION:TYPE:{...}]` tags to signal the frontend when to execute automated actions. The agent outputs these tags; the frontend intercepts and executes them.

**Action Tag Protocol**:

| Tag | Trigger | Executed By |
|---|---|---|
| `[ACTION:FIND_REPOS]` | Step 4 — search local machine for repos | Frontend → `/git/find-repos` |
| `[ACTION:CREATE_BRANCHES:BRANCH:SOURCE]` | Step 4 — create branches locally | Frontend → `/git/create-branch` (loop) |
| `[ACTION:GIT_PUSH_ALL:{"branch":"..."}]` | Step 4 — push branches to origin | Frontend → `/git/push-branch` (loop) |
| `[ACTION:DB_ACTIVATE:{...}]` | Step 2 — activate client in DB | Frontend → `/db/activate` |
| `[ACTION:SSH_CONNECT:{...}]` | Steps 5 & 6 — open SSH session | Frontend → `/ssh/connect` |
| `[ACTION:SSH_RUN:{"command":"..."}]` | Steps 5 & 6 — run remote command | Frontend → `/ssh/run` |

**Session Lifecycle**:
```
GET /session → new UUID → agent.chat(session_id, message) → Gemini API → response
POST /reset  → agent.reset(session_id) + ssh.disconnect(session_id)
```

---

### 4.2 git_manager.py — Local Git Operations

**Responsibility**: All git operations that run on the operator's local machine (not on remote servers).

**Functions**:

| Function | Description |
|---|---|
| `find_repos(search_path)` | Searches from home dir (depth 7) for each of the 8 known repo names using `find` |
| `get_branches(repo_path)` | Returns all local and remote branches via `git branch -a` |
| `create_branch(repo_path, source, new)` | `git fetch --all` → `git checkout source` → `git checkout -b new` |
| `push_branch(repo_path, branch)` | `git push --set-upstream origin branch` |

**Repo Search List**:
```python
REPO_NAMES = [
    "ui-mdl.smartmcs.io",
    "api-mdl.smartmcs.io",
    "api-client.smartmcs.io",
    "api-workorder.smartmcs.io",
    "api-analytics-cf.smartmcs.io",
    "ui-client.smartmcs.io",
    "wo-events-notifications",
    "api-issue",
]
```

**Error Handling**: Returns `{"success": False, "message": "..."}` on any failure. Never raises exceptions to the caller.

---

### 4.3 db_manager.py — Database Operations

**Responsibility**: Connects to the client master PostgreSQL database and activates the new client record.

**Function**: `activate_client(host, port, user, password, dbname, table, client_name)`

**Execution Flow**:
```sql
-- 1. Verify client exists
SELECT id, client_name, status FROM {table} WHERE client_name = %s;

-- 2. Activate
UPDATE {table} SET status = 'active' WHERE client_name = %s;
```

**Security**: Uses `psycopg2.sql.Identifier` for table name interpolation to prevent SQL injection. All values are passed as parameterized query arguments.

**Connection**: Uses `connect_timeout=10`. Connection is opened, used, and closed within a single function call — no connection pooling required.

**Error Handling**:
- `psycopg2.OperationalError` → connection failure message
- Client not found → explicit "not found" message
- All exceptions → `{"success": False, "message": str(e)}`

---

### 4.4 ssh_manager.py — SSH Session Manager

**Responsibility**: Maintains persistent SSH connections to remote servers (backend and UI) for the duration of a setup session.

**Class**: `SSHManager` (singleton instantiated in `main.py`)

**Methods**:

| Method | Description |
|---|---|
| `connect(session_id, pem_file, ip)` | Opens SSH connection, stored by session_id. Closes existing connection if one exists. Tries RSA key first, falls back to Ed25519. |
| `run(session_id, command)` | Executes command on the active connection. Returns stdout, stderr, and exit code. Timeout: 60 seconds. |
| `disconnect(session_id)` | Closes and removes the connection. Called on session reset. |

**Key Constraint**: SSH connections are in-memory only. If the server restarts (e.g., with `--reload`), connections are lost and the operator must reconnect. Run without `--reload` in production use.

**Authentication**: PEM file path is resolved via `os.path.expanduser`. Supports RSA and Ed25519 key types.

**Host Key Policy**: `AutoAddPolicy` — accepts all host keys. Acceptable for internal infrastructure use.

---

### 4.5 static/index.html — Chat UI

**Responsibility**: Single-page chat interface. Manages session lifecycle, renders messages with markdown, intercepts action tags, calls backend APIs, and injects results back into the conversation.

**Key Functions**:

| Function | Description |
|---|---|
| `init()` | Gets session ID from `/session`, sends opening message to agent |
| `sendMessage()` | Reads user input, appends user bubble, calls `sendToAgent()` |
| `sendToAgent(message)` | POSTs to `/chat`, renders response, calls `handleActions()` |
| `handleActions(responseText)` | Detects action tags via regex, calls appropriate backend API, injects result as system message |
| `appendActionCard(title, items, isError)` | Renders a result card (green or red) in the chat |
| `resetChat()` | Calls `/reset`, clears UI, restarts session |

**Action Tag Detection** (JavaScript regex):
```javascript
/\[ACTION:DB_ACTIVATE:(\{.*?\})\]/s       // DB activation
/\[ACTION:SSH_CONNECT:(\{.*?\})\]/s       // SSH connect
/\[ACTION:SSH_RUN:(\{.*?\})\]/s           // SSH command
/\[ACTION:GIT_PUSH_ALL:(\{.*?\})\]/s      // Local git push
/\[ACTION:FIND_REPOS\]/                    // Local repo search
/\[ACTION:CREATE_BRANCHES:([^:]+):([^\]]+)\]/  // Branch creation
```

**Conversation Loop for automated actions**:
```
agent response → detect action tag → call API → append result card
→ sendToAgent("[SYSTEM] result...") → agent decides next action → loop
```

---

## 5. API Endpoints

| Method | Path | Purpose |
|---|---|---|
| GET | `/` | Serves chat UI (index.html) |
| GET | `/session` | Returns a new UUID session ID |
| POST | `/chat` | Sends message to Gemini agent, returns response |
| POST | `/reset` | Clears agent session and SSH connection |
| GET | `/git/find-repos` | Searches local machine for all 8 repos |
| GET | `/git/branches` | Returns branches for a given repo path |
| POST | `/git/create-branch` | Creates a branch locally in one repo |
| POST | `/git/push-branch` | Pushes a branch to remote origin in one repo |
| POST | `/db/activate` | Connects to PostgreSQL and activates client |
| POST | `/ssh/connect` | Opens SSH connection to a remote server |
| POST | `/ssh/run` | Runs a command on the active SSH connection |
| POST | `/ssh/disconnect` | Closes the SSH connection |

---

## 6. Data Flow by Step

### Step 2 — Database Activation
```
User provides DB credentials (one field at a time via chat)
→ Agent outputs [ACTION:DB_ACTIVATE:{host, port, user, password, dbname, table, client_name}]
→ Frontend POSTs to /db/activate
→ db_manager.py opens psycopg2 connection → SELECT (verify) → UPDATE (activate)
→ Result injected as [SYSTEM] message into chat
→ Agent confirms success or reports error
```

### Step 4 — Git Branches
```
Agent outputs [ACTION:FIND_REPOS]
→ Frontend GETs /git/find-repos → subprocess find on local filesystem
→ Repo paths shown as action card + injected into chat
→ Agent asks source branch + client name
→ Agent outputs [ACTION:CREATE_BRANCHES:CLIENTNAME_PRODUCTION:source_branch]
→ Frontend loops over found repos → POST /git/create-branch for each
→ Agent asks to push → [ACTION:GIT_PUSH_ALL:{"branch":"..."}]
→ Frontend loops → POST /git/push-branch for each
```

### Steps 5 & 6 — SSH Deployment
```
Agent asks pem_file + IP
→ Agent outputs [ACTION:SSH_CONNECT:{"pem_file":"...","ip":"..."}]
→ Frontend POSTs to /ssh/connect → Paramiko opens connection, stored in memory
→ Agent outputs [ACTION:SSH_RUN:{"command":"ls /var/www/html"}]
→ Frontend POSTs to /ssh/run → command executed on remote server
→ stdout/stderr injected into chat
→ Agent reads output, decides next SSH_RUN → loop
```

---

## 7. Environment Variables

| Variable | Required | Description |
|---|---|---|
| `GEMINI_API_KEY` | Yes | Google AI Studio API key for Gemini |

Stored in `.env` file at project root. Loaded via `python-dotenv` at startup. Never committed to version control.

---

## 8. Security Considerations

| Area | Approach |
|---|---|
| Database credentials | Held in memory for the duration of one chat session only; never persisted to disk |
| PEM file | Path read from local filesystem; file contents never transmitted over the network |
| SQL injection | Parameterized queries + `psycopg2.sql.Identifier` for all dynamic values |
| SSH host keys | `AutoAddPolicy` acceptable for known internal infrastructure |
| API key | Stored in `.env`, excluded from version control via `.gitignore` |
| Gemini conversation | DB passwords and SSH credentials are transmitted to Gemini API as part of conversation history — operators should be aware of this |

> **Note on Gemini Data**: Because the operator types credentials into the chat, those credentials become part of the Gemini API conversation payload. For production use, consider a hybrid approach where the agent asks for credentials via a separate secure form field that is sent directly to the backend without being included in the Gemini chat history.

---

## 9. Deployment

### Local Development
```bash
# Install dependencies
uv venv .venv && source .venv/bin/activate
uv pip install fastapi uvicorn google-genai psycopg2-binary paramiko python-dotenv

# Run server
uvicorn main:app --port 8001

# Open in browser
http://localhost:8001
```

### Production Considerations
- Run without `--reload` to preserve SSH connections across requests.
- Use a process manager (e.g., `supervisord` or `systemd`) to keep the server running.
- Restrict access to `localhost` only — this tool is not intended to be exposed to the internet.
- Consider adding HTTP Basic Auth if multiple operators share the same machine.

---

## 10. Known Limitations

| Limitation | Impact | Mitigation |
|---|---|---|
| SSH connections lost on server restart | Operator must reconnect | Run without `--reload` |
| Gemini receives DB/SSH credentials in chat | Privacy concern | Future: separate credential input fields |
| Single concurrent session per server | Only one operator at a time | Acceptable for small ops teams |
| git push requires remote access configured | SSH keys must be set up for the git remote | Pre-requisite documented for operators |
| AWS EC2 creation not automated | Manual step via console | Step 3 guidance is conversational |
