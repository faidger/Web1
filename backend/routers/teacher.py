from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from database.db import get_db
from database.db import (
    Teacher as DBTeacher,
    Student as DBStudent,
    Group as DBGroup,
    Schedule as DBSchedule,
    Attendance as DBAttendance,
    TeacherGroup as DBTeacherGroup,
    TeacherSchedule as DBTeacherSchedule,
    Room as DBRoom
)
from database.models import (
    TeacherOwnProfile, GroupWithStudents, StudentInGroup,
    LessonDetail, LessonAttendance, AttendanceBase
)
from auth import get_current_teacher

router = APIRouter(prefix="/teacher", tags=["Teacher"])

def get_teacher_by_user_id(user_id: int, db: Session):
    teacher = db.query(DBTeacher).filter(DBTeacher.user_id == user_id).first()
    if not teacher:
        raise HTTPException(404, "Teacher profile not found")
    return teacher

@router.get("/profile", response_model=TeacherOwnProfile)
def get_own_profile(current_user = Depends(get_current_teacher), db: Session = Depends(get_db)):
    teacher = get_teacher_by_user_id(current_user.id, db)
    groups = [g.group for g in teacher.teacher_groups]
    return TeacherOwnProfile(
        id=teacher.id,
        user=current_user,
        first_name=teacher.first_name,
        last_name=teacher.last_name,
        patronymic_name=teacher.patronymic_name,
        groups=groups
    )

@router.get("/groups", response_model=List[GroupWithStudents])
def get_my_groups(current_user = Depends(get_current_teacher), db: Session = Depends(get_db)):
    teacher = get_teacher_by_user_id(current_user.id, db)
    groups = []
    for tg in teacher.teacher_groups:
        group = tg.group
        students_count = db.query(DBStudent).filter(DBStudent.group_id == group.id).count()
        groups.append(GroupWithStudents(
            group_id=group.id,
            group_name=group.name,
            students_count=students_count
        ))
    return groups

@router.get("/groups/{group_id}/students", response_model=List[StudentInGroup])
def get_group_students(
    group_id: int,
    current_user = Depends(get_current_teacher),
    db: Session = Depends(get_db)
):
    teacher = get_teacher_by_user_id(current_user.id, db)
    link = db.query(DBTeacherGroup).filter(
        DBTeacherGroup.teacher_id == teacher.id,
        DBTeacherGroup.group_id == group_id
    ).first()
    if not link:
        raise HTTPException(403, "You are not assigned to this group")
    students = db.query(DBStudent).filter(DBStudent.group_id == group_id).all()
    return [StudentInGroup.model_validate(s) for s in students]

@router.get("/lessons", response_model=List[LessonDetail])
def get_my_lessons(
    date: Optional[str] = None,
    current_user = Depends(get_current_teacher),
    db: Session = Depends(get_db)
):
    teacher = get_teacher_by_user_id(current_user.id, db)
    query = db.query(DBSchedule).join(DBTeacherSchedule).filter(DBTeacherSchedule.teacher_id == teacher.id)
    if date:
        try:
            target_date = datetime.strptime(date, "%Y-%m-%d").date()
            next_day = target_date + timedelta(days=1)
            query = query.filter(DBSchedule.lesson_date >= target_date, DBSchedule.lesson_date < next_day)
        except:
            pass
    lessons = query.all()
    result = []
    for lesson in lessons:
        groups = [g.group for g in lesson.group_schedules]
        room = lesson.room
        result.append(LessonDetail(
            lesson_id=lesson.id,
            name=lesson.name,
            lesson_number=lesson.lesson_number,
            room=room,
            groups=groups
        ))
    return result

@router.get("/lessons/{lesson_id}/attendance", response_model=List[LessonAttendance])
def get_lesson_attendance(
    lesson_id: int,
    current_user = Depends(get_current_teacher),
    db: Session = Depends(get_db)
):
    teacher = get_teacher_by_user_id(current_user.id, db)
    link = db.query(DBTeacherSchedule).filter(
        DBTeacherSchedule.teacher_id == teacher.id,
        DBTeacherSchedule.lesson_id == lesson_id
    ).first()
    if not link:
        raise HTTPException(403, "You are not assigned to this lesson")
    attendances = db.query(DBAttendance).filter(DBAttendance.lesson_id == lesson_id).all()
    result = []
    for att in attendances:
        student = att.student
        result.append(LessonAttendance(
            student_id=student.id,
            student_name=f"{student.last_name} {student.first_name}",
            status=att.status
        ))
    return result

@router.post("/lessons/{lesson_id}/attendance")
def bulk_update_attendance(
    lesson_id: int,
    updates: List[AttendanceBase],
    current_user = Depends(get_current_teacher),
    db: Session = Depends(get_db)
):
    teacher = get_teacher_by_user_id(current_user.id, db)
    link = db.query(DBTeacherSchedule).filter(
        DBTeacherSchedule.teacher_id == teacher.id,
        DBTeacherSchedule.lesson_id == lesson_id
    ).first()
    if not link:
        raise HTTPException(403, "You are not assigned to this lesson")
    for att in updates:
        db_att = db.query(DBAttendance).filter(
            DBAttendance.student_id == att.student_id,
            DBAttendance.lesson_id == lesson_id
        ).first()
        if db_att:
            db_att.status = att.status
        else:
            db_att = DBAttendance(
                student_id=att.student_id,
                lesson_id=lesson_id,
                status=att.status
            )
            db.add(db_att)
    db.commit()
    return {"updated": len(updates)}