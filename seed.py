from database import SessionLocal
from model import User
from passlib.context import CryptContext

bcrypt = CryptContext(schemes=['bcrypt'], deprecated="auto")

def seed_default_admin():
    db = SessionLocal()
    try:
        if not db.query(User).filter(User.username == "admin").first():
            db.add(User(
                first_name="admin",
                last_name="admin",
                username="admin",
                email="admin@admin.com",
                password=bcrypt.hash("admin"),
                role="admin",
                balance=0,
                is_active=True
            ))
            db.commit()
            print("✅ Default admin seeded.")
        else:
            print("ℹ️ Admin already exists, skipping.")
    finally:
        db.close()  