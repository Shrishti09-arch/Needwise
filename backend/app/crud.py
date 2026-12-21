import datetime
import hashlib
import secrets
from typing import List, Optional, Tuple
from fastapi import HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy import desc

from .models import User, Income, Wallet, Expense, utc_now
from .schemas import (
    UserRegister, IncomeCreate, WalletCreate, WalletUpdate, ExpenseCreate,
    WalletResponse, ExpenseResponse, DashboardSummaryResponse, AlertItem
)
from .config import settings


# ---------------- Password Hashing & Auth ----------------

def hash_password(password: str, salt: Optional[str] = None) -> Tuple[str, str]:
    """Secure PBKDF2-HMAC-SHA256 password hashing with salt."""
    if not salt:
        salt = secrets.token_hex(16)
    pwd_hash = hashlib.pbkdf2_hmac(
        'sha256',
        password.encode('utf-8'),
        salt.encode('utf-8'),
        100000
    ).hex()
    return pwd_hash, salt


def verify_password(password: str, hashed_password: str, salt: str) -> bool:
    """Verify password against stored hash."""
    pwd_hash, _ = hash_password(password, salt)
    return secrets.compare_digest(pwd_hash, hashed_password)


def generate_token() -> str:
    """Generate secure bearer session token."""
    return secrets.token_hex(32)


def register_user(db: Session, reg_in: UserRegister) -> User:
    """Register a new user account with hashed password and initial income."""
    email_clean = reg_in.email.strip().lower()
    existing = db.query(User).filter(User.email == email_clean).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email already exists. Please log in."
        )

    pwd_hash, salt = hash_password(reg_in.password)
    token = generate_token()

    user = User(
        name=reg_in.name.strip(),
        email=email_clean,
        hashed_password=pwd_hash,
        salt=salt,
        token=token
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    # If monthly income was provided during registration, initialize it
    if reg_in.monthly_income and reg_in.monthly_income > 0:
        set_income(db, IncomeCreate(amount=reg_in.monthly_income, note="Initial Income Registration"), user_id=user.id)

    return user


def login_user(db: Session, email: str, password: str) -> User:
    """Authenticate user with email and password."""
    email_clean = email.strip().lower()
    user = db.query(User).filter(User.email == email_clean).first()
    if not user or not user.hashed_password or not user.salt:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    if not verify_password(password, user.hashed_password, user.salt):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password."
        )

    # Issue fresh token
    user.token = generate_token()
    db.commit()
    db.refresh(user)
    return user


def get_user_by_token(db: Session, token: str) -> Optional[User]:
    """Retrieve user by session token."""
    if not token:
        return None
    return db.query(User).filter(User.token == token).first()


def logout_user(db: Session, token: str):
    """Invalidate session token."""
    user = get_user_by_token(db, token)
    if user:
        user.token = None
        db.commit()


