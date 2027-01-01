# MarginForge — Dynamic Pricing & Margin Intelligence

A local full-stack project with a FastAPI backend, PostgreSQL storage, Streamlit dashboard, a Random Forest demand model training script, competitor-price inputs, inventory-aware price scenarios, and an audit trail.

## Important model limitation
The provided training workflow predicts historical sales units. It does **not** prove causal price elasticity or a globally optimal price. The pricing engine combines that demand estimate with an explicit elasticity scenario and business guardrails. Validate on your own historical experiments before using live prices. Dataset-derived cost and stock are placeholders if your source CSV does not include them.

## Requirements
- Windows 10/11
- Python 3.11 or 3.12 recommended
- Docker Desktop (for PostgreSQL) OR a local PostgreSQL 15/16 installation

## 1. Create environment
Open PowerShell in this project folder:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```
If Python 3.11 is not installed, install Python 3.11/3.12 from python.org and enable the PATH option during installation.

## 2. Start PostgreSQL with Docker
Install and start Docker Desktop, then run:

```powershell
docker compose up -d postgres
```
The compose file creates database `marginforge`, user `marginforge`, password `change_me`, port `5432`. For a real deployment, change the database password and update `DATABASE_URL` accordingly.

## 3. Configure secrets
```powershell
Copy-Item .env.example .env
```
Edit `.env`. Replace `SECRET_KEY` with a long random value and change `ADMIN_PASSWORD`. The default admin account is created automatically the first time the API starts.

## 4. Start API
In terminal 1:
```powershell
.venv\Scripts\Activate.ps1
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
```
Check `http://127.0.0.1:8000/health` and API docs `http://127.0.0.1:8000/docs`.

## 5. Start dashboard
In terminal 2:
```powershell
.venv\Scripts\Activate.ps1
python -m streamlit run dashboard.py
```
Open the URL Streamlit prints, normally `http://localhost:8501`. Sign in with ADMIN_USERNAME and ADMIN_PASSWORD from `.env`.

## 6. Train with the provided dataset
Place `Amazon Sale Report.csv` inside the `data` folder. Then run:
```powershell
python train_model.py
```
Training saves `artifacts/demand_model.joblib` and `artifacts/product_master.csv`. Then import the product catalogue:
```powershell
python load_products.py
```
The training script reports holdout MAE/RMSE for units. These are not price-optimization metrics. It uses actual CSV column names and stops with a helpful message if required columns are missing.

## Included features
- PostgreSQL database via SQLAlchemy + psycopg
- Password hashing with Argon2
- JWT authentication, account registration (Argon2-hashed, standard `user` role), login/registration rate limiting, and API authentication
- Forgot password & reset flow supporting user choice of **6-digit OTP** (15 min TTL, max 5 attempts) or **single-use reset link** (30 min TTL), hashed at rest with keyed SHA-256 and delivered via optional SMTP email (with local dev preview when SMTP is unset)
- Product search, add product, stock and competitor price fields
- Recommendation endpoint and user-triggered price apply
- Price event audit trail
- Responsive dark dashboard and KPI overview
- Historical sales model training using Random Forest
- Fallback heuristic when no trained model is present

## API endpoints
- `GET /health` — health check
- `POST /auth/register` — create a new user account (JSON body: `username`, `email`, `password`; assigns role `user` and returns a bearer token)
- `POST /auth/login?username=...&password=...` — login
- `POST /auth/forgot-password` — request a password reset via `{"identifier": "...", "method": "otp" | "link"}`
- `POST /auth/reset-password` — reset password via `{"method": "otp" | "link", "identifier": "...", "code_or_token": "...", "new_password": "..."}`
- `GET /auth/me` — current user
- `GET /api/summary` — dashboard summary (bearer token)
- `GET /api/products?q=&limit=500` — product list
- `POST /api/products` — create product
- `POST /api/pricing/recommend` — recommendation scenario
- `POST /api/pricing/apply/{sku}` — apply and log recommendation
- `GET /api/events?limit=100` — audit history

## Security notes
This is a local academic/demo foundation, not a bank-grade production system. Before public deployment add HTTPS/reverse proxy, secure cookie-based auth or managed identity, CSRF protection for cookie auth, password reset with verified email, role-based permissions, migrations, secrets manager, backups, audit retention, observability, and load testing. Do not expose the development database port publicly. The dashboard's 5-minute idle timeout is client-side; the API JWT currently expires after 60 minutes.

## Optional future integrations
XGBoost, SMOTE, SHAP, Kafka, Flink CEP, Redis, TensorFlow, reinforcement learning, SAP Generative AI Hub and AWS deployment are not implemented in this local core. Add and test them as separate modules before describing them as operational.
