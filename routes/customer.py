from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional, Annotated
from database import SessionLocal
from model import User, Book
from .auth import get_current_user, bcrypt_context

customerRouter = APIRouter(tags=["Customer Operations"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]
current_user_dependency = Annotated[User, Depends(get_current_user)]

class CustomerRequest(BaseModel):
    first_name: str
    last_name: str
    username: str
    email: EmailStr
    password: str
    is_active: bool = True
    balance: int = 0
    role: Optional[str] = "user"


@customerRouter.post('/createUser', status_code=status.HTTP_201_CREATED)
def create_user(db: db_dependency, new_user: CustomerRequest):
    if new_user.role == "admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot create admin accounts here.")

    if db.query(User).filter(User.username == new_user.username).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already taken.")

    if db.query(User).filter(User.email == new_user.email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered.")

    user_data = new_user.model_dump()
    user_data["password"] = bcrypt_context.hash(new_user.password)
    db.add(User(**user_data))
    db.commit()
    return {"message": "User created successfully"}

@customerRouter.post('/purchasebook/{book_id}')
def purchase_book(book_id: int, db: db_dependency, current_user: current_user_dependency):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found.")
    if not book.is_available:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Book is not available.")
    if current_user.role != "admin" and current_user.balance < book.price:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient funds. Book costs {book.price}, your balance is {current_user.balance}."
        )
    if current_user.role != "admin":
        current_user.balance -= book.price
    book.owner_id = current_user.id
    book.is_available = False
    db.commit()
    return {"message": f"'{book.title}' purchased successfully.", "remaining_balance": current_user.balance}

@customerRouter.post('/returnbook/{book_id}')
def return_book(book_id: int, db: db_dependency, current_user: current_user_dependency):
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found.")
    if book.owner_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="You do not own this book.")
    book.is_available = True
    book.owner_id = None
    db.commit()
    return {"message": f"'{book.title}' returned successfully."}

@customerRouter.put('/addbalance')
def add_balance(amount: int, db: db_dependency, current_user: current_user_dependency):
    if amount <= 0:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Amount must be positive.")
    current_user.balance += amount
    db.commit()
    return {"message": "Balance updated.", "new_balance": current_user.balance}