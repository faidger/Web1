from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database.db import Base, engine
from routers import admin, teacher, student, technician, terminal
from routers.auth_router import router as auth_router  # новый роутер аутентификации

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Education API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://127.0.0.1:8000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router)
app.include_router(admin.router)
app.include_router(teacher.router)
app.include_router(student.router)
app.include_router(technician.router)
app.include_router(terminal.router)

@app.get("/")
def root():
    return {"message": "Education API is running"}
