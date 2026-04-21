from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from datetime import timedelta
from .auth import authenticate_user, authenticate_terminal, create_access_token, get_password_hash
from database.db import get_db, User as DBUser, Terminal as DBTerminal
from database.models import LoginRequest, TerminalLoginRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])

@router.post("/login", response_model=TokenResponse)
def login(request: LoginRequest, db: Session = Depends(get_db)):
    user = authenticate_user(db, request.email, request.password)
    if not user:
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    access_token = create_access_token(data={"sub": str(user.id)})
    return TokenResponse(
        access_token=access_token,
        role=user.role,
        user_id=user.id
    )

@router.post("/terminal/login", response_model=TokenResponse)
def terminal_login(request: TerminalLoginRequest, db: Session = Depends(get_db)):
    terminal = authenticate_terminal(db, request.terminal_id, request.secret_key)
    if not terminal:
        raise HTTPException(status_code=401, detail="Invalid terminal credentials")
    access_token = create_access_token(
        data={"terminal_id": str(terminal.id)},
        expires_delta=timedelta(days=1)
    )
    return TokenResponse(
        access_token=access_token,
        terminal_id=terminal.id
    )

@router.post("/refresh", response_model=TokenResponse)
def refresh(token: str, db: Session = Depends(get_db)):
    # Упрощённая реализация: ожидаем, что клиент пришлёт старый токен в теле
    # Для простоты перевыпускаем новый с теми же данными
    from jose import jwt
    from routers.auth import SECRET_KEY, ALGORITHM
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        if user_id:
            user = db.query(DBUser).filter(DBUser.id == int(user_id)).first()
            if user and user.is_active:
                new_token = create_access_token(data={"sub": str(user.id)})
                return TokenResponse(access_token=new_token, role=user.role, user_id=user.id)
        terminal_id = payload.get("terminal_id")
        if terminal_id:
            terminal = db.query(DBTerminal).filter(DBTerminal.id == int(terminal_id)).first()
            if terminal:
                new_token = create_access_token(data={"terminal_id": str(terminal.id)})
                return TokenResponse(access_token=new_token, terminal_id=terminal.id)
    except:
        raise HTTPException(401, "Invalid token")
    raise HTTPException(401, "Could not refresh")
