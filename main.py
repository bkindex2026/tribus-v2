from fastapi import FastAPI, HTTPException, Depends, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session
from passlib.context import CryptContext
import os

from models import SessionLocal, UsuarioDB, init_db

init_db()

app = FastAPI(title="Tribus v2.0 - API & Servidor PWA")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class RegistroRequest(BaseModel):
    nickname: str = Field(..., min_length=3, max_length=30)
    email: EmailStr
    password: str = Field(..., min_length=6)
    civilizacion_favorita: str = "Egipcia"

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

@app.get("/")
def servir_juego():
    if os.path.exists("index.html"):
        return FileResponse("index.html", media_type="text/html")
    raise HTTPException(status_code=404, detail="Archivo index.html no encontrado.")

@app.get("/manifest.json")
def servir_manifest():
    if os.path.exists("manifest.json"):
        return FileResponse("manifest.json", media_type="application/json")
    raise HTTPException(status_code=404, detail="Archivo manifest.json no encontrado.")

@app.post("/api/register", status_code=status.HTTP_201_CREATED)
def registrar_jugador(payload: RegistroRequest, db: Session = Depends(get_db)):
    try:
        existe_nick = db.query(UsuarioDB).filter(UsuarioDB.nickname == payload.nickname.strip()).first()
        if existe_nick:
            raise HTTPException(status_code=400, detail="El Nickname ya está en uso.")

        existe_email = db.query(UsuarioDB).filter(UsuarioDB.email == payload.email.lower().strip()).first()
        if existe_email:
            raise HTTPException(status_code=400, detail="El Correo Electrónico ya está registrado.")

        nuevo = UsuarioDB(
            nickname=payload.nickname.strip(),
            email=payload.email.lower().strip(),
            password_hash=pwd_context.hash(payload.password),
            civilizacion_favorita=payload.civilizacion_favorita
        )
        db.add(nuevo)
        db.commit()
        db.refresh(nuevo)

        return {
            "status": "ok",
            "nickname": nuevo.nickname,
            "email": nuevo.email,
            "civilizacion_favorita": nuevo.civilizacion_favorita
        }
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Error interno de base de datos: {str(exc)}")

@app.post("/api/login")
def autenticar_jugador(payload: LoginRequest, db: Session = Depends(get_db)):
    usuario = db.query(UsuarioDB).filter(UsuarioDB.email == payload.email.lower().strip()).first()
    if not usuario or not pwd_context.verify(payload.password, usuario.password_hash):
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos.")

    return {
        "status": "ok",
        "nickname": usuario.nickname,
        "email": usuario.email,
        "civilizacion_favorita": usuario.civilizacion_favorita,
        "victorias_totales": usuario.victorias_totales
    }