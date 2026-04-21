from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime

from database.db import get_db
from database.db import (
    Technician as DBTechnician,
    Terminal as DBTerminal,
    TechniciansTerminal as DBTechniciansTerminal
)
from database.models import TechnicianTerminalInfo
from auth import get_current_technician

router = APIRouter(prefix="/technician", tags=["Technician"], dependencies=[Depends(get_current_technician)])

def get_technician_by_user_id(user_id: int, db: Session):
    tech = db.query(DBTechnician).filter(DBTechnician.user_id == user_id).first()
    if not tech:
        raise HTTPException(404, "Technician profile not found")
    return tech

@router.get("/terminals", response_model=List[TechnicianTerminalInfo])
def get_my_terminals(
    skip: int = 0,
    limit: int = 100,
    current_user=Depends(get_current_technician),
    db: Session = Depends(get_db)
):
    tech = get_technician_by_user_id(current_user.id, db)
    terminal_ids = [tt.terminal_id for tt in tech.technician_terminals]
    terminals = db.query(DBTerminal).filter(DBTerminal.id.in_(terminal_ids)).offset(skip).limit(limit).all()
    result = []
    for term in terminals:
        # Определяем статус (онлайн, если last_seen был в течение последних 5 минут)
        status = "offline"
        if term.last_seen and (datetime.now() - term.last_seen).total_seconds() < 300:
            status = "online"
        result.append(TechnicianTerminalInfo(
            id=term.id,
            name=term.name,
            room=term.room,
            ip_address=term.ip_address,
            status=status,
            last_seen=term.last_seen
        ))
    return result

@router.get("/terminals/{terminal_id}", response_model=TechnicianTerminalInfo)
def get_terminal_detail(terminal_id: int, current_user=Depends(get_current_technician), db: Session = Depends(get_db)):
    tech = get_technician_by_user_id(current_user.id, db)
    # Проверка, что терминал привязан к технику
    link = db.query(DBTechniciansTerminal).filter(
        DBTechniciansTerminal.technician_id == tech.id,
        DBTechniciansTerminal.terminal_id == terminal_id
    ).first()
    if not link:
        raise HTTPException(403, "Terminal not assigned to you")
    term = db.query(DBTerminal).filter(DBTerminal.id == terminal_id).first()
    if not term:
        raise HTTPException(404, "Terminal not found")
    status = "offline"
    if term.last_seen and (datetime.now() - term.last_seen).total_seconds() < 300:
        status = "online"
    return TechnicianTerminalInfo(
        id=term.id,
        name=term.name,
        room=term.room,
        ip_address=term.ip_address,
        status=status,
        last_seen=term.last_seen
    )

@router.post("/terminals/{terminal_id}/reboot")
def reboot_terminal(terminal_id: int, current_user=Depends(get_current_technician), db: Session = Depends(get_db)):
    tech = get_technician_by_user_id(current_user.id, db)
    link = db.query(DBTechniciansTerminal).filter(
        DBTechniciansTerminal.technician_id == tech.id,
        DBTechniciansTerminal.terminal_id == terminal_id
    ).first()
    if not link:
        raise HTTPException(403, "Terminal not assigned to you")
    # Здесь может быть реальная команда по сети
    return {"status": "reboot command sent"}

@router.post("/terminals/{terminal_id}/sync")
def sync_terminal(terminal_id: int, current_user=Depends(get_current_technician), db: Session = Depends(get_db)):
    tech = get_technician_by_user_id(current_user.id, db)
    link = db.query(DBTechniciansTerminal).filter(
        DBTechniciansTerminal.technician_id == tech.id,
        DBTechniciansTerminal.terminal_id == terminal_id
    ).first()
    if not link:
        raise HTTPException(403, "Terminal not assigned to you")
    # Здесь можно запустить синхронизацию расписания и т.д.
    return {"status": "sync started"}

@router.get("/terminals/{terminal_id}/logs")
def get_terminal_logs(terminal_id: int, limit: int = 50, current_user=Depends(get_current_technician), db: Session = Depends(get_db)):
    # Для демонстрации возвращаем заглушку, в реальности логи хранятся отдельно
    return [{"timestamp": datetime.now(), "level": "info", "message": "Terminal started"}]

@router.post("/terminals/{terminal_id}/config")
def update_terminal_config(terminal_id: int, config: dict, current_user=Depends(get_current_technician), db: Session = Depends(get_db)):
    tech = get_technician_by_user_id(current_user.id, db)
    link = db.query(DBTechniciansTerminal).filter(
        DBTechniciansTerminal.technician_id == tech.id,
        DBTechniciansTerminal.terminal_id == terminal_id
    ).first()
    if not link:
        raise HTTPException(403, "Terminal not assigned to you")
    # Здесь можно применить конфигурацию
    return {"status": "config updated"}