from database.db import SessionLocal, engine, Base
from database.db import User, Teacher, Student, Group, Room, Schedule
from auth import get_password_hash
from datetime import datetime, timedelta

# Создаём таблицы (если ещё не созданы)
Base.metadata.create_all(bind=engine)

db = SessionLocal()

# 1. Создаём администратора
admin = User(
    email="admin@example.com",
    password=get_password_hash("admin123"),
    role="admin",
    is_active=True
)
db.add(admin)

# 2. Создаём группы
groups = [
    Group(name="ИС-31"),
    Group(name="ИС-32"),
    Group(name="ИВТ-41"),
]
for g in groups:
    db.add(g)

# 3. Создаём аудитории
rooms = [
    Room(name="305"),
    Room(name="401"),
    Room(name="210"),
]
for r in rooms:
    db.add(r)

# 4. Создаём преподавателя
teacher_user = User(
    email="ivanov@example.com",
    password=get_password_hash("teacher123"),
    role="teacher",
    is_active=True
)
db.add(teacher_user)
db.flush()

teacher = Teacher(
    user_id=teacher_user.id,
    first_name="Иван",
    last_name="Иванов",
    patronymic_name="Иванович"
)
db.add(teacher)

# 5. Создаём студентов
student_user1 = User(
    email="petrov@example.com",
    password=get_password_hash("student123"),
    role="student",
    is_active=True
)
db.add(student_user1)
db.flush()

student1 = Student(
    user_id=student_user1.id,
    first_name="Алексей",
    last_name="Петров",
    group_id=1,  # ИС-31
    biometry="dummy_biometry_1"
)
db.add(student1)

student_user2 = User(
    email="smirnova@example.com",
    password=get_password_hash("student123"),
    role="student",
    is_active=True
)
db.add(student_user2)
db.flush()

student2 = Student(
    user_id=student_user2.id,
    first_name="Елена",
    last_name="Смирнова",
    group_id=2,  # ИС-32
    biometry="dummy_biometry_2"
)
db.add(student2)

# Сохраняем
db.commit()
db.close()

print("✅ Тестовые данные успешно добавлены!")
print("👤 Админ: admin@example.com / admin123")
print("👨‍🏫 Преподаватель: ivanov@example.com / teacher123")
print("👨‍🎓 Студенты: petrov@example.com / student123, smirnova@example.com / student123")
