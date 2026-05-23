# Business Requirements Document (BRD)
## Client Setup Automation Agent

| Field | Detail |
|---|---|
| Document Version | 1.0 |
| Date | 2026-05-23 |
| Author | Divami Design Labs |
| Status | Draft |

---

## 1. Executive Summary

Setting up a new client on the SmartMCS platform currently requires a human operator to manually execute a series of steps across multiple systems — a local signup portal, a PostgreSQL master database, AWS EC2, GitHub repositories, a backend Linux server, and a frontend Linux server. This process is error-prone, time-consuming, and depends on institutional knowledge held by a small number of team members.

This document defines the business requirements for an AI-powered conversational agent that guides an operator through all six setup steps in a single chat session, executing actions automatically on their behalf wherever possible.

---

## 2. Problem Statement

### 2.1 Current Pain Points

| Pain Point | Impact |
|---|---|
| Steps are spread across 6 different systems | High cognitive load; easy to miss a step |
| No documented single source of truth | New team members take weeks to onboard |
| Manual SQL execution on production database | Risk of human error; accidental data corruption |
| Manual SSH and command execution | Typos in commands cause deployment failures |
| Git branch naming is inconsistent | Breaks downstream CI/CD pipelines |
| Process takes 2–4 hours per client | High operational cost per new client |

### 2.2 Opportunity

A guided conversational agent can reduce setup time to under 30 minutes, eliminate manual errors, and allow any authorized operator to onboard a new client without needing deep institutional knowledge.

---

## 3. Scope

### 3.1 In Scope
- Guiding the operator through all 6 client setup steps
- Automatically activating the client record in the master database
- Automatically finding git repositories on the operator's local machine and creating branches
- Pushing branches to remote origin
- SSHing into backend and frontend servers and executing deployment commands
- Providing step-by-step guidance for AWS EC2 instance creation

### 3.2 Out of Scope
- Automated AWS EC2 instance provisioning via API (operator uses AWS Console)
- Creating or managing Jira tickets
- Sending client welcome emails
- DNS configuration

---

## 4. Stakeholders

| Stakeholder | Role | Interest |
|---|---|---|
| Operations Team | Primary users | Faster, error-free client onboarding |
| Engineering Team | System owners | Fewer rollback incidents caused by manual errors |
| Client / New Customer | End beneficiary | Faster time-to-live |
| Management | Sponsor | Reduced operational cost per client |

---

## 5. Business Requirements

### Step 1 — Client Signup

**BR-01**: The agent must collect the client's full name, email address, and initial password from the operator.

**BR-02**: The agent must collect the local signup URL from the operator and instruct them to open it in an incognito browser window, as the signup functionality is hidden from the public.

**BR-03**: The agent must guide the operator through accepting the confirmation email and setting the password before proceeding to Step 2.

**BR-04**: The agent must not proceed to Step 2 until the operator confirms the account is created and the password is set.

---

### Step 2 — Database Activation

**BR-05**: The agent must collect all database credentials from the operator: host, port, username, password, database name, and table name.

**BR-06**: The agent must automatically connect to the PostgreSQL database using the provided credentials and activate the client record by running the required SQL queries without requiring the operator to copy-paste SQL manually.

**BR-07**: The agent must verify the client record exists before attempting the update, and report an error clearly if the client is not found.

**BR-08**: The default master database is `df_stage_client_master` and the default table is `global_clients`. The agent must suggest these defaults but allow the operator to override them.

---

### Step 3 — AWS EC2 Instance

**BR-09**: The agent must guide the operator through creating a new EC2 instance from an existing AMI (Amazon Machine Image) that matches the client template.

**BR-10**: The agent must collect all required EC2 configuration from the operator: AMI name/ID, instance name, tags, instance type, key pair name, key pair type, private key file format, security group choice (new or existing), and storage size.

**BR-11**: The agent must present common instance type options (t2.micro, t2.small, t2.medium, t3.small, t3.medium) to help the operator choose.

**BR-12**: The agent must instruct the operator to confirm once the instance is running before moving to Step 4.

---

### Step 4 — Git Branch Creation

**BR-13**: The agent must automatically search the operator's local machine for the following repositories:
- `ui-mdl.smartmcs.io`
- `api-mdl.smartmcs.io`
- `api-client.smartmcs.io`
- `api-workorder.smartmcs.io`
- `api-analytics-cf.smartmcs.io`
- `ui-client.smartmcs.io`
- `wo-events-notifications`
- `api-issue`

**BR-14**: If any repository is not found on the local machine, the agent must notify the operator and provide the clone URL so they can clone it before proceeding.

**BR-15**: The agent must ask the operator which existing client branch to use as the source (e.g., `EXISTINGCLIENT_PRODUCTION`) before creating new branches.

**BR-16**: The agent must create a new branch in each repository using the naming convention `CLIENTNAME_PRODUCTION`, where `CLIENTNAME` is the new client's name in uppercase.

**BR-17**: The agent must offer to push the newly created branches to remote origin automatically.

---

### Step 5 — Backend Server Deployment

**BR-18**: The agent must connect to the backend server via SSH using the operator-provided PEM file and IP address, without requiring the operator to open a terminal.

**BR-19**: The agent must automatically execute deployment commands on the backend server: `git fetch`, `git checkout` to the new branch, and environment variable inspection.

**BR-20**: The agent must display the current `.env` contents and guide the operator through identifying which variables need to change for the new client. The operator must be able to specify the new values, and the agent must update the variables automatically.

**BR-21**: The agent must confirm each command's output before proceeding to the next command.

---

### Step 6 — Frontend (UI) Server Deployment

**BR-22**: The agent must connect to the UI server via SSH using the operator-provided PEM file and IP address.

**BR-23**: The agent must automatically create a new folder for the client at `/var/www/html/CLIENTNAME` on the UI server.

**BR-24**: The agent must copy all repository contents from the template client folder to the new client folder.

**BR-25**: The agent must create Apache configuration files for the new client:
- `CLIENTNAME_client_connectfacts_in.conf`
- `CLIENTNAME_mdl_connectfacts_in.conf`

**BR-26**: The agent must ask the operator if the Apache config files need to be populated and offer to help populate them from a template.

---

## 6. Non-Functional Requirements

| Requirement | Description |
|---|---|
| **NFR-01 Usability** | The agent must use plain English and never require the operator to know technical commands |
| **NFR-02 Safety** | The agent must ask one question at a time and confirm before executing irreversible actions |
| **NFR-03 Transparency** | Every automated action must be displayed to the operator with its result |
| **NFR-04 Recoverability** | If any step fails, the agent must report the error clearly and guide the operator to resolve it before retrying |
| **NFR-05 Access Control** | The agent runs locally; credentials are never stored beyond the current session |

---

## 7. Success Criteria

| Metric | Target |
|---|---|
| Time to onboard a new client | < 30 minutes |
| Steps requiring manual terminal commands | 0 (except AWS Console) |
| Errors caused by wrong branch naming | 0 |
| Operator experience required | Minimal (no Linux expertise needed) |

---

## 8. Assumptions

- The operator has network access to the master database from their machine.
- The operator has SSH access (valid PEM file) for both backend and frontend servers.
- Git repositories already exist in the organization's version control system.
- AWS credentials (console access) are available to the operator.
- The SmartMCS platform uses Ubuntu servers with Apache2 as the web server.
