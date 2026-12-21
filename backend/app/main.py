import io
import csv
from typing import Optional, List
from fastapi import FastAPI, Depends, HTTPException, Query, Header, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session

from .config import settings
from .database import Base, engine, get_db
from .models import User
from .schemas import (
    UserRegister, UserLogin, UserProfileUpdate, AuthResponse, UserProfileResponse,
    IncomeCreate, IncomeResponse,
    WalletCreate, WalletUpdate, WalletResponse, WalletUnlockRequest, WalletLockRequest,
    ExpenseCreate, ExpenseResponse,
    DashboardSummaryResponse, RolloverRequest, RolloverResponse
)
from . import crud

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version=settings.PROJECT_VERSION,
    description="NeedWise: Purpose-Based Money Management System Enterprise API"
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_current_user(
    authorization: Optional[str] = Header(None),
    x_token: Optional[str] = Header(None),
    db: Session = Depends(get_db)
) -> User:
    """
    Extract authenticated user from Bearer header or X-Token.
    Falls back gracefully to default demo user for frictionless demo access.
    """
    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    elif x_token:
        token = x_token.strip()

    if token:
        user = crud.get_user_by_token(db, token)
        if user:
            return user

    # Graceful fallback to default user for tests & guest mode
    return crud.get_or_create_default_user(db)


@app.on_event("startup")
def on_startup():
    db = next(get_db())
    try:
        user = crud.get_or_create_default_user(db)
        income = crud.get_current_income(db, user_id=user.id)
        if not income:
            crud.seed_demo_data(db, user_id=user.id)
    finally:
        db.close()


# ---------------- AUTHENTICATION ROUTES ----------------

