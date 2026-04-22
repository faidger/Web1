from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime, timedelta

from database.db import get_db
from database.db import (
    User as DBUser,
    Teacher as DBTeacher,
    Student as DBStudent,
    Technician as DBTechnician,
    Terminal as DBTerminal,
    Room as DBRoom,
    Group as DBGroup,
    Schedule as DBSchedule,
    TeacherGroup as DBTeacherGroup,
    TechniciansTerminal as DBTechniciansTerminal,
    GroupSchedule as DBGroupSchedule,
    TeacherSchedule as DBTeacherSchedule,
    RoomSchedule as DBRoomSchedule,
    Attendance as DBAttendance
)
from database.models import (
    UserResponse, UserDetailResponse, User,
    TeacherProfile, StudentProfile, TechnicianProfile,
    TerminalResponse, TerminalCreate, TerminalUpdate,
    Room, Group,
    ScheduleCreate, ScheduleUpdate, ScheduleResponse,
    TeacherGroupLink, TechniciansTerminalLink,
    AttendanceResponse
)
from auth import get_current_admin, get_password_hash
from fastapi import status

router = APIRouter(prefix="/admin", tags=["Administration"], dependencies=[Depends(get_current_admin)])

# ---- Управление пользователями ----
@router.get("/users", response_model=List[UserResponse])
def list_users(
    role: Optional[str] = Query(None),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: Session = Depends(get_db)
):
    query = db.query(DBUser)
    if role:
        query = query.filter(DBUser.role == role)
    users = query.offset(skip).limit(limit).all()
    return [UserResponse.model_validate(u) for u in users]

@router.post("/users", response_model=UserResponse)
def create_user(user: User, db: Session = Depends(get_db)):
    existing = db.query(DBUser).filter(DBUser.email == user.email).first()
    if existing:
        raise HTTPException(400, "Email already registered")
    hashed = get_password_hash(user.password)
    db_user = DBUser(email=user.email, password=hashed, role=user.role, is_active=True)
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return UserResponse.model_validate(db_user)

