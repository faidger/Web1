# OPD_API
бубубу бебебе
# Описание REST API эндпоинтов

## Общие эндпоинты (аутентификация)

| Метод | Путь | Описание | Тело запроса | Ответ | Доступ |
|-------|------|----------|--------------|-------|--------|
| POST | `/auth/login` | Вход пользователя (администратор, техник, преподаватель, студент). Возвращает JWT-токен. | `{ "email": "str", "password": "str" }` | `{ "access_token": "str", "token_type": "bearer", "role": "str", "user_id": int }` | Все |
| POST | `/auth/terminal/login` | Аутентификация терминала по его `terminal_key`. Возвращает JWT с ролью `terminal`. | `{ "terminal_id": int, "secret_key": "str" }` | `{ "access_token": "str", "token_type": "bearer", "terminal_id": int }` | Терминалы |
| POST | `/auth/refresh` | Обновление токена доступа по refresh-токену (если реализовано). | `{ "refresh_token": "str" }` | `{ "access_token": "str" }` | Все (опционально) |

Пользователи (администратор, техник, преподаватель, студент) входят через веб-интерфейс -> получают JWT -> используют API согласно своей роли.

Терминалы аутентифицируются по уникальному ключу -> получают JWT -> используют эндпоинты для идентификации студентов и отметки посещаемости.

## Эндпоинты для администратора

**Базовый путь:** `/admin`

### Управление пользователями (User)

| Метод | Путь | Описание | Тело запроса / Параметры | Ответ |
|-------|------|----------|--------------------------|-------|
| GET | `/users` | Получить список всех пользователей с пагинацией и фильтрацией по роли. | `?role=str&skip=int&limit=int` | `[ { "id": int, "email": str, "role": str, "is_active": bool, "profile": {...} } ]` |
| POST | `/users` | Создать нового пользователя (базовая учётная запись). | `{ "email": str, "password": str, "role": str }` | `{ "id": int, "email": str, "role": str }` |
| GET | `/users/{user_id}` | Получить детальную информацию о пользователе с профилем. | Path: `user_id` | `{ "user": {...}, "profile": {...} }` |
| PATCH | `/users/{user_id}` | Обновить данные пользователя (email, пароль, активность). | `{ "email"?: str, "password"?: str, "is_active"?: bool }` | Обновлённый объект User |
| DELETE | `/users/{user_id}` | Удалить пользователя (мягкое удаление или полное). | Path: `user_id` | `{ "status": "deleted" }` |

### Управление преподавателями (Teacher)

| Метод | Путь | Описание | Тело запроса / Параметры | Ответ |
|-------|------|----------|--------------------------|-------|
| GET | `/teachers` | Список всех преподавателей с пагинацией. | `?skip=int&limit=int` | `[ { "id": int, "user_id": int, "first_name": str, ... } ]` |
| POST | `/teachers` | Создать профиль преподавателя (привязка к существующему User). | `{ "user_id": int, "first_name": str, "last_name": str, "patronymic_name"?: str }` | Объект Teacher |
| PATCH | `/teachers/{teacher_id}` | Обновить данные преподавателя. | Частичные поля Teacher | Обновлённый Teacher |
| DELETE | `/teachers/{teacher_id}` | Удалить профиль преподавателя (каскадно). | Path: `teacher_id` | `{ "status": "deleted" }` |

### Управление студентами (Student)

| Метод | Путь | Описание | Тело запроса / Параметры | Ответ |
|-------|------|----------|--------------------------|-------|
| GET | `/students` | Список студентов с возможностью фильтрации по группе. | `?group_id=int&skip=int&limit=int` | `[ { "id": int, "user_id": int, "first_name": str, ..., "group": {...} } ]` |
| POST | `/students` | Создать профиль студента. | `{ "user_id": int, "first_name": str, "last_name": str, "group_id": int, "biometry": str }` | Объект Student |
| PATCH | `/students/{student_id}` | Обновить данные студента. | Частичные поля Student | Обновлённый Student |
| DELETE | `/students/{student_id}` | Удалить профиль студента. | Path: `student_id` | `{ "status": "deleted" }` |

### Управление техниками (Technician)

| Метод | Путь | Описание | Тело запроса / Параметры | Ответ |
|-------|------|----------|--------------------------|-------|
| GET | `/technicians` | Список техников. | `?skip=int&limit=int` | `[ { ... } ]` |
| POST | `/technicians` | Создать профиль техника. | `{ "user_id": int, "first_name": str, "last_name": str, "patronymic_name"?: str }` | Объект Technician |
| PATCH | `/technicians/{technician_id}` | Обновить техника. | Частичные поля Technician | Обновлённый Technician |
| DELETE | `/technicians/{technician_id}` | Удалить профиль техника. | Path: `technician_id` | `{ "status": "deleted" }` |

### Управление терминалами (Terminal)

