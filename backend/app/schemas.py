from typing import List, Optional
import datetime
from pydantic import BaseModel, Field

# ----------------- Auth Schemas -----------------
class UserRegister(BaseModel):
    name: str = Field(..., min_length=2, max_length=100)
    email: str = Field(..., min_length=5, max_length=150)
    password: str = Field(..., min_length=4, max_length=100)
    monthly_income: Optional[float] = Field(None, ge=0)

class UserLogin(BaseModel):
    email: str
    password: str

class UserProfileUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    new_password: Optional[str] = None
    monthly_income: Optional[float] = None

class AuthResponse(BaseModel):
    user_id: int
    name: str
    email: str
    token: str
    message: str

class UserProfileResponse(BaseModel):
    user_id: int
    name: str
    email: str
    monthly_income: float
    wallets_count: int
    created_at: datetime.datetime

# ----------------- Income Schemas -----------------
class IncomeCreate(BaseModel):
    amount: float = Field(..., gt=0, description="Monthly income must be greater than 0")
    note: Optional[str] = "Primary Monthly Income"

class IncomeResponse(BaseModel):
    id: int
    user_id: int
    amount: float
    month: int
    year: int
    note: Optional[str]
    created_at: datetime.datetime

    class Config:
        from_attributes = True

# ----------------- Wallet Schemas -----------------
class WalletBase(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    allocated_amount: float = Field(..., ge=0, description="Allocated amount must be >= 0")
    icon: Optional[str] = "wallet"
    color: Optional[str] = "#10B981"
    is_locked: Optional[bool] = False

class WalletCreate(WalletBase):
    pass

class WalletUpdate(BaseModel):
    name: Optional[str] = None
    allocated_amount: Optional[float] = None
    icon: Optional[str] = None
    color: Optional[str] = None

class WalletLockRequest(BaseModel):
    reason: Optional[str] = "Disciplined Savings Lock"

class WalletUnlockRequest(BaseModel):
    reason: str = Field(..., min_length=3, description="A valid reason is required to unlock this wallet")
    confirm: bool = True

class WalletResponse(WalletBase):
    id: int
    user_id: int
    balance: float
    spent_amount: float
    spent_percentage: float
    remaining_percentage: float
    is_locked: bool
    lock_reason: Optional[str]
    created_at: datetime.datetime
    updated_at: datetime.datetime

    class Config:
        from_attributes = True

# ----------------- Expense Schemas -----------------
class ExpenseCreate(BaseModel):
    wallet_id: int
    amount: float = Field(..., gt=0, description="Expense amount must be greater than 0")
    description: str = Field(..., min_length=1, max_length=255)
    merchant: Optional[str] = None
    payment_method: Optional[str] = "UPI"
    date: Optional[datetime.datetime] = None

class ExpenseResponse(BaseModel):
    id: int
    wallet_id: int
    wallet_name: str
    wallet_color: str
    amount: float
    description: str
    merchant: Optional[str]
    payment_method: str
    date: datetime.datetime
    created_at: datetime.datetime

    class Config:
        from_attributes = True

# ----------------- Alert Schemas -----------------
class AlertItem(BaseModel):
    wallet_id: int
    wallet_name: str
    type: str # 'warning', 'critical', 'info'
    message: str
    remaining_percentage: float

# ----------------- Dashboard Summary -----------------
class DashboardSummaryResponse(BaseModel):
    user_name: str
    user_email: str
    currency: str
    total_income: float
    total_allocated: float
    unallocated_income: float
    total_spent: float
    total_remaining: float
    total_locked_savings: float
    savings_rate_percent: float
    health_score: int
    wallets: List[WalletResponse]
    recent_expenses: List[ExpenseResponse]
    alerts: List[AlertItem]

# ----------------- Rollover Schemas -----------------
class RolloverRequest(BaseModel):
    target_savings_wallet_name: Optional[str] = "Savings & Emergency"

class RolloverResponse(BaseModel):
    message: str
    transferred_to_savings: float
    active_wallets_reset_count: int
