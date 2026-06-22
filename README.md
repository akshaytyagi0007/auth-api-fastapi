# 📚 Library App

A REST API built with **FastAPI** and **SQLite** for managing a digital library — supports user registration, book catalog, purchases, returns, and admin management.

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| Framework | FastAPI |
| Database | SQLite via SQLAlchemy |
| Auth | JWT (python-jose) |
| Password Hashing | bcrypt (passlib) |
| Validation | Pydantic v2 |

---

## 📁 Project Structure

```
LibraryApp/
├── main.py               # App entry point, lifespan, router registration
├── database.py           # DB engine, session, Base
├── model.py              # SQLAlchemy models (User, Book)
├── seed.py               # Default admin seeder
└── routes/
    ├── auth.py           # Admin routes + login + auth helpers
    ├── customer.py       # User registration, purchase, return, balance
    └── book.py           # Public book catalog
```

---

## ⚙️ Setup & Installation

### 1. Clone the repository
```bash
git clone https://github.com/akshaytyagi0007/auth-api-fastapi.git
cd library-app
```

### 2. Create and activate a virtual environment
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# macOS/Linux
source venv/bin/activate
```

### 3. Install dependencies
```bash
pip install fastapi uvicorn sqlalchemy python-jose passlib bcrypt pydantic[email]
```

### 4. Run the app
```bash
uvicorn main:app --reload
```

The API will be available at `http://127.0.0.1:8000`  
Interactive docs at `http://127.0.0.1:8000/docs`

---

## 🔐 Default Admin Account

A default admin is automatically seeded on first startup — no manual setup needed.

| Field | Value |
|---|---|
| Username | `admin` |
| Password | `admin` |
| Email | `admin@admin.com` |
| Role | `admin` |

> ⚠️ Change the default password after first login in a production environment.

The seeder is idempotent — it checks if the admin already exists before creating, so it is safe to restart the app without duplicating the admin.

---

## 🔑 Authentication

The app uses **JWT Bearer tokens**.

1. Call `POST /admin/login` with your username and password
2. Copy the `access_token` from the response
3. Click **Authorize** in Swagger UI (`/docs`) and paste the token

Tokens expire after **30 minutes**.

---

## 📖 API Reference

### Auth & Admin — `/admin`

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/admin/login` | ❌ | Login and receive JWT token |
| `GET` | `/admin/getuser` | ✅ | List all users with their owned books |
| `POST` | `/admin/createAdmin` | ✅ Admin | Create a new admin account |
| `POST` | `/admin/addBook` | ✅ Admin | Add a new book to the catalog |
| `PUT` | `/admin/updateBook/{book_id}` | ✅ Admin | Update an existing book |
| `DELETE` | `/admin/deleteUser` | ✅ Admin | Delete a user by username and ID |
| `DELETE` | `/admin/deleteBook/{book_id}` | ✅ Admin | Delete a book by ID |

---

### Customer — `/`

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/createUser` | ❌ | Register a new user account |
| `POST` | `/purchasebook/{book_id}` | ✅ User | Purchase an available book |
| `POST` | `/returnbook/{book_id}` | ✅ User | Return a previously purchased book |
| `PUT` | `/addbalance` | ✅ User | Top up account balance |

---

### Books — `/books`

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/books/` | ❌ | List all available books |

---

## 🗄️ Database Models

### User
| Field | Type | Notes |
|---|---|---|
| `id` | Integer | Primary key |
| `first_name` | String | Optional |
| `last_name` | String | Optional |
| `username` | String | Unique, required |
| `email` | String | Unique, required |
| `password` | String | Hashed with bcrypt |
| `balance` | Integer | Default 0 |
| `is_active` | Boolean | Default True |
| `role` | String | `user` or `admin` |

### Book
| Field | Type | Notes |
|---|---|---|
| `id` | Integer | Primary key |
| `title` | String | Required |
| `author` | String | Required |
| `year` | Integer | Publication year |
| `category` | String | Genre/category |
| `price` | Integer | Default 0 |
| `is_available` | Boolean | Default True |
| `owner_id` | Integer | FK → User, nullable |

---

## 🚦 Business Rules

- Users **cannot** create admin accounts via `/createUser` — use `/admin/createAdmin` instead (requires existing admin token)
- A book must be **available** (`is_available = True`) to be purchased
- Users need sufficient **balance** to purchase a book; admins can purchase without balance checks
- Only the **owner** of a book can return it
- Deleting a user automatically **releases** all their books back to available
- Balance top-ups must be a **positive** amount

---

## 🔒 Security Notes

- JWT secret key is currently hardcoded — move it to an `.env` file for production
- Default admin credentials should be changed immediately after first deployment
- Passwords are hashed using bcrypt and never stored in plain text

---

## 📝 Environment Variables (Recommended for Production)

Create a `.env` file:
```env
SECRET_KEY=your-very-secure-random-key
DATABASE_URL=sqlite:///./LibraryApp.db
```

And load it using `python-dotenv`:
```bash
pip install python-dotenv
```

```python
# database.py
from dotenv import load_dotenv
import os
load_dotenv()
DB_URL = os.getenv("DATABASE_URL", "sqlite:///./LibraryApp.db")
```
---

## 👨‍💻 Author

- GitHub — [@akshaytyagi0007](https://github.com/akshaytyagi0007)

---

## 📄 License

This project is open source and available under the [MIT License](LICENSE).