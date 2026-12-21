import sys
import unittest
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from backend.app.database import Base
from backend.app.models import User, Income, Wallet, Expense
from backend.app.schemas import (
    UserRegister, IncomeCreate, WalletCreate, WalletUpdate, ExpenseCreate
)
from backend.app import crud
from fastapi import HTTPException

SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False}
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class TestNeedWiseCoreLogic(unittest.TestCase):

    def setUp(self):
        Base.metadata.create_all(bind=engine)
        self.db = TestingSessionLocal()
        crud.get_or_create_default_user(self.db)

    def tearDown(self):
        self.db.close()
        Base.metadata.drop_all(bind=engine)

    def test_user_registration_and_authentication(self):
        # Register user
        reg = UserRegister(
            name="Sarah Connor",
            email="sarah@skynet.com",
            password="securePassword123",
            monthly_income=65000.0
        )
        user = crud.register_user(self.db, reg)
        self.assertEqual(user.name, "Sarah Connor")
        self.assertEqual(user.email, "sarah@skynet.com")
        self.assertIsNotNone(user.token)

        # Login user
        logged_in = crud.login_user(self.db, "sarah@skynet.com", "securePassword123")
        self.assertEqual(logged_in.id, user.id)

        # Token lookup
        found = crud.get_user_by_token(self.db, logged_in.token)
        self.assertEqual(found.id, user.id)

        # Income initialized automatically
        inc = crud.get_current_income(self.db, user.id)
        self.assertIsNotNone(inc)
        self.assertEqual(inc.amount, 65000.0)

    def test_income_management(self):
        inc = crud.set_income(self.db, IncomeCreate(amount=45000.0, note="Monthly Salary"), user_id=1)
        self.assertEqual(inc.amount, 45000.0)

        current = crud.get_current_income(self.db, user_id=1)
        self.assertIsNotNone(current)
        self.assertEqual(current.amount, 45000.0)

    def test_wallet_allocation_cap(self):
        crud.set_income(self.db, IncomeCreate(amount=30000.0), user_id=1)

        # Allocate Wallet 1: ₹20,000 (Success)
        w1 = crud.create_wallet(self.db, WalletCreate(
            name="Rent & Utilities",
            allocated_amount=20000.0,
            icon="home",
            color="#3B82F6"
        ), user_id=1)
        self.assertEqual(w1.balance, 20000.0)

        # Allocate Wallet 2: ₹15,000 (Should be strictly rejected because 20k + 15k = 35k > 30k)
        with self.assertRaises(HTTPException) as ctx:
            crud.create_wallet(self.db, WalletCreate(
                name="Shopping",
                allocated_amount=15000.0
            ), user_id=1)
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("Allocation exceeded", ctx.exception.detail)

    def test_overspending_prevention(self):
        crud.set_income(self.db, IncomeCreate(amount=30000.0), user_id=1)
        w = crud.create_wallet(self.db, WalletCreate(
            name="Groceries",
            allocated_amount=5000.0,
            icon="cart"
        ), user_id=1)

        # Spend ₹1,500 (Allowed)
        exp = crud.add_expense(self.db, ExpenseCreate(
            wallet_id=w.id,
            amount=1500.0,
            description="Supermarket haul",
            merchant="BigBasket"
        ), user_id=1)
        self.assertEqual(exp.amount, 1500.0)
        self.assertEqual(w.balance, 3500.0)

        # Spend ₹5,000 from Groceries (Attempt to overspend by ₹1,500)
        with self.assertRaises(HTTPException) as ctx:
            crud.add_expense(self.db, ExpenseCreate(
                wallet_id=w.id,
                amount=5000.0,
                description="Luxury caviar",
                merchant="Gourmet Store"
            ), user_id=1)
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("Insufficient funds", ctx.exception.detail)

        # Balance remains untouched at ₹3,500
        self.assertEqual(w.balance, 3500.0)

    def test_locked_savings_protection_and_unlock(self):
        crud.set_income(self.db, IncomeCreate(amount=50000.0), user_id=1)
        w = crud.create_wallet(self.db, WalletCreate(
            name="Emergency Fund",
            allocated_amount=15000.0,
            is_locked=True
        ), user_id=1)

        # Attempt to spend from Locked Wallet -> Rejected!
        with self.assertRaises(HTTPException) as ctx:
            crud.add_expense(self.db, ExpenseCreate(
                wallet_id=w.id,
                amount=2000.0,
                description="Weekend getaway tickets"
            ), user_id=1)
        self.assertEqual(ctx.exception.status_code, 400)
        self.assertIn("locked 🔒", ctx.exception.detail)

        # Unlock wallet with a justified reason
        unlocked_w = crud.unlock_wallet(self.db, w.id, reason="Medical emergency medication", user_id=1)
        self.assertFalse(unlocked_w.is_locked)

        # Now expense goes through
        exp = crud.add_expense(self.db, ExpenseCreate(
            wallet_id=w.id,
            amount=2000.0,
            description="Hospital Pharmacy"
        ), user_id=1)
        self.assertEqual(exp.amount, 2000.0)
        self.assertEqual(unlocked_w.balance, 13000.0)

    def test_expense_refund(self):
        crud.set_income(self.db, IncomeCreate(amount=20000.0), user_id=1)
        w = crud.create_wallet(self.db, WalletCreate(
            name="Books & Courses",
            allocated_amount=4000.0
        ), user_id=1)

        exp = crud.add_expense(self.db, ExpenseCreate(
            wallet_id=w.id,
            amount=1200.0,
            description="System Design Course"
        ), user_id=1)
        self.assertEqual(w.balance, 2800.0)

        # Refund (delete) expense
        crud.delete_expense(self.db, exp.id, user_id=1)
        self.assertEqual(w.balance, 4000.0)

    def test_month_end_rollover(self):
        crud.set_income(self.db, IncomeCreate(amount=30000.0), user_id=1)
        w1 = crud.create_wallet(self.db, WalletCreate(name="Food", allocated_amount=10000.0), user_id=1)
        w2 = crud.create_wallet(self.db, WalletCreate(name="Savings & Emergency", allocated_amount=5000.0, is_locked=True), user_id=1)

        crud.add_expense(self.db, ExpenseCreate(wallet_id=w1.id, amount=3000.0, description="Groceries"), user_id=1)
        self.assertEqual(w1.balance, 7000.0)

        # Trigger rollover
        swept, count = crud.month_end_rollover(self.db, target_savings_name="Savings & Emergency", user_id=1)
        self.assertEqual(swept, 7000.0)
        self.assertEqual(w2.balance, 12000.0)
        self.assertEqual(w1.balance, 10000.0)

    def test_summary_and_alerts(self):
        crud.set_income(self.db, IncomeCreate(amount=20000.0), user_id=1)
        w = crud.create_wallet(self.db, WalletCreate(name="Fun", allocated_amount=2000.0), user_id=1)
        crud.add_expense(self.db, ExpenseCreate(wallet_id=w.id, amount=1800.0, description="Video games"), user_id=1)

        summary = crud.get_dashboard_summary(self.db, user_id=1)
        self.assertEqual(summary.total_spent, 1800.0)
        self.assertEqual(summary.total_remaining, 200.0)
        self.assertTrue(any(a.wallet_id == w.id and a.type == "warning" for a in summary.alerts))
        self.assertGreater(summary.health_score, 0)


if __name__ == "__main__":
    unittest.main()
