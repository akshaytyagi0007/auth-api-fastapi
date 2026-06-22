from contextlib import asynccontextmanager
from fastapi import FastAPI
from database import engine
import model
from routes import customer, book, auth
from seed import seed_default_admin

model.Base.metadata.create_all(bind=engine)

@asynccontextmanager
async def lifespan(app: FastAPI):
    seed_default_admin() 
    yield                
    

app = FastAPI(title="Library App", version="1.0.0", lifespan=lifespan)

app.include_router(auth.authRouter)
app.include_router(customer.customerRouter)
app.include_router(book.bookRouter)