def update_user_profile(db: Session, user_id: int, update_data) -> User:
    """Update user profile attributes and optional password/income."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    if update_data.name:
        user.name = update_data.name.strip()
    if update_data.email:
        clean_email = update_data.email.strip().lower()
        # check uniqueness
        existing = db.query(User).filter(User.email == clean_email, User.id != user_id).first()
        if existing:
            raise HTTPException(status_code=400, detail="This email is already in use by another account.")
        user.email = clean_email
    if update_data.new_password and len(update_data.new_password) >= 4:
        pwd_hash, salt = hash_password(update_data.new_password)
        user.hashed_password = pwd_hash
        user.salt = salt
    if update_data.monthly_income is not None and update_data.monthly_income > 0:
        set_income(db, IncomeCreate(amount=update_data.monthly_income, note="Profile Updated Income"), user_id=user_id)

    db.commit()
    db.refresh(user)
    return user


def get_or_create_default_user(db: Session) -> User:
    """Ensure a default user exists for guest / demo / fallback usage."""
    user = db.query(User).filter(User.id == 1).first()
    if not user:
        pwd_hash, salt = hash_password("demo123")
        user = User(
            id=1,
            name="Alex Morgan",
            email="alex@needwise.app",
            hashed_password=pwd_hash,
            salt=salt,
            token="demo-session-token-needwise"
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    return user


# ---------------- Income Operations ----------------

def set_income(db: Session, income_in: IncomeCreate, user_id: int = 1) -> Income:
    """Set or update the active monthly income."""
    now = utc_now()
    income = db.query(Income).filter(
        Income.user_id == user_id,
        Income.month == now.month,
        Income.year == now.year
    ).first()

    if income:
        income.amount = income_in.amount
        income.note = income_in.note
    else:
        income = Income(
            user_id=user_id,
            amount=income_in.amount,
            month=now.month,
            year=now.year,
            note=income_in.note
        )
        db.add(income)

    db.commit()
    db.refresh(income)
    return income


def get_current_income(db: Session, user_id: int = 1) -> Optional[Income]:
    """Get the most recent income record for the user."""
    return db.query(Income).filter(Income.user_id == user_id).order_by(desc(Income.id)).first()


# ---------------- Wallet Operations ----------------

def get_wallets(db: Session, user_id: int = 1) -> List[Wallet]:
    """Retrieve all wallets for the user."""
    return db.query(Wallet).filter(Wallet.user_id == user_id).all()


def get_wallet_by_id(db: Session, wallet_id: int, user_id: int = 1) -> Optional[Wallet]:
    """Retrieve a specific wallet by ID."""
    return db.query(Wallet).filter(Wallet.id == wallet_id, Wallet.user_id == user_id).first()


def create_wallet(db: Session, wallet_in: WalletCreate, user_id: int = 1) -> Wallet:
    """
    Create a new purpose wallet.
    Validates that total wallet allocations do not exceed total income.
    """
    income = get_current_income(db, user_id)
    if not income or income.amount <= 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please set your monthly income before creating wallets."
        )

    wallets = get_wallets(db, user_id)
    current_allocated = sum(w.allocated_amount for w in wallets)
    unallocated = income.amount - current_allocated

    if wallet_in.allocated_amount > unallocated:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Allocation exceeded! You requested ₹{wallet_in.allocated_amount:,.2f}, "
                f"but only ₹{max(0.0, unallocated):,.2f} of your ₹{income.amount:,.2f} income remains unassigned."
            )
        )

    wallet = Wallet(
        user_id=user_id,
        name=wallet_in.name.strip(),
        icon=wallet_in.icon or "wallet",
        color=wallet_in.color or "#10B981",
        allocated_amount=wallet_in.allocated_amount,
        balance=wallet_in.allocated_amount,
        is_locked=wallet_in.is_locked or False,
        lock_reason="Locked on creation" if wallet_in.is_locked else None
    )
    db.add(wallet)
    db.commit()
    db.refresh(wallet)
    return wallet


def update_wallet(db: Session, wallet_id: int, wallet_update: WalletUpdate, user_id: int = 1) -> Wallet:
    """Update wallet metadata or allocated budget with re-validation."""
    wallet = get_wallet_by_id(db, wallet_id, user_id)
    if not wallet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wallet not found.")

    if wallet_update.name is not None:
        wallet.name = wallet_update.name.strip()
    if wallet_update.icon is not None:
        wallet.icon = wallet_update.icon
    if wallet_update.color is not None:
        wallet.color = wallet_update.color

    if wallet_update.allocated_amount is not None:
        income = get_current_income(db, user_id)
        if income:
            other_wallets = db.query(Wallet).filter(Wallet.user_id == user_id, Wallet.id != wallet_id).all()
            other_allocated = sum(w.allocated_amount for w in other_wallets)
            if (other_allocated + wallet_update.allocated_amount) > income.amount:
                max_avail = max(0.0, income.amount - other_allocated)
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"Budget limit reached. Maximum budget you can assign to this wallet is ₹{max_avail:,.2f}."
                )

        diff = wallet_update.allocated_amount - wallet.allocated_amount
        wallet.allocated_amount = wallet_update.allocated_amount
        wallet.balance = max(0.0, wallet.balance + diff)

    db.commit()
    db.refresh(wallet)
    return wallet


def lock_wallet(db: Session, wallet_id: int, reason: str = "Disciplined Savings Lock", user_id: int = 1) -> Wallet:
    """Lock a wallet to prevent accidental or impulse spending."""
    wallet = get_wallet_by_id(db, wallet_id, user_id)
    if not wallet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wallet not found.")

    wallet.is_locked = True
    wallet.lock_reason = reason
    db.commit()
    db.refresh(wallet)
    return wallet


def unlock_wallet(db: Session, wallet_id: int, reason: str, user_id: int = 1) -> Wallet:
    """Unlock a wallet after receiving explicit behavioral friction confirmation."""
    wallet = get_wallet_by_id(db, wallet_id, user_id)
    if not wallet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wallet not found.")

    wallet.is_locked = False
    wallet.lock_reason = f"Unlocked: {reason}"
    db.commit()
    db.refresh(wallet)
    return wallet


def delete_wallet(db: Session, wallet_id: int, user_id: int = 1) -> bool:
    """Delete a wallet and cascade its expenses."""
    wallet = get_wallet_by_id(db, wallet_id, user_id)
    if not wallet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Wallet not found.")

    db.delete(wallet)
    db.commit()
    return True


# ---------------- Expense Operations ----------------

def add_expense(db: Session, expense_in: ExpenseCreate, user_id: int = 1) -> Expense:
    """
    Deduct money from a purpose wallet.
    ENFORCES PURPOSE-BASED BUDGETING:
    1. Rejects if wallet is locked (Savings protection).
    2. Rejects if expense amount exceeds current wallet balance (Overspending prevention).
    3. Atomically deducts balance and records transaction.
    """
    wallet = get_wallet_by_id(db, expense_in.wallet_id, user_id)
    if not wallet:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Selected wallet does not exist.")

    # Rule 1: Check Lock Status
    if wallet.is_locked:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Transaction Blocked: '{wallet.name}' is currently locked 🔒. Unlock it intentionally with a valid reason before spending."
        )

    # Rule 2: Overspending Prevention
    if wallet.balance < expense_in.amount:
        shortfall = expense_in.amount - wallet.balance
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=(
                f"Transaction Blocked: Insufficient funds in '{wallet.name}'! "
                f"Available: ₹{wallet.balance:,.2f}, Attempted: ₹{expense_in.amount:,.2f} "
                f"(Shortfall: ₹{shortfall:,.2f})."
            )
        )

    # Rule 3: Deduct atomically
    wallet.balance = round(wallet.balance - expense_in.amount, 2)

    expense = Expense(
        wallet_id=wallet.id,
        user_id=user_id,
        amount=round(expense_in.amount, 2),
        description=expense_in.description.strip(),
        merchant=expense_in.merchant.strip() if expense_in.merchant else None,
        payment_method=expense_in.payment_method or "UPI",
        date=expense_in.date or utc_now()
    )
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return expense


def delete_expense(db: Session, expense_id: int, user_id: int = 1) -> bool:
    """Refund an expense back into its parent wallet."""
    expense = db.query(Expense).filter(Expense.id == expense_id, Expense.user_id == user_id).first()
    if not expense:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Expense not found.")

    wallet = db.query(Wallet).filter(Wallet.id == expense.wallet_id).first()
    if wallet:
        wallet.balance = round(wallet.balance + expense.amount, 2)

    db.delete(expense)
    db.commit()
    return True


def get_expenses(db: Session, user_id: int = 1, wallet_id: Optional[int] = None, limit: int = 50) -> List[Expense]:
    """Fetch expenses with optional wallet filter and limit."""
    query = db.query(Expense).filter(Expense.user_id == user_id)
    if wallet_id:
        query = query.filter(Expense.wallet_id == wallet_id)
    return query.order_by(desc(Expense.date), desc(Expense.id)).limit(limit).all()


def format_wallet_response(wallet: Wallet) -> WalletResponse:
    spent = max(0.0, round(wallet.allocated_amount - wallet.balance, 2))
    spent_pct = round((spent / wallet.allocated_amount * 100), 1) if wallet.allocated_amount > 0 else 0.0
    rem_pct = round((wallet.balance / wallet.allocated_amount * 100), 1) if wallet.allocated_amount > 0 else 0.0

    return WalletResponse(
        id=wallet.id,
        user_id=wallet.user_id,
        name=wallet.name,
        icon=wallet.icon,
        color=wallet.color,
        allocated_amount=wallet.allocated_amount,
        balance=wallet.balance,
        spent_amount=spent,
        spent_percentage=spent_pct,
        remaining_percentage=rem_pct,
        is_locked=wallet.is_locked,
        lock_reason=wallet.lock_reason,
        created_at=wallet.created_at,
        updated_at=wallet.updated_at
    )


def format_expense_response(expense: Expense) -> ExpenseResponse:
    wallet_name = expense.wallet.name if expense.wallet else "Unknown"
    wallet_color = expense.wallet.color if expense.wallet else "#94A3B8"
    return ExpenseResponse(
        id=expense.id,
        wallet_id=expense.wallet_id,
        wallet_name=wallet_name,
        wallet_color=wallet_color,
        amount=expense.amount,
        description=expense.description,
        merchant=expense.merchant,
        payment_method=expense.payment_method,
        date=expense.date,
        created_at=expense.created_at
    )


def calculate_health_score(total_income: float, total_spent: float, total_savings: float, wallets: List[Wallet]) -> int:
    """Calculates a 0-100 Financial Discipline Health Score."""
    if total_income <= 0:
        return 50

    score = 60
    savings_rate = (total_savings / total_income) * 100
    if savings_rate >= 25:
        score += 20
    elif savings_rate >= 15:
        score += 10

    spend_rate = (total_spent / total_income) * 100
    if spend_rate <= 70:
        score += 15
    elif spend_rate <= 85:
        score += 5
    elif spend_rate > 95:
        score -= 15

    exhausted_count = sum(1 for w in wallets if not w.is_locked and w.balance <= 0 and w.allocated_amount > 0)
    score -= (exhausted_count * 10)

    return max(10, min(100, score))


def get_dashboard_summary(db: Session, user_id: int = 1) -> DashboardSummaryResponse:
    """Calculate and return real-time financial health, wallet metrics, and alerts."""
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        user = get_or_create_default_user(db)
        user_id = user.id

    income = get_current_income(db, user_id)
    wallets = get_wallets(db, user_id)
    expenses = get_expenses(db, user_id, limit=50)

    total_income = income.amount if income else 0.0
    total_allocated = sum(w.allocated_amount for w in wallets)
    unallocated_income = max(0.0, round(total_income - total_allocated, 2))

    total_balance = sum(w.balance for w in wallets)
    total_locked_savings = sum(w.balance for w in wallets if w.is_locked)
    total_spent = sum(max(0.0, w.allocated_amount - w.balance) for w in wallets)
    total_remaining = round(total_balance, 2)

    savings_rate = round((total_locked_savings / total_income * 100), 1) if total_income > 0 else 0.0
    health_score = calculate_health_score(total_income, total_spent, total_locked_savings, wallets)

    formatted_wallets = [format_wallet_response(w) for w in wallets]
    formatted_expenses = [format_expense_response(e) for e in expenses]

    # Generate Alerts
    alerts: List[AlertItem] = []
    for w in formatted_wallets:
        if not w.is_locked:
            if w.balance == 0 and w.allocated_amount > 0:
                alerts.append(AlertItem(
                    wallet_id=w.id,
                    wallet_name=w.name,
                    type="critical",
                    message=f"'{w.name}' is completely exhausted (₹0.00 left).",
                    remaining_percentage=0.0
                ))
            elif w.remaining_percentage <= 20.0 and w.allocated_amount > 0:
                alerts.append(AlertItem(
                    wallet_id=w.id,
                    wallet_name=w.name,
                    type="warning",
                    message=f"'{w.name}' is below 20% (₹{w.balance:,.2f} left).",
                    remaining_percentage=w.remaining_percentage
                ))

    return DashboardSummaryResponse(
        user_name=user.name,
        user_email=user.email,
        currency=settings.DEFAULT_CURRENCY_SYMBOL,
        total_income=total_income,
        total_allocated=total_allocated,
        unallocated_income=unallocated_income,
        total_spent=round(total_spent, 2),
        total_remaining=total_remaining,
        total_locked_savings=round(total_locked_savings, 2),
        savings_rate_percent=savings_rate,
        health_score=health_score,
        wallets=formatted_wallets,
        recent_expenses=formatted_expenses,
        alerts=alerts
    )


def month_end_rollover(db: Session, target_savings_name: str = "Savings & Emergency", user_id: int = 1) -> Tuple[float, int]:
    """Month-End Closure: sweeps surplus into locked savings and resets spending wallets."""
    wallets = get_wallets(db, user_id)
    if not wallets:
        return 0.0, 0

    savings_wallet = next((w for w in wallets if w.name.lower() == target_savings_name.lower() or w.is_locked), None)
    if not savings_wallet:
        savings_wallet = Wallet(
            user_id=user_id,
            name=target_savings_name,
            icon="piggy-bank",
            color="#FACC15",
            allocated_amount=0.0,
            balance=0.0,
            is_locked=True,
            lock_reason="Designated Emergency & Savings Vault"
        )
        db.add(savings_wallet)
        db.commit()
        db.refresh(savings_wallet)

    swept_amount = 0.0
    reset_count = 0

    for w in wallets:
        if w.id != savings_wallet.id and not w.is_locked:
            leftover = max(0.0, w.balance)
            if leftover > 0:
                swept_amount += leftover
            w.balance = w.allocated_amount
            reset_count += 1

    savings_wallet.balance = round(savings_wallet.balance + swept_amount, 2)
    savings_wallet.allocated_amount = round(savings_wallet.allocated_amount + swept_amount, 2)

    db.commit()
    return round(swept_amount, 2), reset_count


def seed_demo_data(db: Session, user_id: int = 1):
    """Populate a realistic, demo-ready financial profile."""
    db.query(Expense).filter(Expense.user_id == user_id).delete()
    db.query(Wallet).filter(Wallet.user_id == user_id).delete()
    db.query(Income).filter(Income.user_id == user_id).delete()
    db.commit()

    now = utc_now()
    income = Income(
        user_id=user_id,
        amount=45000.0,
        month=now.month,
        year=now.year,
        note="Software Engineer Monthly Salary"
    )
    db.add(income)
    db.commit()

    wallet_data = [
        {"name": "Rent & Housing", "icon": "home", "color": "#3B82F6", "allocated": 15000.0, "locked": False},
        {"name": "Groceries & Supermarket", "icon": "cart", "color": "#22C55E", "allocated": 8000.0, "locked": False},
        {"name": "Shopping & Gear", "icon": "shopping-bag", "color": "#8B5CF6", "allocated": 5000.0, "locked": False},
        {"name": "Dining & Weekend Fun", "icon": "film", "color": "#F97316", "allocated": 4000.0, "locked": False},
        {"name": "Emergency Reserve 🔒", "icon": "piggy-bank", "color": "#FACC15", "allocated": 10000.0, "locked": True},
    ]

    created_wallets = {}
    for wd in wallet_data:
        w = Wallet(
            user_id=user_id,
            name=wd["name"],
            icon=wd["icon"],
            color=wd["color"],
            allocated_amount=wd["allocated"],
            balance=wd["allocated"],
            is_locked=wd["locked"],
            lock_reason="Guaranteed Savings Commitment" if wd["locked"] else None
        )
        db.add(w)
        db.commit()
        db.refresh(w)
        created_wallets[wd["name"]] = w

    expenses_data = [
        {"wallet": "Rent & Housing", "amount": 13500.0, "desc": "Monthly Apartment Rent", "merchant": "Landlord Corp", "pay": "NetBanking", "days_ago": 7},
        {"wallet": "Rent & Housing", "amount": 1100.0, "desc": "High-Speed Fiber WiFi", "merchant": "Jio Fiber", "pay": "UPI", "days_ago": 6},
        {"wallet": "Groceries & Supermarket", "amount": 2850.0, "desc": "Monthly Grocery Restock", "merchant": "Nature's Basket", "pay": "Card", "days_ago": 5},
        {"wallet": "Groceries & Supermarket", "amount": 780.0, "desc": "Fresh Greens & Milk", "merchant": "Blinkit", "pay": "UPI", "days_ago": 2},
        {"wallet": "Shopping & Gear", "amount": 2400.0, "desc": "Ergonomic Desk Lamp", "merchant": "IKEA", "pay": "UPI", "days_ago": 4},
        {"wallet": "Dining & Weekend Fun", "amount": 1800.0, "desc": "Sushi Dinner with Colleagues", "merchant": "Origami Kitchen", "pay": "Card", "days_ago": 1},
    ]

    for ed in expenses_data:
        w = created_wallets.get(ed["wallet"])
        if w:
            w.balance = round(w.balance - ed["amount"], 2)
            exp = Expense(
                wallet_id=w.id,
                user_id=user_id,
                amount=ed["amount"],
                description=ed["desc"],
                merchant=ed["merchant"],
                payment_method=ed["pay"],
                date=now - datetime.timedelta(days=ed["days_ago"])
            )
            db.add(exp)

    db.commit()
