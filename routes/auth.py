from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import jwt, JWTError
from typing import Annotated, Optional, List
from sqlalchemy.orm import Session
from database import SessionLocal
from model import User, Book
from pydantic import BaseModel, ConfigDict, EmailStr
from passlib.context import CryptContext
from datetime import timedelta, timezone, datetime

SECRET_KEY = "j66e842okupjy654hlwgj41glsq4ozv6jsnl7ymv"
ALGORITHM = "HS256"
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/admin/login")  
authRouter = APIRouter(prefix="/admin", tags=["Admin Operations"])
bcrypt_context = CryptContext(schemes=['bcrypt'], deprecated="auto")

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

db_dependency = Annotated[Session, Depends(get_db)]


class BookRequest(BaseModel):
    title: str
    author: str
    year: int
    category: str
    price: int
    is_available: bool = True
    owner_id: Optional[int] = None

class UserWithBooksResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    username: str
    email: str
    balance: int
    is_active: bool
    role: str
    books_owned: List[int] = []

class CreateAdminRequest(BaseModel):
    first_name: str
    last_name: str
    username: str
    email: EmailStr
    password: str
    balance: int = 0
    is_active: bool = True


def authenticate_user(username: str, password: str, db: Session) -> Optional[User]:
    user = db.query(User).filter(User.username == username).first()
    if not user or not bcrypt_context.verify(password, user.password):
        return None
    return user

def create_token(username: str, user_id: int, expires_delta: timedelta) -> str:
    expire = datetime.now(timezone.utc) + expires_delta
    return jwt.encode({'user': username, 'id': user_id, 'exp': expire}, SECRET_KEY, algorithm=ALGORITHM)

def get_current_user(token: Annotated[str, Depends(oauth2_scheme)], db: db_dependency):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username: str = payload.get("user")
        user_id: int = payload.get("id")
        if username is None or user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception

    user = db.query(User).filter(User.id == user_id).first()
    if user is None:
        raise credentials_exception
    return user

current_user_dependency = Annotated[User, Depends(get_current_user)]

def check_admin_role(user: User):
    if user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin permissions required."
        )


@authRouter.post('/login')  
def login(form_data: Annotated[OAuth2PasswordRequestForm, Depends()], db: db_dependency):
    user = authenticate_user(form_data.username, form_data.password, db)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    token = create_token(user.username, user.id, timedelta(minutes=30))
    return {"access_token": token, "token_type": "bearer"}

@authRouter.get('/getuser', response_model=List[UserWithBooksResponse])
def get_users(db: db_dependency,current_user : current_user_dependency):
    check_admin_role(current_user)
    users = db.query(User).all()
    return [
        UserWithBooksResponse(
            **{c.name: getattr(user, c.name) for c in User.__table__.columns},
            books_owned=[b[0] for b in db.query(Book.id).filter(Book.owner_id == user.id).all()]
        )
        for user in users
    ]

@authRouter.post('/createAdmin', status_code=status.HTTP_201_CREATED)
def create_admin(
    new_admin: CreateAdminRequest,
    db: db_dependency,
    current_user: current_user_dependency
):
    check_admin_role(current_user)

    if db.query(User).filter(User.username == new_admin.username).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username already taken.")

    if db.query(User).filter(User.email == new_admin.email).first():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email already registered.")

    user_data = new_admin.model_dump()
    user_data["password"] = bcrypt_context.hash(new_admin.password)
    user_data["role"] = "admin"

    db.add(User(**user_data))
    db.commit()
    return {"message": f"Admin '{new_admin.username}' created successfully."}

@authRouter.post('/addBook', status_code=status.HTTP_201_CREATED)
def add_book(book_request: BookRequest, db: db_dependency, current_user: current_user_dependency):
    check_admin_role(current_user)
    new_book = Book(**book_request.model_dump())
    db.add(new_book)
    db.commit()
    db.refresh(new_book)
    return {"message": "Book added successfully", "book_id": new_book.id}

@authRouter.put('/updateBook/{book_id}', status_code=status.HTTP_200_OK)
def update_book(book_id: int, book_data: BookRequest, db: db_dependency, current_user: current_user_dependency):
    check_admin_role(current_user)
    book = db.query(Book).filter(Book.id == book_id, Book.is_available == True).first()
    if not book:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found or unavailable.")
    updated = book_data.model_dump()
    updated.pop("owner_id", None)
    db.query(Book).filter(Book.id == book_id).update(updated)
    db.commit()
    return {"message": "Book updated successfully"}

@authRouter.delete('/deleteUser', status_code=status.HTTP_200_OK)
def delete_user(username: str, id: int, db: db_dependency, current_user: current_user_dependency):
    check_admin_role(current_user)
    user = db.query(User).filter(User.id == id, User.username == username).first()
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    db.query(Book).filter(Book.owner_id == id).update({"owner_id": None, "is_available": True})
    db.delete(user)
    db.commit()
    return {"message": f"User '{username}' deleted successfully."}

@authRouter.delete('/deleteBook/{book_id}', status_code=status.HTTP_200_OK)
def delete_book(book_id: int, db: db_dependency, current_user: current_user_dependency):
    check_admin_role(current_user)
    book = db.query(Book).filter(Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Book not found.")
    db.delete(book)
    db.commit()
    return {"message": f"Book {book_id} deleted successfully."}