| Метод | Путь | Описание | Тело запроса / Параметры | Ответ |
|-------|------|----------|--------------------------|-------|
| GET | `/terminals` | Список всех терминалов. | `?room_id=int&skip=int&limit=int` | `[ { "id": int, "name": str, "room": {...}, "ip_address": str } ]` |
| POST | `/terminals` | Добавить новый терминал. | `{ "name": str, "room_id": int, "ip_address": str, "secret_key": str }` | Объект Terminal (без secret_key) |
| PATCH | `/terminals/{terminal_id}` | Обновить данные терминала. | `{ "name"?: str, "room_id"?: int, "ip_address"?: str, "secret_key"?: str }` | Обновлённый Terminal |
| DELETE | `/terminals/{terminal_id}` | Удалить терминал. | Path: `terminal_id` | `{ "status": "deleted" }` |

### Управление аудиториями (Room)

| Метод | Путь | Описание | Тело запроса / Параметры | Ответ |
|-------|------|----------|--------------------------|-------|
| GET | `/rooms` | Список аудиторий. | `?skip=int&limit=int` | `[ { "id": int, "name": str } ]` |
| POST | `/rooms` | Создать аудиторию. | `{ "name": str }` | Объект Room |
| PATCH | `/rooms/{room_id}` | Изменить аудиторию. | `{ "name"?: str }` | Обновлённый Room |
| DELETE | `/rooms/{room_id}` | Удалить аудиторию (проверить наличие терминалов/расписания). | Path: `room_id` | `{ "status": "deleted" }` |

### Управление группами (Group)

| Метод | Путь | Описание | Тело запроса / Параметры | Ответ |
|-------|------|----------|--------------------------|-------|
| GET | `/groups` | Список групп. | `?skip=int&limit=int` | `[ { "id": int, "name": str } ]` |
| POST | `/groups` | Создать группу. | `{ "name": str }` | Объект Group |
| PATCH | `/groups/{group_id}` | Изменить название группы. | `{ "name"?: str }` | Обновлённый Group |
| DELETE | `/groups/{group_id}` | Удалить группу (осторожно с foreign key). | Path: `group_id` | `{ "status": "deleted" }` |

### Управление расписанием (Schedule)

| Метод | Путь | Описание | Тело запроса / Параметры | Ответ |
|-------|------|----------|--------------------------|-------|
| GET | `/schedule` | Получить расписание с фильтрацией по дате, аудитории, преподавателю, группе. | `?date=YYYY-MM-DD&room_id=int&teacher_id=int&group_id=int` | `[ { ... } ]` |
| POST | `/schedule` | Создать занятие в расписании. | `{ "name": str, "lesson_date": datetime, "lesson_number": int, "room_id": int, "group_ids": [int], "teacher_ids": [int] }` | Объект Schedule с заполненными связями |
| PATCH | `/schedule/{lesson_id}` | Изменить занятие. | Частичные поля Schedule и списки групп/преподавателей | Обновлённое занятие |
| DELETE | `/schedule/{lesson_id}` | Удалить занятие. | Path: `lesson_id` | `{ "status": "deleted" }` |

### Привязка техников к терминалам (TechniciansTerminal)

| Метод | Путь | Описание | Тело запроса / Параметры | Ответ |
|-------|------|----------|--------------------------|-------|
| GET | `/technician-terminals` | Получить список всех связок техник-терминал. | `?technician_id=int&terminal_id=int` | `[ { "id": int, "technician_id": int, "terminal_id": int } ]` |
| POST | `/technician-terminals` | Назначить терминал технику. | `{ "technician_id": int, "terminal_id": int }` | Объект TechniciansTerminal |
| DELETE | `/technician-terminals/{link_id}` | Удалить связь техник-терминал. | Path: `link_id` | `{ "status": "deleted" }` |

### Привязка преподавателей к группам (TeacherGroup)

| Метод | Путь | Описание | Тело запроса / Параметры | Ответ |
|-------|------|----------|--------------------------|-------|
| GET | `/teacher-groups` | Список связей преподаватель-группа. | `?teacher_id=int&group_id=int` | `[ { ... } ]` |
| POST | `/teacher-groups` | Назначить преподавателя на группу. | `{ "teacher_id": int, "group_id": int }` | Объект TeacherGroup |
| DELETE | `/teacher-groups/{link_id}` | Удалить связь. | Path: `link_id` | `{ "status": "deleted" }` |

## Эндпоинты для техника

**Базовый путь:** `/technician`

| Метод | Путь | Описание | Тело запроса / Параметры | Ответ |
|-------|------|----------|--------------------------|-------|
| GET | `/terminals` | Получить список терминалов, назначенных текущему технику. | `?skip=int&limit=int` | `[ { "id": int, "name": str, "room": {...}, "ip_address": str, "status": str } ]` |
| GET | `/terminals/{terminal_id}` | Получить детальную информацию об одном из своих терминалов (включая статус соединения). | Path: `terminal_id` | `{ "terminal": {...}, "status": "online"/"offline", "last_seen": datetime }` |
| POST | `/terminals/{terminal_id}/reboot` | Отправить команду на перезагрузку терминала (если терминал поддерживает управление по сети). | Path: `terminal_id` | `{ "status": "reboot command sent" }` |
| POST | `/terminals/{terminal_id}/sync` | Инициировать синхронизацию данных (например, обновить локальное расписание на терминале). | Path: `terminal_id` | `{ "status": "sync started" }` |
| GET | `/terminals/{terminal_id}/logs` | Получить последние логи с терминала (если логи хранятся на сервере). | `?limit=int` | `[ { "timestamp": datetime, "level": str, "message": str } ]` |
| POST | `/terminals/{terminal_id}/config` | Обновить конфигурацию терминала (например, параметры сети, громкость). | `{ "config": {...} }` | `{ "status": "config updated" }` |