@app.post("/api/auth/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED, tags=["Authentication"])
def register(reg_in: UserRegister, db: Session = Depends(get_db)):
    user = crud.register_user(db, reg_in)
    return AuthResponse(
        user_id=user.id,
        name=user.name,
        email=user.email,
        token=user.token,
        message="Account created successfully! Welcome to NeedWise."
    )


@app.post("/api/auth/login", response_model=AuthResponse, tags=["Authentication"])
def login(login_in: UserLogin, db: Session = Depends(get_db)):
    user = crud.login_user(db, login_in.email, login_in.password)
    return AuthResponse(
        user_id=user.id,
        name=user.name,
        email=user.email,
        token=user.token,
        message="Welcome back!"
    )


@app.get("/api/auth/me", response_model=UserProfileResponse, tags=["Authentication"])
def get_current_user_profile(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    income = crud.get_current_income(db, user.id)
    wallets = crud.get_wallets(db, user.id)
    return UserProfileResponse(
        user_id=user.id,
        name=user.name,
        email=user.email,
        monthly_income=income.amount if income else 0.0,
        wallets_count=len(wallets),
        created_at=user.created_at
    )


@app.put("/api/auth/profile", response_model=UserProfileResponse, tags=["Authentication"])
def update_profile(profile_in: UserProfileUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    updated_user = crud.update_user_profile(db, user.id, profile_in)
    income = crud.get_current_income(db, updated_user.id)
    wallets = crud.get_wallets(db, updated_user.id)
    return UserProfileResponse(
        user_id=updated_user.id,
        name=updated_user.name,
        email=updated_user.email,
        monthly_income=income.amount if income else 0.0,
        wallets_count=len(wallets),
        created_at=updated_user.created_at
    )


@app.post("/api/auth/logout", tags=["Authentication"])
def logout(
    authorization: Optional[str] = Header(None),
    x_token: Optional[str] = Header(None),
    db: Session = Depends(get_db)
):
    token = None
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()
    elif x_token:
        token = x_token.strip()

    if token:
        crud.logout_user(db, token)
    return {"message": "Logged out successfully."}


# ---------------- SYSTEM HEALTH ----------------

@app.get("/api/health", tags=["System"])
def health_check():
    return {
        "status": "healthy",
        "app": "NeedWise Enterprise",
        "version": settings.PROJECT_VERSION
    }


# ---------------- INCOME ENDPOINTS ----------------

@app.get("/api/income", response_model=Optional[IncomeResponse], tags=["Income"])
def get_income(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return crud.get_current_income(db, user_id=user.id)


@app.post("/api/income", response_model=IncomeResponse, tags=["Income"])
def update_income(income_in: IncomeCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return crud.set_income(db, income_in, user_id=user.id)


# ---------------- WALLET ENDPOINTS ----------------

@app.get("/api/wallets", response_model=List[WalletResponse], tags=["Wallets"])
def list_wallets(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wallets = crud.get_wallets(db, user_id=user.id)
    return [crud.format_wallet_response(w) for w in wallets]


@app.post("/api/wallets", response_model=WalletResponse, status_code=status.HTTP_201_CREATED, tags=["Wallets"])
def create_wallet(wallet_in: WalletCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wallet = crud.create_wallet(db, wallet_in, user_id=user.id)
    return crud.format_wallet_response(wallet)


@app.get("/api/wallets/{wallet_id}", response_model=WalletResponse, tags=["Wallets"])
def get_wallet(wallet_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wallet = crud.get_wallet_by_id(db, wallet_id, user_id=user.id)
    if not wallet:
        raise HTTPException(status_code=404, detail="Wallet not found")
    return crud.format_wallet_response(wallet)


@app.put("/api/wallets/{wallet_id}", response_model=WalletResponse, tags=["Wallets"])
def update_wallet(wallet_id: int, wallet_update: WalletUpdate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wallet = crud.update_wallet(db, wallet_id, wallet_update, user_id=user.id)
    return crud.format_wallet_response(wallet)


@app.patch("/api/wallets/{wallet_id}/lock", response_model=WalletResponse, tags=["Wallets"])
def lock_wallet(wallet_id: int, lock_req: Optional[WalletLockRequest] = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    reason = lock_req.reason if lock_req else "Disciplined Savings Lock"
    wallet = crud.lock_wallet(db, wallet_id, reason=reason, user_id=user.id)
    return crud.format_wallet_response(wallet)


@app.patch("/api/wallets/{wallet_id}/unlock", response_model=WalletResponse, tags=["Wallets"])
def unlock_wallet(wallet_id: int, unlock_req: WalletUnlockRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    wallet = crud.unlock_wallet(db, wallet_id, reason=unlock_req.reason, user_id=user.id)
    return crud.format_wallet_response(wallet)


@app.delete("/api/wallets/{wallet_id}", tags=["Wallets"])
def delete_wallet(wallet_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    crud.delete_wallet(db, wallet_id, user_id=user.id)
    return {"message": "Wallet deleted successfully", "wallet_id": wallet_id}


# ---------------- EXPENSE ENDPOINTS ----------------

@app.get("/api/expenses", response_model=List[ExpenseResponse], tags=["Expenses"])
def list_expenses(
    wallet_id: Optional[int] = Query(None, description="Filter by wallet ID"),
    limit: int = Query(50, ge=1, le=200),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    expenses = crud.get_expenses(db, user_id=user.id, wallet_id=wallet_id, limit=limit)
    return [crud.format_expense_response(e) for e in expenses]


@app.post("/api/expenses", response_model=ExpenseResponse, status_code=status.HTTP_201_CREATED, tags=["Expenses"])
def record_expense(expense_in: ExpenseCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    expense = crud.add_expense(db, expense_in, user_id=user.id)
    return crud.format_expense_response(expense)


@app.delete("/api/expenses/{expense_id}", tags=["Expenses"])
def delete_expense(expense_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    crud.delete_expense(db, expense_id, user_id=user.id)
    return {"message": "Expense refunded and deleted successfully", "expense_id": expense_id}


# ---------------- DASHBOARD SUMMARY ----------------

@app.get("/api/dashboard/summary", response_model=DashboardSummaryResponse, tags=["Dashboard"])
def get_summary(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return crud.get_dashboard_summary(db, user_id=user.id)


# ---------------- MONTH-END ROLLOVER ----------------

@app.post("/api/rollover", response_model=RolloverResponse, tags=["Automation"])
def trigger_rollover(req: RolloverRequest, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    swept, count = crud.month_end_rollover(db, target_savings_name=req.target_savings_wallet_name, user_id=user.id)
    return RolloverResponse(
        message=f"Month closed! Swept ₹{swept:,.2f} leftover funds into locked savings. Reset {count} active wallets.",
        transferred_to_savings=swept,
        active_wallets_reset_count=count
    )


# ---------------- DEMO MODE / SEEDER ----------------

@app.post("/api/demo/seed", tags=["Demo"])
def seed_demo(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    crud.seed_demo_data(db, user_id=user.id)
    return {"message": "Demo data populated successfully!"}


@app.post("/api/demo/reset", tags=["Demo"])
def reset_all(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(crud.Expense).filter(crud.Expense.user_id == user.id).delete()
    db.query(crud.Wallet).filter(crud.Wallet.user_id == user.id).delete()
    db.query(crud.Income).filter(crud.Income.user_id == user.id).delete()
    db.commit()
    return {"message": "All user data cleared successfully."}


# ---------------- CSV EXPORT ----------------

@app.get("/api/export/csv", tags=["Export"])
def export_csv(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    expenses = crud.get_expenses(db, user_id=user.id, limit=1000)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["ID", "Date", "Wallet", "Amount", "Description", "Merchant", "Payment Method"])

    for e in expenses:
        w_name = e.wallet.name if e.wallet else "Unknown"
        writer.writerow([
            e.id,
            e.date.strftime("%Y-%m-%d %H:%M"),
            w_name,
            e.amount,
            e.description,
            e.merchant or "",
            e.payment_method
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=needwise_transactions.csv"}
    )


# ---------------- FRONTEND STATIC FILES ----------------
frontend_path = settings.FRONTEND_DIR

if frontend_path.exists():
    app.mount("/css", StaticFiles(directory=str(frontend_path / "css")), name="css")
    app.mount("/js", StaticFiles(directory=str(frontend_path / "js")), name="js")

    @app.get("/")
    def serve_frontend_root():
        index_file = frontend_path / "index.html"
        if index_file.exists():
            return FileResponse(str(index_file))
        return {"message": "Frontend index.html not found"}
