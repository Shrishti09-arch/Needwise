import datetime
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.orm import relationship
from .database import Base

def utc_now():
    return datetime.datetime.now(datetime.timezone.utc)

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(150), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=True)
    salt = Column(String(64), nullable=True)
    token = Column(String(128), index=True, nullable=True)
    created_at = Column(DateTime, default=utc_now)

    incomes = relationship("Income", back_populates="user", cascade="all, delete-orphan")
    wallets = relationship("Wallet", back_populates="user", cascade="all, delete-orphan")
    expenses = relationship("Expense", back_populates="user", cascade="all, delete-orphan")


class Income(Base):
    __tablename__ = "incomes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    amount = Column(Float, nullable=False)
    month = Column(Integer, default=lambda: utc_now().month)
    year = Column(Integer, default=lambda: utc_now().year)
    note = Column(String(200), default="Primary Monthly Income")
    created_at = Column(DateTime, default=utc_now)

    user = relationship("User", back_populates="incomes")


class Wallet(Base):
    __tablename__ = "wallets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(100), nullable=False)
    icon = Column(String(50), default="wallet")
    color = Column(String(30), default="#10B981")
    allocated_amount = Column(Float, nullable=False, default=0.0)
    balance = Column(Float, nullable=False, default=0.0)
    is_locked = Column(Boolean, default=False)
    lock_reason = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=utc_now)
    updated_at = Column(DateTime, default=utc_now, onupdate=utc_now)

    user = relationship("User", back_populates="wallets")
    expenses = relationship("Expense", back_populates="wallet", cascade="all, delete-orphan")


class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)
    wallet_id = Column(Integer, ForeignKey("wallets.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    amount = Column(Float, nullable=False)
    description = Column(String(255), nullable=False)
    merchant = Column(String(100), nullable=True)
    payment_method = Column(String(50), default="UPI")  # UPI, Card, Cash, NetBanking
    date = Column(DateTime, default=utc_now)
    created_at = Column(DateTime, default=utc_now)

    wallet = relationship("Wallet", back_populates="expenses")
    user = relationship("User", back_populates="expenses")