## Эндпоинты для преподавателя

**Базовый путь:** `/teacher`

| Метод | Путь | Описание | Тело запроса / Параметры | Ответ |
|-------|------|----------|--------------------------|-------|
| GET | `/profile` | Получить свой профиль преподавателя. | - | `{ "id": int, "user": {...}, "first_name": str, ... }` |
| GET | `/groups` | Получить список групп, которые ведёт преподаватель. | - | `[ { "group_id": int, "group_name": str, "students_count": int } ]` |
| GET | `/groups/{group_id}/students` | Получить список студентов в конкретной группе (только если преподаватель привязан к этой группе). | Path: `group_id`<br>`?search=str` (поиск по фамилии/имени) | `[ { "id": int, "first_name": str, "last_name": str, "biometry": str, "user_id": int } ]` |
| GET | `/students` | Поиск студентов по всем своим группам (по имени, фамилии). | `?search=str` | `[ { ... студент + название группы } ]` |
| GET | `/students/{student_id}/attendance` | Получить посещаемость конкретного студента за период (только если студент из группы преподавателя). | Path: `student_id`<br>`?from=YYYY-MM-DD&to=YYYY-MM-DD` | `[ { "lesson_id": int, "lesson_name": str, "date": date, "status": str } ]` |
| GET | `/lessons` | Получить список своих занятий (расписание) с фильтрацией по дате. | `?date=YYYY-MM-DD` | `[ { "lesson_id": int, "name": str, "lesson_number": int, "room": {...}, "groups": [...] } ]` |
| GET | `/lessons/{lesson_id}/attendance` | Получить посещаемость всех студентов на конкретном занятии. | Path: `lesson_id` | `[ { "student_id": int, "student_name": str, "status": str } ]` |
| POST | `/lessons/{lesson_id}/attendance` | Массово отметить посещаемость (или изменить статусы) студентов на занятии. | `{ "attendances": [ { "student_id": int, "status": "present"/"absent"/"late" } ] }` | `{ "updated": int }` |

## Эндпоинты для студента

**Базовый путь:** `/student`

| Метод | Путь | Описание | Тело запроса / Параметры | Ответ |
|-------|------|----------|--------------------------|-------|
| GET | `/profile` | Получить свой профиль студента (включая группу). | - | `{ "id": int, "first_name": str, "last_name": str, "group": {...}, "user": {...} }` |
| GET | `/attendance` | Получить свою посещаемость за период. | `?from=YYYY-MM-DD&to=YYYY-MM-DD` | `[ { "lesson_id": int, "lesson_name": str, "date": date, "status": str } ]` |
| GET | `/schedule` | Получить своё расписание на указанную дату или период. | `?date=YYYY-MM-DD&week=bool` | `[ { "lesson_id": int, "name": str, "lesson_number": int, "room": {...}, "teacher": [...] } ]` |

## Эндпоинты для терминала

**Базовый путь:** `/terminal`

| Метод | Путь | Описание | Тело запроса | Ответ |
|-------|------|----------|--------------|-------|
| POST | `/identify` | Идентификация студента по биометрическому шаблону. Возвращает информацию о студенте, если найден. | `{ "biometry_data": "str" }` (закодированный шаблон) | `{ "student_id": int, "first_name": str, "last_name": str, "group_name": str, "group_id": int }` или `{ "error": "not found" }` |
| POST | `/attendance` | Зафиксировать посещение студентом занятия. Ожидается, что терминал знает текущее занятие (по расписанию) или передаёт lesson_id. | `{ "student_id": int, "lesson_id"?: int, "status": "present"/"late", "timestamp": datetime }` | `{ "status": "recorded", "attendance_id": int }` |
| GET | `/current-lesson` | Получить информацию о текущем занятии в аудитории, где установлен терминал (на основе текущего времени и room_id терминала). | - | `{ "lesson_id": int, "name": str, "lesson_number": int, "start_time": datetime, "end_time": datetime, "teacher": [...], "groups": [...] }` или `null` |
| GET | `/schedule` | Получить расписание для своей аудитории на указанную дату. | `?date=YYYY-MM-DD` | `[ { "lesson_id": int, "name": str, "lesson_number": int, "start_time": datetime, "end_time": datetime } ]` |
| POST | `/heartbeat` | Отправить heartbeat для мониторинга состояния терминала. | `{ "status": "str", "info": {...} }` | `{ "ack": true }` |
