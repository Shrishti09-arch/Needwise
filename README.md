# 💎 NeedWise — Purpose-Based Money Management System

> **Spend only what you allocate. Protect what you save.**
> NeedWise is a personal finance web app built on **envelope budgeting** and **behavioral economics**. Unlike conventional budgeting tools that only record mistakes *after* they happen, NeedWise **actively blocks overspending in real time**.

---

## 🌟 Features
- **🔐 Secure Authentication:** Registration, sign in, PBKDF2 password hashing with salt, Bearer token auth, and one-click demo access.
- **📊 Executive Dashboard:** KPIs, Financial Health Score (0-100), active alerts, wallet snapshots, and charts.
- **💼 Purpose Wallets:** Wallet manager with custom icons, colors, and allocation caps.
- **⚡ Spend Terminal:** Real-time balance preview, quick-amount buttons, payment modes, and animated rejection when a purchase exceeds the wallet limit.
- **📑 Transaction Ledger:** Audit log with timestamps, payment tags, CSV export, and refund/delete.
- **📈 Analytics & Reports:** Spending portfolio charts and spent-vs-remaining breakdown.
- **🔒 Savings Vaults:** Protected reserves locked by default, unlock logs, and a month-end surplus sweep.

---

## 📸 Screenshots

| Dashboard | Purpose Wallets |
|---|---|
| ![Dashboard](docs/screenshots/dashboard.png) | ![Wallets](docs/screenshots/wallets.png) |

| Overspend Blocked | Savings Vaults |
|---|---|
| ![Blocked](docs/screenshots/spend-blocked.png) | ![Vaults](docs/screenshots/vaults.png) |

| Ledger | Analytics |
|---|---|
| ![Ledger](docs/screenshots/ledger.png) | ![Analytics](docs/screenshots/analytics.png) |

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, FastAPI, Uvicorn |
| Database | SQLite with SQLAlchemy |
| Validation | Pydantic |
| Frontend | HTML, CSS, vanilla JavaScript |
| Charts | Chart.js |
| Testing | unittest / pytest, httpx |

---

## 🏗️ Project Structure

```
needwise/
├── backend/
│   ├── app/
│   │   ├── config.py             # Settings, paths, and currency options
│   │   ├── database.py           # SQLAlchemy engine and session
│   │   ├── models.py             # DB entities: User, Income, Wallet, Expense
│   │   ├── schemas.py            # Pydantic validation schemas
│   │   ├── crud.py               # Business rules, auth hashing, atomic deductions
│   │   └── main.py               # FastAPI app with auth and REST routes
│   └── requirements.txt
├── frontend/
│   ├── index.html                # Multi-section UI with auth portal
│   ├── css/styles.css            # Design system and responsive layout
│   └── js/
│       ├── app.js                # State, auth tokens, view router
│       └── charts.js             # Chart.js visualizations
├── tests/
│   └── test_api.py               # Automated tests for auth and budget rules
├── docs/
│   └── screenshots/              # README images
├── run.py                        # Server launcher
├── start.bat                     # Windows launcher
└── README.md
```

The SQLite database (`needwise.db`) is created automatically on first run.

---

## 🚀 Quickstart & How to Run

**Requirements:** Python 3.10+ and Git.

### 1. Clone the repository
```bash
git clone https://github.com/Shrishti09-arch/needwise.git
cd needwise
```

### 2. Create and activate a virtual environment

Windows (PowerShell):
```powershell
python -m venv venv
venv\Scripts\activate
```

Mac/Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install -r backend/requirements.txt
```

### 4. Start the server
```bash
python run.py
```

Windows users can also double-click `start.bat` after completing step 3.

Then open **http://localhost:8000** and click **Instant Demo Login** to explore with sample data.

### URLs
- 🌐 **Web App:** http://localhost:8000
- 📖 **Swagger API Docs:** http://localhost:8000/docs
- 📑 **ReDoc:** http://localhost:8000/redoc

---

## 🧪 Running the Tests

```bash
python -m unittest discover -s tests -p "test_api.py"
```
Covers registration, login, allocation cap, overspending rejection, locked savings protection, refunds, month-end rollover, and the health score.

---

## 🛡️ License
MIT License. Built for mindful spenders and disciplined savers.