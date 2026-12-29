# QuizMaster

QuizMaster is a full-stack quiz and assessment web application built with **FastAPI**, **SQLAlchemy**, **SQLite**, and **React (Vite)**. It provides role-based access for learners and administrators, JWT authentication with Argon2 password hashing, server-enforced timed quiz attempts, post-submission answer reviews with question explanations, and an admin workspace for managing categories, quizzes, and questions.

---

## Key Features

- **Role-Based Authentication**: JWT Bearer authentication with Argon2 password hashing (`argon2-cffi`) and separate User and Admin roles.
- **Timed Quiz Attempts**: Server-side deadline enforcement using the attempt's `started_at` timestamp, persistent countdown across page refreshes, and automatic submission when time expires.
- **Post-Submission Answer Review**: Score summary, encouraging score-based feedback, and a one-question-at-a-time answer review showing selected answers, correct answers, correctness status, points, and optional explanations.
- **Pre-Submission Answer Protection**: Public quiz endpoints omit correct answers and explanations; in-progress attempts cannot access results or review details.
- **Admin Management Workspace**: Create categories, manage draft/published quizzes, and author questions with multiple options and explanations.
- **Automated Backend Test Suite**: 45 pytest tests covering authentication, authorization, input validation, scoring, attempt timing, CORS, database initialization, and ownership security.

---

## Screenshots

### User Dashboard

Overview of completed and available quizzes alongside recent attempt history.

![User Dashboard](docs/screenshots/user-dashboard.png)

### Quiz Attempt

Timed quiz interface with question navigation, progress tracking, and answer selection.

![Quiz Attempt](docs/screenshots/quiz-attempt.png)

### Quiz Result

Post-submission score summary with percentage breakdown and feedback.

![Quiz Result](docs/screenshots/quiz-result.png)

### Admin Dashboard

Administrator overview showing published quizzes, categories, and management links.

![Admin Dashboard](docs/screenshots/admin-dashboard.png)

---

## User Functionality

- Register a new account and log in with `sessionStorage`-backed session persistence.
- Browse published quizzes with title search and category filtering.
- Review quiz details (category, difficulty, duration, and question count) on the instructions page before starting.
- Complete timed quizzes with a progress bar, direct question navigation, and an in-page submission confirmation prompt.
- View score results, encouraging feedback, and question-by-question answer reviews with explanations.
- Track completed and in-progress attempts in paginated attempt history.

## Admin Functionality

- View an admin overview dashboard of published quizzes and categories.
- Create, list, edit, and delete quiz categories (categories with associated quizzes cannot be deleted).
- Create, edit, publish, unpublish, and delete quizzes (quizzes with existing attempts cannot be deleted).
- Add, edit, and delete questions and answer options (with 2+ options and optional explanations up to 2,000 characters).
- Add or update question explanations on unpublished quizzes even after attempts exist, while structural question/option changes remain locked to protect historical scores.

---

## Technology Stack

| Layer | Technologies |
| --- | --- |
| **Backend** | Python, FastAPI, Uvicorn, SQLAlchemy, SQLite, PyJWT, Argon2 (`argon2-cffi`), `python-dotenv` |
| **Frontend** | React, Vite, React Router (`react-router-dom`), CSS |
| **Testing & Quality** | `pytest`, `httpx`, ESLint |

---

## Project Folder Structure

```text
Quiz_Project_Python/
├── .gitignore
├── README.md
├── backend/
│   ├── .env.example
│   ├── main.py
│   ├── requirements.txt
│   ├── requirements-dev.txt
│   ├── app/
│   │   ├── attempt_routes.py
│   │   ├── auth_routes.py
│   │   ├── category_routes.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── dependencies.py
│   │   ├── models.py
│   │   ├── question_routes.py
│   │   ├── quiz_routes.py
│   │   ├── routes.py
│   │   ├── schemas.py
│   │   └── user_routes.py
│   └── tests/
│       ├── conftest.py
│       ├── test_admin_auth.py
│       ├── test_admin_management.py
│       ├── test_attempt_scoring.py
│       ├── test_attempt_timer.py
│       ├── test_cors.py
│       ├── test_database_init.py
│       ├── test_history_and_explanations.py
│       ├── test_input_validation.py
│       └── test_security.py
└── frontend/
    ├── .env.example
    ├── eslint.config.js
    ├── index.html
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.css
        ├── App.jsx
        ├── index.css
        ├── main.jsx
        ├── components/
        ├── context/
        ├── hooks/
        ├── pages/
        ├── services/
        └── utils/
```

