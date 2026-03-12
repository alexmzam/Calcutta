import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.user import User
from app.models.transaction import Transaction, TransactionType
from app.schemas.user import UserCreate, UserRead, UserDeposit

router = APIRouter(prefix="/users", tags=["users"])


@router.post("/", response_model=UserRead, status_code=201)
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    if db.query(User).filter_by(username=payload.username).first():
        raise HTTPException(status_code=409, detail="Username already taken")
    if db.query(User).filter_by(email=payload.email).first():
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(
        username=payload.username,
        email=payload.email,
        balance=payload.initial_balance,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.get("/{user_id}", response_model=UserRead)
def get_user(user_id: uuid.UUID, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.post("/{user_id}/deposit", response_model=UserRead)
def deposit(user_id: uuid.UUID, payload: UserDeposit, db: Session = Depends(get_db)):
    if payload.amount <= 0:
        raise HTTPException(status_code=400, detail="Deposit amount must be positive")
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    user.balance = float(user.balance) + payload.amount
    db.add(Transaction(
        transaction_type=TransactionType.DEPOSIT,
        user_id=user.id,
        amount=payload.amount,
        notes=f"Deposit of ${payload.amount:.2f}",
    ))
    db.commit()
    db.refresh(user)
    return user


@router.get("/{user_id}/transactions")
def get_transactions(user_id: uuid.UUID, db: Session = Depends(get_db)):
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    txns = db.query(Transaction).filter_by(user_id=user_id).order_by(Transaction.created_at.desc()).all()
    return txns


@router.get("/{user_id}/portfolio")
def get_portfolio(user_id: uuid.UUID, db: Session = Depends(get_db)):
    from app.models.ownership import Ownership
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    ownerships = db.query(Ownership).filter_by(user_id=user_id).all()
    return {
        "user_id": str(user_id),
        "balance": float(user.balance),
        "equity_stakes": [
            {
                "team_id": str(o.team_id),
                "stake": float(o.stake),
                "cost_basis": float(o.cost_basis),
            }
            for o in ownerships
        ],
    }
