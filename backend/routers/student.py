from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from database.db import get_db
from database.db import (
    Student as DBStudent,
    Group as DBGroup,
    Schedule as DBSchedule,
    Attendance as DBAttendance,
    TeacherSchedule as DBTeacherSchedule,
    Teacher as DBTeacher
)
from database.models import StudentOwnProfile, StudentAttendanceRecord, StudentScheduleItem, TeacherProfile
from auth import get_current_student

router = APIRouter(prefix="/student", tags=["Student"], dependencies=[Depends(get_current_student)])

def get_student_by_user_id(user_id: int, db: Session):
    student = db.query(DBStudent).filter(DBStudent.user_id == user_id).first()
    if not student:
        raise HTTPException(404, "Student profile not found")
    return student

@router.get("/profile", response_model=StudentOwnProfile)
def get_own_profile(current_user=Depends(get_current_student), db: Session = Depends(get_db)):
    student = get_student_by_user_id(current_user.id, db)
    group = db.query(DBGroup).filter(DBGroup.id == student.group_id).first()
    return StudentOwnProfile(
        id=student.id,
        first_name=student.first_name,
        last_name=student.last_name,
        patronymic_name=student.patronymic_name,
        group=group,
        user=current_user
    )

@router.get("/attendance", response_model=List[StudentAttendanceRecord])
def get_my_attendance(
    from_date: Optional[datetime] = Query(None),
    to_date: Optional[datetime] = Query(None),
    current_user=Depends(get_current_student),
    db: Session = Depends(get_db)
):
    student = get_student_by_user_id(current_user.id, db)
    query = db.query(DBAttendance).filter(DBAttendance.student_id == student.id)
    if from_date:
        query = query.filter(DBAttendance.timestamp >= from_date)
    if to_date:
        query = query.filter(DBAttendance.timestamp <= to_date)
    records = query.all()
    result = []
    for rec in records:
        lesson = rec.lesson
        result.append(StudentAttendanceRecord(
            lesson_id=rec.lesson_id,
            lesson_name=lesson.name,
            date=lesson.lesson_date,
            status=rec.status
        ))
    return result

@router.get("/schedule", response_model=List[StudentScheduleItem])
def get_my_schedule(
    date: Optional[datetime] = Query(None),
    week: bool = Query(False),
    current_user=Depends(get_current_student),
    db: Session = Depends(get_db)
):
    student = get_student_by_user_id(current_user.id, db)
    query = db.query(DBSchedule).join(DBGroupSchedule).filter(DBGroupSchedule.group_id == student.group_id)
    if date:
        if week:
            start = date - timedelta(days=date.weekday())
            end = start + timedelta(days=7)
            query = query.filter(DBSchedule.lesson_date >= start, DBSchedule.lesson_date < end)
        else:
            query = query.filter(DBSchedule.lesson_date >= date, DBSchedule.lesson_date < date + timedelta(days=1))
    lessons = query.all()
    result = []
    for lesson in lessons:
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
        result.append(StudentScheduleItem(
            lesson_id=lesson.id,
            name=lesson.name,
            lesson_number=lesson.lesson_number,
            room=lesson.room,
            teachers=teachers
        ))
    return result