---

## Prerequisites

- **Python** (developed and verified with Python 3.13)
- **Node.js** and **npm** (developed and verified with Node.js 24 and npm 10)

---

## Installation and Setup (Windows)

### 1. Backend Setup

Open PowerShell in the `backend` directory:

```powershell
cd backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
```

*(Use `pip install -r requirements.txt` if you only need runtime dependencies without `pytest` and `httpx`.)*

### 2. Frontend Setup

Open PowerShell in the `frontend` directory:

```powershell
cd frontend
npm install
```

---

## Environment Configuration

### Backend (`backend/.env`)

Create `backend/.env` from the example file:

```powershell
cd backend
Copy-Item .env.example .env
```

Variables in [backend/.env.example](backend/.env.example):

| Variable | Description | Default / Example |
| --- | --- | --- |
| `JWT_SECRET` | Secret key used to sign JWT tokens (**required**) | Replace with a long random string |
| `JWT_ALGORITHM` | JWT signing algorithm | `HS256` |
| `JWT_EXPIRE_MINUTES` | Token lifetime in minutes (must be `> 0`) | `30` |
| `CORS_ORIGINS` | Comma-separated list of allowed frontend origins | `http://localhost:5173,http://127.0.0.1:5173` |

### Frontend (`frontend/.env`)

Optionally create `frontend/.env` from [frontend/.env.example](frontend/.env.example):

```powershell
cd frontend
Copy-Item .env.example .env
```

| Variable | Description | Default |
| --- | --- | --- |
| `VITE_API_BASE_URL` | Base URL for backend API requests | `http://localhost:8000` |

---

## Running the Application

Run the backend and frontend in **two separate terminals**:

**Terminal 1 — Backend (FastAPI)**

```powershell
cd backend
.\venv\Scripts\Activate.ps1
uvicorn main:app --reload
```

- Backend API: `http://localhost:8000`
- Interactive API docs (Swagger UI): `http://localhost:8000/docs`

**Terminal 2 — Frontend (React + Vite)**

```powershell
cd frontend
npm run dev
```

- Frontend app: `http://localhost:5173`

---

## Database Initialization

QuizMaster uses **SQLite** (`backend/quizmaster.db`) for local development.

- On a fresh installation (when `backend/quizmaster.db` does not exist), starting the backend automatically runs `initialize_database()` from [backend/app/database.py](backend/app/database.py), creating all seven tables (`users`, `categories`, `quizzes`, `questions`, `options`, `quiz_attempts`, `user_answers`) with foreign-key enforcement enabled.
- On an existing database, `initialize_database()` preserves all existing records and safely adds missing schema updates (such as `questions.explanation`).

---

## Admin Account Setup

Public registration (`POST /auth/register`) always creates accounts with the `user` role, and the project does not include a default admin account or public admin-registration endpoint.

To create an administrator on a fresh local database:

1. Start the backend and frontend, then register a new account using the **Register** page.
2. Promote that account's role to `admin` in your local `backend/quizmaster.db` (replace `your-email@example.com` with the email you registered):

```powershell
cd backend
.\venv\Scripts\python.exe -c "import sqlite3; conn = sqlite3.connect('quizmaster.db'); conn.execute(\"UPDATE users SET role = 'admin' WHERE email = ?\", ('your-email@example.com',)); conn.commit(); conn.close()"
```

3. Log out (if logged in) and log back in so your new JWT reflects the `admin` role.

---

## API Endpoint Overview