@router.get("/users/{user_id}", response_model=UserDetailResponse)
def get_user_detail(user_id: int, db: Session = Depends(get_db)):
    user = db.query(DBUser).filter(DBUser.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    profile = None
    if user.role == "teacher":
        teacher = db.query(DBTeacher).filter(DBTeacher.user_id == user.id).first()
        if teacher:
            profile = TeacherProfile.model_validate(teacher)
    elif user.role == "student":
        student = db.query(DBStudent).filter(DBStudent.user_id == user.id).first()
        if student:
            profile = StudentProfile.model_validate(student)
    elif user.role == "technician":
        technician = db.query(DBTechnician).filter(DBTechnician.user_id == user.id).first()
        if technician:
            profile = TechnicianProfile.model_validate(technician)
    return UserDetailResponse(user=UserResponse.model_validate(user), profile=profile)

@router.patch("/users/{user_id}", response_model=UserResponse)
def update_user(user_id: int, updates: dict, db: Session = Depends(get_db)):
    user = db.query(DBUser).filter(DBUser.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    if "email" in updates:
        user.email = updates["email"]
    if "password" in updates:
        user.password = get_password_hash(updates["password"])
    if "is_active" in updates:
        user.is_active = updates["is_active"]
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)

@router.delete("/users/{user_id}")
def delete_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(DBUser).filter(DBUser.id == user_id).first()
    if not user:
        raise HTTPException(404, "User not found")
    db.delete(user)
    db.commit()
    return {"status": "deleted"}

# ---- Управление преподавателями ----
@router.get("/teachers", response_model=List[TeacherProfile])
def list_teachers(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    teachers = db.query(DBTeacher).offset(skip).limit(limit).all()
    return [TeacherProfile.model_validate(t) for t in teachers]

@router.post("/teachers", response_model=TeacherProfile)
def create_teacher(teacher: TeacherProfile, db: Session = Depends(get_db)):
    db_teacher = DBTeacher(**teacher.model_dump(exclude_unset=True))
    db.add(db_teacher)
    db.commit()
    db.refresh(db_teacher)
    return TeacherProfile.model_validate(db_teacher)

@router.patch("/teachers/{teacher_id}", response_model=TeacherProfile)
def update_teacher(teacher_id: int, updates: dict, db: Session = Depends(get_db)):
    teacher = db.query(DBTeacher).filter(DBTeacher.id == teacher_id).first()
    if not teacher:
        raise HTTPException(404, "Teacher not found")
    for key, value in updates.items():
        setattr(teacher, key, value)
    db.commit()
    db.refresh(teacher)
    return TeacherProfile.model_validate(teacher)

@router.delete("/teachers/{teacher_id}")
def delete_teacher(teacher_id: int, db: Session = Depends(get_db)):
    teacher = db.query(DBTeacher).filter(DBTeacher.id == teacher_id).first()
    if not teacher:
        raise HTTPException(404, "Teacher not found")
    db.delete(teacher)
    db.commit()
    return {"status": "deleted"}

# ---- Управление студентами ----
@router.get("/students", response_model=List[StudentProfile])
def list_students(group_id: Optional[int] = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    query = db.query(DBStudent)
    if group_id:
        query = query.filter(DBStudent.group_id == group_id)
    students = query.offset(skip).limit(limit).all()
    result = []
    for s in students:
        item = StudentProfile.model_validate(s)
        group = db.query(DBGroup).filter(DBGroup.id == s.group_id).first()
        item.group_name = group.name if group else None
        result.append(item)
    return result

@router.post("/students", response_model=StudentProfile)
def create_student(student: StudentProfile, db: Session = Depends(get_db)):
    db_student = DBStudent(**student.model_dump(exclude_unset=True))
    db.add(db_student)
    db.commit()
    db.refresh(db_student)
    return StudentProfile.model_validate(db_student)

@router.patch("/students/{student_id}", response_model=StudentProfile)
def update_student(student_id: int, updates: dict, db: Session = Depends(get_db)):
    student = db.query(DBStudent).filter(DBStudent.id == student_id).first()
    if not student:
        raise HTTPException(404, "Student not found")
    for key, value in updates.items():
        setattr(student, key, value)
    db.commit()
    db.refresh(student)
    return StudentProfile.model_validate(student)

@router.delete("/students/{student_id}")
def delete_student(student_id: int, db: Session = Depends(get_db)):
    student = db.query(DBStudent).filter(DBStudent.id == student_id).first()
    if not student:
        raise HTTPException(404, "Student not found")
    db.delete(student)
    db.commit()
    return {"status": "deleted"}

# ---- Управление техниками ----
@router.get("/technicians", response_model=List[TechnicianProfile])
def list_technicians(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    techs = db.query(DBTechnician).offset(skip).limit(limit).all()
    return [TechnicianProfile.model_validate(t) for t in techs]

@router.post("/technicians", response_model=TechnicianProfile)
def create_technician(tech: TechnicianProfile, db: Session = Depends(get_db)):
    db_tech = DBTechnician(**tech.model_dump(exclude_unset=True))
    db.add(db_tech)
    db.commit()
    db.refresh(db_tech)
    return TechnicianProfile.model_validate(db_tech)

@router.patch("/technicians/{technician_id}", response_model=TechnicianProfile)
def update_technician(technician_id: int, updates: dict, db: Session = Depends(get_db)):
    tech = db.query(DBTechnician).filter(DBTechnician.id == technician_id).first()
    if not tech:
        raise HTTPException(404, "Technician not found")
    for key, value in updates.items():
        setattr(tech, key, value)
    db.commit()
    db.refresh(tech)
    return TechnicianProfile.model_validate(tech)

@router.delete("/technicians/{technician_id}")
def delete_technician(technician_id: int, db: Session = Depends(get_db)):
    tech = db.query(DBTechnician).filter(DBTechnician.id == technician_id).first()
    if not tech:
        raise HTTPException(404, "Technician not found")
    db.delete(tech)
    db.commit()
    return {"status": "deleted"}

# ---- Управление терминалами ----
@router.get("/terminals", response_model=List[TerminalResponse])
def list_terminals(room_id: Optional[int] = None, skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    query = db.query(DBTerminal)
    if room_id:
        query = query.filter(DBTerminal.room_id == room_id)
    terminals = query.offset(skip).limit(limit).all()
    return [TerminalResponse.model_validate(t) for t in terminals]

@router.post("/terminals", response_model=TerminalResponse)
def create_terminal(terminal: TerminalCreate, db: Session = Depends(get_db)):
    db_term = DBTerminal(**terminal.model_dump())
    db.add(db_term)
    db.commit()
    db.refresh(db_term)
    return TerminalResponse.model_validate(db_term)

@router.patch("/terminals/{terminal_id}", response_model=TerminalResponse)
def update_terminal(terminal_id: int, updates: TerminalUpdate, db: Session = Depends(get_db)):
    term = db.query(DBTerminal).filter(DBTerminal.id == terminal_id).first()
    if not term:
        raise HTTPException(404, "Terminal not found")
    update_data = updates.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        setattr(term, key, value)
    db.commit()
    db.refresh(term)
    return TerminalResponse.model_validate(term)

@router.delete("/terminals/{terminal_id}")
def delete_terminal(terminal_id: int, db: Session = Depends(get_db)):
    term = db.query(DBTerminal).filter(DBTerminal.id == terminal_id).first()
    if not term:
        raise HTTPException(404, "Terminal not found")
    db.delete(term)
    db.commit()
    return {"status": "deleted"}

# ---- Управление аудиториями ----
@router.get("/rooms", response_model=List[Room])
def list_rooms(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    rooms = db.query(DBRoom).offset(skip).limit(limit).all()
    return [Room.model_validate(r) for r in rooms]

@router.post("/rooms", response_model=Room)
def create_room(room: Room, db: Session = Depends(get_db)):
    db_room = DBRoom(name=room.name)
    db.add(db_room)
    db.commit()
    db.refresh(db_room)
    return Room.model_validate(db_room)

@router.patch("/rooms/{room_id}", response_model=Room)
def update_room(room_id: int, updates: dict, db: Session = Depends(get_db)):
    room = db.query(DBRoom).filter(DBRoom.id == room_id).first()
    if not room:
        raise HTTPException(404, "Room not found")
    if "name" in updates:
        room.name = updates["name"]
    db.commit()
    db.refresh(room)
    return Room.model_validate(room)

@router.delete("/rooms/{room_id}")
def delete_room(room_id: int, db: Session = Depends(get_db)):
    room = db.query(DBRoom).filter(DBRoom.id == room_id).first()
    if not room:
        raise HTTPException(404, "Room not found")
    terminals = db.query(DBTerminal).filter(DBTerminal.room_id == room_id).first()
    if terminals:
        raise HTTPException(400, "Room has terminals, cannot delete")
    schedules = db.query(DBSchedule).filter(DBSchedule.room_id == room_id).first()
    if schedules:
        raise HTTPException(400, "Room has schedule, cannot delete")
    db.delete(room)
    db.commit()
    return {"status": "deleted"}

# ---- Управление группами ----
@router.get("/groups", response_model=List[Group])
def list_groups(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    groups = db.query(DBGroup).offset(skip).limit(limit).all()
    return [Group.model_validate(g) for g in groups]

@router.post("/groups", response_model=Group)
def create_group(group: Group, db: Session = Depends(get_db)):
    db_group = DBGroup(name=group.name)
    db.add(db_group)
    db.commit()
    db.refresh(db_group)
    return Group.model_validate(db_group)

@router.patch("/groups/{group_id}", response_model=Group)
def update_group(group_id: int, updates: dict, db: Session = Depends(get_db)):
    group = db.query(DBGroup).filter(DBGroup.id == group_id).first()
    if not group:
        raise HTTPException(404, "Group not found")
    if "name" in updates:
        group.name = updates["name"]
    db.commit()
    db.refresh(group)
    return Group.model_validate(group)

@router.delete("/groups/{group_id}")
def delete_group(group_id: int, db: Session = Depends(get_db)):
    group = db.query(DBGroup).filter(DBGroup.id == group_id).first()
    if not group:
        raise HTTPException(404, "Group not found")
    students = db.query(DBStudent).filter(DBStudent.group_id == group_id).first()
    if students:
        raise HTTPException(400, "Group has students, cannot delete")
    db.delete(group)
    db.commit()
    return {"status": "deleted"}

# ---- Управление расписанием ----
@router.get("/schedule", response_model=List[ScheduleResponse])
def get_schedule(
    date: Optional[str] = None,
    room_id: Optional[int] = None,
    teacher_id: Optional[int] = None,
    group_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    query = db.query(DBSchedule)
    
    if date:
        try:
            target_date = datetime.strptime(date, "%Y-%m-%d").date()
            next_day = target_date + timedelta(days=1)
            query = query.filter(DBSchedule.lesson_date >= target_date, DBSchedule.lesson_date < next_day)
        except:
            pass
    
    if room_id:
        query = query.filter(DBSchedule.room_id == room_id)
    
    if group_id:
        query = query.join(DBGroupSchedule).filter(DBGroupSchedule.group_id == group_id)
    
    if teacher_id:
        query = query.join(DBTeacherSchedule).filter(DBTeacherSchedule.teacher_id == teacher_id)
    
    lessons = query.all()
    result = []
    for lesson in lessons:
        groups = [g.group for g in lesson.group_schedules]
        teachers = [t.teacher for t in lesson.teacher_schedules]
        result.append(ScheduleResponse(
            id=lesson.id,
            name=lesson.name,
            lesson_date=lesson.lesson_date,
            lesson_number=lesson.lesson_number,
            room_id=lesson.room_id,
            room=lesson.room,
            groups=groups,
            teachers=teachers
        ))
    return result

@router.post("/schedule", response_model=ScheduleResponse)
def create_schedule(schedule: ScheduleCreate, db: Session = Depends(get_db)):
    db_sched = DBSchedule(
        name=schedule.name,
        lesson_date=schedule.lesson_date,
        lesson_number=schedule.lesson_number,
        room_id=schedule.room_id
    )
    db.add(db_sched)
    db.commit()
    db.refresh(db_sched)
    
    for gid in schedule.group_ids:
        db.add(DBGroupSchedule(group_id=gid, lesson_id=db_sched.id))
    for tid in schedule.teacher_ids:
        db.add(DBTeacherSchedule(teacher_id=tid, lesson_id=db_sched.id))
    db.commit()
    
    return ScheduleResponse(
        id=db_sched.id,
        name=db_sched.name,
        lesson_date=db_sched.lesson_date,
        lesson_number=db_sched.lesson_number,
        room_id=db_sched.room_id,
        room=db_sched.room,
        groups=[g.group for g in db_sched.group_schedules],
        teachers=[t.teacher for t in db_sched.teacher_schedules]
    )

@router.patch("/schedule/{lesson_id}", response_model=ScheduleResponse)
def update_schedule(lesson_id: int, updates: ScheduleUpdate, db: Session = Depends(get_db)):
    lesson = db.query(DBSchedule).filter(DBSchedule.id == lesson_id).first()
    if not lesson:
        raise HTTPException(404, "Schedule not found")
    update_data = updates.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        if key not in ["group_ids", "teacher_ids"]:
            setattr(lesson, key, value)
    if updates.group_ids is not None:
        db.query(DBGroupSchedule).filter(DBGroupSchedule.lesson_id == lesson_id).delete()
        for gid in updates.group_ids:
            db.add(DBGroupSchedule(group_id=gid, lesson_id=lesson_id))
    if updates.teacher_ids is not None:
        db.query(DBTeacherSchedule).filter(DBTeacherSchedule.lesson_id == lesson_id).delete()
        for tid in updates.teacher_ids:
            db.add(DBTeacherSchedule(teacher_id=tid, lesson_id=lesson_id))
    db.commit()
    db.refresh(lesson)
    groups = [g.group for g in lesson.group_schedules]
    teachers = [t.teacher for t in lesson.teacher_schedules]
    return ScheduleResponse(
        id=lesson.id,
        name=lesson.name,
        lesson_date=lesson.lesson_date,
        lesson_number=lesson.lesson_number,
        room_id=lesson.room_id,
        room=lesson.room,
        groups=groups,
        teachers=teachers
    )

@router.delete("/schedule/{lesson_id}")
def delete_schedule(lesson_id: int, db: Session = Depends(get_db)):
    # Сначала удаляем все связанные записи
    db.query(DBGroupSchedule).filter(DBGroupSchedule.lesson_id == lesson_id).delete()
    db.query(DBTeacherSchedule).filter(DBTeacherSchedule.lesson_id == lesson_id).delete()
    db.query(DBAttendance).filter(DBAttendance.lesson_id == lesson_id).delete()
    db.query(DBRoomSchedule).filter(DBRoomSchedule.lesson_id == lesson_id).delete()
    
    # Теперь удаляем само занятие
    lesson = db.query(DBSchedule).filter(DBSchedule.id == lesson_id).first()
    if not lesson:
        raise HTTPException(404, "Schedule not found")
    db.delete(lesson)
    db.commit()
    return {"status": "deleted"}

# ---- Привязка техников к терминалам ----
@router.get("/technician-terminals", response_model=List[TechniciansTerminalLink])
def list_technician_terminals(
    technician_id: Optional[int] = None,
    terminal_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    query = db.query(DBTechniciansTerminal)
    if technician_id:
        query = query.filter(DBTechniciansTerminal.technician_id == technician_id)
    if terminal_id:
        query = query.filter(DBTechniciansTerminal.terminal_id == terminal_id)
    links = query.all()
    return [TechniciansTerminalLink.model_validate(l) for l in links]

@router.post("/technician-terminals", response_model=TechniciansTerminalLink)
def create_technician_terminal_link(link: TechniciansTerminalLink, db: Session = Depends(get_db)):
    db_link = DBTechniciansTerminal(**link.model_dump())
    db.add(db_link)
    db.commit()
    db.refresh(db_link)
    return TechniciansTerminalLink.model_validate(db_link)

@router.delete("/technician-terminals/{link_id}")
def delete_technician_terminal_link(link_id: int, db: Session = Depends(get_db)):
    link = db.query(DBTechniciansTerminal).filter(DBTechniciansTerminal.id == link_id).first()
    if not link:
        raise HTTPException(404, "Link not found")
    db.delete(link)
    db.commit()
    return {"status": "deleted"}

# ---- Привязка преподавателей к группам ----
@router.get("/teacher-groups", response_model=List[TeacherGroupLink])
def list_teacher_groups(
    teacher_id: Optional[int] = None,
    group_id: Optional[int] = None,
    db: Session = Depends(get_db)
):
    query = db.query(DBTeacherGroup)
    if teacher_id:
        query = query.filter(DBTeacherGroup.teacher_id == teacher_id)
    if group_id:
        query = query.filter(DBTeacherGroup.group_id == group_id)
    links = query.all()
    return [TeacherGroupLink.model_validate(l) for l in links]

@router.post("/teacher-groups", response_model=TeacherGroupLink)
def create_teacher_group_link(link: TeacherGroupLink, db: Session = Depends(get_db)):
    db_link = DBTeacherGroup(**link.model_dump())
    db.add(db_link)
    db.commit()
    db.refresh(db_link)
    return TeacherGroupLink.model_validate(db_link)

@router.delete("/teacher-groups/{link_id}")
def delete_teacher_group_link(link_id: int, db: Session = Depends(get_db)):
    link = db.query(DBTeacherGroup).filter(DBTeacherGroup.id == link_id).first()
    if not link:
        raise HTTPException(404, "Link not found")
    db.delete(link)
    db.commit()
    return {"status": "deleted"}