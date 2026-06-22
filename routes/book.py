from fastapi import APIRouter, Depends, HTTPException, status
from typing import Annotated
from sqlalchemy.orm import Session
from database import SessionLocal
from model import Book

bookRouter = APIRouter(prefix="/books", tags=["Book Catalog"])

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]

@bookRouter.get('/', summary="List all available books")
def get_all_books(db: db_dependency):
    books = db.query(Book).filter(Book.is_available == True).all()
    if not books:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="No books available.")
    return books