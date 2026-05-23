# Client Setup Assistant — How It Works

## What is this?

Think of it as your personal assistant that sits next to you when you are setting up a new client on the SmartMCS platform.

Instead of you having to remember every step, run commands manually, copy-paste SQL queries, or SSH into servers yourself — **you just chat with it**. You type answers to its questions, and it does all the technical work automatically in the background.

It runs in your browser at **http://localhost:8001**.

---

## How does a conversation look?

You open the browser, and the assistant greets you and starts asking questions — one at a time, in order. You answer. It acts. Simple as that.

    Assistant:  What is the client's full name?
    You:        Acme Corp
    Assistant:  What is the client's email address?
    You:        acme@example.com
    Assistant:  Great! Now please open this URL in an incognito window and sign up...
    [you do that and confirm]
    Assistant:  Perfect! Moving to Step 2 — activating the client in the database...
    [it connects to the database and runs the query automatically]

You are never asked to open a terminal or run a command yourself.

---

## The 6 Steps It Follows

### Step 1 — Create the Client Account (Signup)

The assistant collects the client's name, email, and password from you. It then tells you to open the signup URL in an incognito browser window, fill in the form, and click the confirmation link in the email. Once you confirm it is done, it moves on.

**What you do:** Fill out the signup form in a browser.
**What the assistant does:** Guides you through it with exact instructions.

---

### Step 2 — Activate the Client in the Database

The assistant asks for your PostgreSQL database credentials (host, port, username, password, database name, and table name). Once you provide them, it connects to the database automatically and runs the activation query — no SQL knowledge needed from you.

**What you do:** Provide the database credentials.
**What the assistant does:** Connects to the database and activates the client record.

---

### Step 3 — Create the AWS EC2 Instance

The assistant guides you through the AWS Console step by step — which AMI to pick, instance name, instance type, key pair setup, security group, and storage. This step is done through the browser (AWS Console) with the assistant telling you exactly where to click.

**What you do:** Click through the AWS Console following the assistant's instructions.
**What the assistant does:** Tells you exactly what to select at each screen.

---

### Step 4 — Create Git Branches

The assistant automatically searches your local machine for all the SmartMCS repositories. It then asks you which source branch to copy from and what the new client name should be. It creates the branches in all repositories at once and then pushes them to the remote — all automatically.

**What you do:** Tell it the source branch name and new client name.
**What the assistant does:** Finds repos on your Mac, creates branches, pushes to origin.

---

### Step 5 — Set Up the Backend Server

The assistant connects to the backend server over SSH using your PEM key file. It then:
- Lists all the repo folders on the server
- Fetches the latest code (handling git credentials securely — no password prompts)
- Checks out the new client branch
- Shows you the current environment variables
- Asks which ones need to change for the new client and updates them

**What you do:** Provide the PEM file path, server IP, and tell it which env variables to change.
**What the assistant does:** SSHes into the server and runs every command automatically.

---

### Step 6 — Set Up the UI (Frontend) Server

The assistant connects to the frontend server over SSH. It then:
- Creates a new client folder by copying from an existing template folder
- Creates the Apache config files by copying from an existing config and replacing the domain name
- Optionally enables the new sites in Apache and reloads it

**What you do:** Confirm the template folder and existing config file to copy from.
**What the assistant does:** SSHes in, copies files, updates domain names, reloads Apache.

Once this is done, it congratulates you — the new client is live.

---

## What Happens Behind the Scenes?

Every time the assistant needs to do something technical, it outputs a hidden instruction tag (like a command). The browser intercepts this tag, calls the right API on your local machine, runs the operation, and feeds the result back into the conversation — all in under a second.

You never see any of this. From your side, it just works.

    You type an answer
          |
          v
    AI understands what to do next
          |
          v
    Browser calls your local server (database / SSH / git)
          |
          v
    Result comes back into the chat
          |
          v
    AI reads the result and continues the conversation

---

## Does It Remember Things?

Yes — across sessions. If an error occurs during setup (like a git credential failure on the server), the assistant learns the fix and saves it. The next time the same error happens in a future session, it applies the fix automatically without asking you to explain it again.

---

## What It Will NOT Do

- Answer general knowledge questions (capitals, weather, coding help unrelated to the setup, etc.)
- Skip steps or jump ahead
- Tell you to run commands manually — it always runs them for you
- Use interactive prompts over SSH (it handles credentials differently to avoid them)

---

## How to Start

1. Make sure the server is running:
   Open a terminal in the project folder and run:
   `uvicorn main:app --port 8001`

2. Open your browser and go to:
   `http://localhost:8001`

3. The assistant will greet you and begin Step 1 automatically.

4. To start over at any time, click the Restart button in the top right corner of the chat.

---

## Quick Reference — What You Need Ready

| Step | What to have ready |
|------|--------------------|
| Step 1 | Client name, email, password, signup URL |
| Step 2 | DB host, port, username, password, database name, table name |
| Step 3 | AWS Console access, AMI name, instance type preference |
| Step 4 | Source branch name (e.g. existingclient_PRODUCTION), new client name |
| Step 5 | PEM file path, backend server IP, Bitbucket username and app password |
| Step 6 | PEM file path, UI server IP, template folder name, template conf file name |
