from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, timedelta

from database.db import get_db
from database.db import (
    Student as DBStudent,
    Schedule as DBSchedule,
    Attendance as DBAttendance,
    Terminal as DBTerminal,
    Group as DBGroup,
    TeacherSchedule as DBTeacherSchedule,
    Teacher as DBTeacher
)
from database.models import (
    BiometryIdentifyRequest, BiometryIdentifyResponse,
    TerminalAttendanceRequest, CurrentLessonResponse,
    HeartbeatRequest, TeacherProfile, Group
)
from auth import get_current_terminal

router = APIRouter(prefix="/terminal", tags=["Terminal"], dependencies=[Depends(get_current_terminal)])

@router.post("/identify", response_model=BiometryIdentifyResponse)
def identify_student(
    request: BiometryIdentifyRequest,
    current_terminal=Depends(get_current_terminal),
    db: Session = Depends(get_db)
):
    # Поиск студента по биометрии (в реальности биометрия – это хэш/вектор)
    student = db.query(DBStudent).filter(DBStudent.biometry == request.biometry_data).first()
    if not student:
        raise HTTPException(404, detail="Student not found")
    group = db.query(DBGroup).filter(DBGroup.id == student.group_id).first()
    return BiometryIdentifyResponse(
        student_id=student.id,
        first_name=student.first_name,
        last_name=student.last_name,
        group_name=group.name if group else "",
        group_id=student.group_id
    )

@router.post("/attendance")
def mark_terminal_attendance(
    request: TerminalAttendanceRequest,
    current_terminal=Depends(get_current_terminal),
    db: Session = Depends(get_db)
):
    # Если lesson_id не передан, определяем текущее занятие по времени и room_id терминала
    lesson_id = request.lesson_id
    if lesson_id is None:
        # Находим текущее занятие в аудитории терминала
        now = request.timestamp
        lesson = db.query(DBSchedule).filter(
            DBSchedule.room_id == current_terminal.room_id,
            DBSchedule.lesson_date <= now,
            DBSchedule.lesson_date > now - timedelta(hours=2)  # упрощённо
        ).order_by(DBSchedule.lesson_date.desc()).first()
        if not lesson:
            raise HTTPException(404, "No current lesson found in this room")
        lesson_id = lesson.id
    # Проверяем, что студент существует
    student = db.query(DBStudent).filter(DBStudent.id == request.student_id).first()
    if not student:
        raise HTTPException(404, "Student not found")
    # Создаём или обновляем запись посещаемости
    existing = db.query(DBAttendance).filter(
        DBAttendance.student_id == request.student_id,
        DBAttendance.lesson_id == lesson_id
    ).first()
    if existing:
        existing.status = request.status
        existing.timestamp = request.timestamp
    else:
        existing = DBAttendance(
            student_id=request.student_id,
            lesson_id=lesson_id,
            status=request.status,
            timestamp=request.timestamp
        )
        db.add(existing)
    db.commit()
    return {"status": "recorded", "attendance_id": existing.id}

@router.get("/current-lesson", response_model=Optional[CurrentLessonResponse])
def get_current_lesson(
    current_terminal=Depends(get_current_terminal),
    db: Session = Depends(get_db)
):
    now = datetime.now()
    # Ищем занятие, которое идёт сейчас в этой аудитории
    lesson = db.query(DBSchedule).filter(
        DBSchedule.room_id == current_terminal.room_id,
        DBSchedule.lesson_date <= now,
        DBSchedule.lesson_date > now - timedelta(hours=3)
    ).order_by(DBSchedule.lesson_date.desc()).first()
    if not lesson:
        return None
    teachers = []
    for ts in lesson.teacher_schedules:
        teacher = ts.teacher
        teachers.append(TeacherProfile(
            id=teacher.id,
            user_id=teacher.user_id,
            first_name=teacher.first_name,
            last_name=teacher.last_name,
            patronymic_name=teacher.patronymic_name
        ))
    groups = [Group.model_validate(g.group) for g in lesson.group_schedules]
    # Примерное вычисление времени окончания (допустим, занятие длится 1.5 часа)
    end_time = lesson.lesson_date + timedelta(hours=1, minutes=30)
    return CurrentLessonResponse(
        lesson_id=lesson.id,
        name=lesson.name,
        lesson_number=lesson.lesson_number,
        start_time=lesson.lesson_date,
        end_time=end_time,
        teachers=teachers,
        groups=groups
    )

@router.get("/schedule")
def get_terminal_schedule(
    date: Optional[datetime] = Query(None),
    current_terminal=Depends(get_current_terminal),
    db: Session = Depends(get_db)
):
    if not date:
        date = datetime.now()
    lessons = db.query(DBSchedule).filter(
        DBSchedule.room_id == current_terminal.room_id,
        DBSchedule.lesson_date >= date,
        DBSchedule.lesson_date < date + timedelta(days=1)
    ).all()
    result = []
    for lesson in lessons:
        end_time = lesson.lesson_date + timedelta(hours=1, minutes=30)
        result.append({
            "lesson_id": lesson.id,
            "name": lesson.name,
            "lesson_number": lesson.lesson_number,
            "start_time": lesson.lesson_date,
            "end_time": end_time
        })
    return result

@router.post("/heartbeat")
def heartbeat(
    request: HeartbeatRequest,
    current_terminal=Depends(get_current_terminal),
    db: Session = Depends(get_db)
):
    # Обновляем время последнего контакта терминала
    terminal = db.query(DBTerminal).filter(DBTerminal.id == current_terminal.id).first()
    if terminal:
        terminal.last_seen = datetime.now()
        db.commit()
    return {"ack": True}