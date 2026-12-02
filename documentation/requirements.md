# System Requirements & Architecture Plan
**Project:** Predictive IT Helpdesk and Ticket Analytics System  
**Author:** Vikas Kushwaha (`vikas-kush`)  
**Phase:** Week 1 — Project Planning & Environment Setup  

---

## 1. Problem & Goal
Internal IT support teams often lose valuable time manually reading, sorting, and routing incoming support requests before troubleshooting even begins. Without automated triage or live Service Level Agreement (SLA) tracking, urgent issues get buried, deadlines slip, and managers lack visibility into team workload.

The **Predictive IT Helpdesk and Ticket Analytics System** solves this by combining a role-based helpdesk web application with a dual Machine Learning pipeline and an automated SLA rule engine. When a customer submits an issue, the system automatically predicts its **category** and **estimated resolution time**, calculates **SLA deadlines and risk flags**, and gives IT managers live operational analytics.

### Key Goals
* **Structured Ticket Lifecycle:** Track tickets across clear states (`Open` → `In Progress` → `On Hold` → `Resolved` → `Closed`) with a complete audit trail.
* **Dual ML Triage Pipeline:** Automatically classify ticket categories (Classification Model A) and estimate resolution time in hours (Regression Model B) upon ticket creation.
* **Proactive SLA Monitoring:** Calculate SLA targets, live countdown timers (accounting for `On Hold` ticket pauses), and breach risk alerts.
* **Actionable Admin Analytics:** Provide an interactive dashboard displaying ticket volume, SLA compliance rates, category distribution, and Agent Mean Time to Resolution (MTTR).

---

## 2. User Roles & Access Levels (RBAC)

The system enforces role-based access control across three user roles:

* **Customer (End User)**
  * Register, log in, and manage their user profile.
  * Submit new IT support tickets via the Customer Portal with client- and server-side input validation.
  * Track live status updates and post replies in the "My Tickets" portal.
* **Support Agent**
  * Access the Agent Desk dashboard to search and filter tickets by status, priority, category, or assignee.
  * Claim or reassign tickets, post troubleshooting comments, update ticket statuses (including pausing SLA timers via `On Hold`), and resolve issues.
* **Admin / IT Manager**
  * Manage user accounts, roles, and SLA threshold rules.
  * Oversee ticket queues and reassign workload across support agents.
  * View the interactive Admin Analytics Dashboard (ticket volume, SLA compliance, category breakdown, and agent MTTR).

---

## 3. Core Workflows

### 3.1 Authentication & Profile Management
1. A new user registers with their full name, email, department, and password.
2. The backend hashes the password using **Argon2** (`pwdlib`) before storing it in MySQL.
3. Upon login (`/auth/login`), the API returns a signed **JWT access token** containing the user's ID and role (`customer`, `agent`, `admin`), which guards protected endpoints.

### 3.2 Ticket Submission, ML Prediction & SLA Calculation
1. **Submission:** A customer submits a ticket with a `title`, `description`, and `priority`.
2. **ML Inference:** Before saving, the backend passes the ticket text through two trained `scikit-learn` pipelines:
   * **Model A (Text Classification):** Predicts the ticket **category** (*Hardware, Software, Network, Account/Access,* or *Email*).
   * **Model B (Regression):** Predicts the **estimated resolution time** (in hours).
3. **SLA Rule Engine:** Calculates the ticket's SLA target deadline and initial risk flag based on priority and business rules.
4. **Lifecycle, Pauses & Audit Trail:** As agents update statuses (`In Progress`, `On Hold`, `Resolved`), the SLA engine adjusts remaining time for paused intervals, and every change is recorded in an immutable audit log.

### 3.3 Analytics & Dynamic SLA Alerting
* Live countdown timers and warning badges highlight tickets approaching or breaching SLA targets.
* Analytics endpoints aggregate historical data into charts for ticket volume, SLA compliance %, category distribution, and agent MTTR.

---

## 4. Core Features Checklist

### Authentication & User Management
* Secure registration, login (`/auth/register`, `/auth/login`), and JWT token verification.
* Role-based access guards for Customer, Agent, and Admin routes.
* User profile CRUD endpoints and environment-based secret management (`.env`).

### Helpdesk, Lifecycle & SLA Engine
* Customer Portal ("My Tickets" & ticket creation) and Agent Desk (search, filter, comments, reassignment).
* State-machine ticket lifecycle transitions with automatic audit logging.
* SLA rule engine supporting target calculation, risk indicators, pause tracking, and live countdown alerts.

### Predictive ML & Analytics
* Synthetic dataset generation, preprocessing, and model training pipelines (Model A Classification + Model B Regression).
* Automated inference integrated into the ticket creation API.
* Admin Analytics Dashboard with interactive charts for volume, compliance, categories, and MTTR.

---

## 5. Technical Standards
* **Performance:** Standard REST endpoints and ML inference should complete in under **300 ms** locally.
* **Modular Architecture:** Backend code is organized cleanly into `routers`, `models`, `schemas`, `services`, `sla`, and `ml` modules.
* **Quality & Testing:** Automated tests (`pytest` + `httpx`) covering authentication, workflows, invalid inputs, security, and ML prediction accuracy.
* **Reproducibility:** All dependencies pinned in `backend/requirements.txt`, with database schemas scripted in `database/schema.sql`.

---

## 6. Tech Stack

| Component | Tools & Libraries |
| :--- | :--- |
| **Backend API** | Python 3.12, FastAPI, Uvicorn |
| **Database** | MySQL 8.0, SQLAlchemy ORM, PyMySQL |
| **Security & Auth** | PyJWT, `pwdlib` (Argon2 password hashing) |
| **Machine Learning** | Scikit-Learn (Classification & Regression), Pandas, NumPy, Joblib |
| **Frontend** | HTML5, CSS3, Vanilla JavaScript (Fetch API + Interactive Charts) |
| **Testing & DevOps** | Pytest, HTTPX, Postman, Git |
