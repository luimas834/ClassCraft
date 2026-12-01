# ER diagram

The tables of ClassCraft and how they point at each other. The full plan is `ROADMAP.md` Part 4.2;
this file grows one migration at a time, so it always shows what the database really holds today.

**Built so far:** migration `0001_accounts` (IT-08) and `0002_resources` (IT-13).

```mermaid
erDiagram
    users ||--o{ audit_log : "acted"
    users |o--|| teachers : "is the account of"
    users ||--o| app_settings : "last changed"
    room_groups ||--o{ rooms : "holds interchangeable"

    users {
        int id PK
        text email UK "lower case"
        text full_name "2 to 100 characters"
        text role "committee or teacher"
        int teacher_id FK "unique, null for committee"
        text password_hash "argon2, never the password"
        bool must_change_password "true for a new account"
        bool is_active
        timestamptz last_login_at
        int created_by FK "the committee member who made it"
        timestamptz created_at
    }

    app_settings {
        int id PK "always 1"
        text institution_name
        text department_name
        text semester_name
        text week_a_label
        text week_b_label
        bool availability_window_open
        date availability_deadline
        timestamptz updated_at
        int updated_by FK
    }

    audit_log {
        bigint id PK
        int user_id FK "null when the system acted"
        text action "for example user.created"
        text entity_type
        int entity_id
        text summary "one readable sentence"
        jsonb detail
        timestamptz created_at "index, newest first"
    }

    teachers {
        int id PK
        text code UK "1 to 8 characters, upper case"
        text name
        text tag "short label such as PT"
        bool is_external "part-time or another department"
        bool is_placeholder "name not known yet"
        text email
        bool is_active
        timestamptz availability_submitted_at
        int availability_submitted_by FK
    }

    room_groups {
        int id PK
        text name UK
        text kind "classroom, lab or other"
    }

    rooms {
        int id PK
        text name UK
        text kind "classroom, lab or other"
        int room_group_id FK "null means a fixed room"
        int capacity "greater than 0"
        bool is_active
    }
```

## Notes on the rules the database enforces by itself

- **One settings row.** `app_settings` has `CHECK (id = 1)`, so a second row is impossible.
- **A teacher account needs a teacher.** `CHECK (role <> 'teacher' OR teacher_id IS NOT NULL)`.
- **One account per teacher.** `users.teacher_id` is unique.
- **A room matches its group.** Checked by the API, because the rule compares two tables.
- **Enumerations are text with a CHECK**, not PostgreSQL enum types: easier to change later.

## Still to come

| Migration | Iteration | Tables |
|---|---|---|
| `0003_classes_grid` | IT-14 | days, periods, classes, divisions, groups, courses |
| `0004_lessons` | IT-18 | lessons, lesson_teachers, lesson_audiences, cards, time_off |
| `0005_routines` | IT-19 | constraint_settings, routine_versions, placements, generation_jobs |