| Group | Method & Path | Access | Purpose |
| --- | --- | --- | --- |
| **System** | `GET /`, `GET /health` | Public | API status and health check |
| **Auth** | `POST /auth/register` | Public | Register a new `user` account |
| **Auth** | `POST /auth/login` | Public | Authenticate and receive a JWT access token |
| **Users** | `GET /users/me` | Authenticated | Retrieve current user profile |
| **Users** | `GET /users/me/attempts` | Authenticated | Paginated attempt history for the current user |
| **Categories** | `GET /categories`, `GET /categories/{category_id}` | Public | List or view categories |
| **Categories** | `POST /categories` | Admin | Create a new category |
| **Categories** | `PUT /categories/{category_id}` | Admin | Update a category's name and description |
| **Categories** | `DELETE /categories/{category_id}` | Admin | Delete an unused category (returns `409 Conflict` if quizzes are associated) |
| **Quizzes** | `GET /quizzes`, `GET /quizzes/{quiz_id}` | Public | List or view published quizzes |
| **Quizzes** | `GET /quizzes/{quiz_id}/questions` | Public | Fetch ordered questions/options without answers |
| **Quizzes** | `GET /quizzes/admin` | Admin | List all quizzes including drafts |
| **Quizzes** | `POST /quizzes`, `PUT /quizzes/{quiz_id}`, `DELETE /quizzes/{quiz_id}` | Admin | Create, update, or delete quizzes |
| **Quizzes** | `POST /quizzes/{quiz_id}/publish`, `POST /quizzes/{quiz_id}/unpublish` | Admin | Publish or return a quiz to draft |
| **Questions** | `GET /admin/quizzes/{quiz_id}/questions` | Admin | View questions with `correct_option_id` and `explanation` |
| **Questions** | `POST /quizzes/{quiz_id}/questions`, `PUT /questions/{question_id}`, `DELETE /questions/{question_id}` | Admin | Manage questions, options, and explanations |
| **Attempts** | `POST /quizzes/{quiz_id}/attempts` | Authenticated | Start a new attempt for a published quiz |
| **Attempts** | `GET /attempts/{attempt_id}` | Owner | Fetch attempt status, `remaining_seconds`, and expiry |
| **Attempts** | `POST /attempts/{attempt_id}/answers` | Owner | Submit answers (enforces server-side deadline) |
| **Attempts** | `GET /attempts/{attempt_id}/result` | Owner | View score summary and post-submission answer review |

---

## Running Tests and Quality Checks

### Backend Tests (`pytest`)

Tests use an isolated in-memory or temporary SQLite database and do not modify `backend/quizmaster.db`:

```powershell
cd backend
.\venv\Scripts\python.exe -m pytest -v
```

*(45 backend tests passed during pre-release verification.)*

### Frontend Checks (ESLint & Production Build)

```powershell
cd frontend
npm run lint
npm run build
```

---

## Security Features

- **Password Security**: Salted Argon2 hashing via `argon2-cffi`; plaintext passwords are never stored or returned.
- **Role & Ownership Enforcement**: Admin endpoints require `role == "admin"`; attempt timing, submission, result, and history endpoints strictly scope data to the authenticated owner.
- **Pre-Submission Protection**: Public question payloads omit `correct_option_id` and `explanation`; result endpoints return `null` for scores and `question_reviews` until `status == "completed"`.
- **Server-Side Timer Validation**: Submission deadlines are enforced on the server from `attempt.started_at`, preventing timer resets on refresh or direct API bypass.
- **CORS Restrictions**: Configurable via `CORS_ORIGINS` with wildcard (`*`) explicitly rejected when credentials are enabled.
- **Parameterized Queries**: All database access uses SQLAlchemy ORM/Core bindings.

---

## Current Limitations

- **Local Development Database**: Configured with SQLite (`backend/quizmaster.db`) for local development rather than production deployment.
- **Manual Admin Promotion**: Fresh installations require registering a user and promoting `role = 'admin'` in SQLite as described above.
- **Frontend Automated Tests**: Quality checks on the frontend currently consist of ESLint and the Vite production build rather than automated UI/E2E tests.

---

## Future Improvements

- Student performance analytics dashboard (overall accuracy, score trends over time, strongest/weakest categories).
- Automated frontend component and end-to-end tests.
- CLI seed/admin-creation command for streamlined initial setup.
