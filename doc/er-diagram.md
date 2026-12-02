# ER diagram

The tables of ClassCraft and how they point at each other. The full plan is `ROADMAP.md` Part 4.2;
this file grows one migration at a time, so it always shows what the database really holds today.

**Built so far:** migration `0001_accounts` (IT-08), `0002_resources` (IT-13) and
`0003_classes_grid` (IT-14).

```mermaid
erDiagram
    users ||--o{ audit_log : "acted"
    users |o--|| teachers : "is the account of"
    users ||--o| app_settings : "last changed"
    room_groups ||--o{ rooms : "holds interchangeable"
    classes ||--o{ divisions : "is split by"
    divisions ||--o{ groups : "is made of"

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

    days {
        int id PK
        text name UK "2 to 20 characters"
        text short_name "2 to 4 characters, such as Mon"
        smallint sort_order UK "1 is the first column"
        bool is_active "an off day holds no lessons"
    }

    periods {
        int id PK
        smallint number UK "1 to 12, in clock order"
        time start_time
        time end_time "after start_time"
        bool starts_block "a lesson of 2 or 3 periods may begin here"
        bool break_after "lunch follows; no lesson runs across it"
    }

    classes {
        int id PK
        text code UK "1 to 20 characters, such as CSE1-S1"
        text name
        text kind "regular, service or project"
        int size "1 to 500 students"
        int sort_order
    }

    divisions {
        int id PK
        int class_id FK "cascades on delete"
        text name "optional, such as Lab groups"
        int sort_order
    }

    groups {
        int id PK
        int division_id FK "cascades on delete"
        text name "unique inside its division"
        int size "1 to 500 students"
    }

    courses {
        int id PK
        text code UK "1 to 30 characters, such as CSE 4105"
        text title "up to 120 characters"
        text kind "theory, lab or other"
        smallint colour "0 to 11, null means worked out from the code"
    }
```

## Notes on the rules the database enforces by itself

- **One settings row.** `app_settings` has `CHECK (id = 1)`, so a second row is impossible.
- **A teacher account needs a teacher.** `CHECK (role <> 'teacher' OR teacher_id IS NOT NULL)`.
- **One account per teacher.** `users.teacher_id` is unique.
- **A room matches its group.** Checked by the API, because the rule compares two tables.
- **A group name is unique inside its division.** Unique (division_id, name). The API also
  refuses two groups with the same name anywhere in one class, because a lesson names one group.
- **A division belongs to its class.** Removing a class removes its divisions and their groups,
  because both foreign keys cascade.
- **The day order and the period numbers are unique, but deferrable.** The two endpoints that
  rewrite the grid renumber the whole list in one pass, so PostgreSQL checks these rules once,
  at the end of the transaction, instead of after every row.
- **Enumerations are text with a CHECK**, not PostgreSQL enum types: easier to change later.

## Still to come

| Migration | Iteration | Tables |
|---|---|---|
| `0004_lessons` | IT-18 | lessons, lesson_teachers, lesson_audiences, cards, time_off |
| `0005_routines` | IT-19 | constraint_settings, routine_versions, placements, generation_jobs |
