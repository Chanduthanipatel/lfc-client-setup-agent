import uuid
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from agent import ClientSetupAgent, save_pattern
from git_manager import find_repos, get_branches, create_branch, push_branch
from db_manager import activate_client
from ssh_manager import SSHManager

app = FastAPI()
agent = ClientSetupAgent()
ssh = SSHManager()

app.mount("/static", StaticFiles(directory="static"), name="static")


class ChatRequest(BaseModel):
    session_id: str
    message: str


class CreateBranchRequest(BaseModel):
    repo_path: str
    source_branch: str
    new_branch: str


class PushBranchRequest(BaseModel):
    repo_path: str
    branch: str


class DBActivateRequest(BaseModel):
    host: str
    port: str
    user: str
    password: str
    dbname: str
    table: str
    client_name: str


class SSHConnectRequest(BaseModel):
    session_id: str
    pem_file: str
    ip: str


class SSHRunRequest(BaseModel):
    session_id: str
    command: str


@app.get("/")
def index():
    with open("static/index.html") as f:
        return HTMLResponse(f.read())


@app.get("/session")
def new_session():
    return {"session_id": str(uuid.uuid4())}


@app.post("/chat")
def chat(request: ChatRequest):
    response = agent.chat(request.session_id, request.message)
    return {"response": response}


@app.post("/reset")
def reset(request: ChatRequest):
    agent.reset(request.session_id)
    ssh.disconnect(request.session_id)
    return {"status": "reset"}


@app.get("/git/find-repos")
def find_git_repos(search_path: str = None):
    return find_repos(search_path)


@app.get("/git/branches")
def git_branches(repo_path: str):
    return {"branches": get_branches(repo_path)}


@app.post("/git/create-branch")
def git_create_branch(request: CreateBranchRequest):
    return create_branch(request.repo_path, request.source_branch, request.new_branch)


@app.post("/git/push-branch")
def git_push_branch(request: PushBranchRequest):
    return push_branch(request.repo_path, request.branch)


@app.post("/db/activate")
def db_activate(request: DBActivateRequest):
    return activate_client(
        host=request.host,
        port=request.port,
        user=request.user,
        password=request.password,
        dbname=request.dbname,
        table=request.table,
        client_name=request.client_name
    )


@app.post("/ssh/connect")
def ssh_connect(request: SSHConnectRequest):
    return ssh.connect(request.session_id, request.pem_file, request.ip)


@app.post("/ssh/run")
def ssh_run(request: SSHRunRequest):
    return ssh.run(request.session_id, request.command)


@app.post("/ssh/disconnect")
def ssh_disconnect(request: SSHConnectRequest):
    ssh.disconnect(request.session_id)
    return {"status": "disconnected"}


class LearnRequest(BaseModel):
    error: str
    context: str = ""
    solution: str


@app.post("/learn")
def learn(request: LearnRequest):
    pattern_id = save_pattern(request.error, request.context, request.solution)
    return {"status": "saved", "id": pattern_id}
