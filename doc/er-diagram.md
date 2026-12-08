# ER diagram

The tables of ClassCraft and how they point at each other. The full plan is `ROADMAP.md` Part 4.2;
this file grows one migration at a time, so it always shows what the database really holds today.

**Built so far:** every migration the project has — `0001_accounts` (IT-08), `0002_resources`
(IT-13), `0003_classes_grid` (IT-14), `0004_lessons` (IT-18) and `fd4278466d43_routines` (IT-19).
That is the whole database as it stands; nothing in Part 4.2 is still to come.

```mermaid
erDiagram
    users ||--o{ audit_log : "acted"
    users |o--|| teachers : "is the account of"
    users ||--o| app_settings : "last changed"
    room_groups ||--o{ rooms : "holds interchangeable"
    classes ||--o{ divisions : "is split by"
    divisions ||--o{ groups : "is made of"

    courses ||--o{ lessons : "is taught as"
    lessons ||--o{ lesson_teachers : "is taught by"
    teachers ||--o{ lesson_teachers : "teaches"
    lessons ||--o{ lesson_audiences : "is taught to"
    classes ||--o{ lesson_audiences : "attends"
    groups ||--o{ lesson_audiences : "attends"
    lessons ||--o{ cards : "meets this many times"
    room_groups ||--o{ lessons : "may be held in any of"
    rooms ||--o{ lessons : "is the exact room of"

    teachers ||--o{ time_off : "is unavailable"
    rooms ||--o{ time_off : "is reserved"
    classes ||--o{ time_off : "is blocked"
    days ||--o{ time_off : "on"
    periods ||--o{ time_off : "in"

    routine_versions ||--o{ placements : "places"
    cards ||--o{ placements : "sits in"
    days ||--o{ placements : "on"
    periods ||--o{ placements : "in"
    rooms ||--o{ placements : "holds"
    routine_versions |o--o{ routine_versions : "was copied from"
    generation_jobs |o--o| routine_versions : "produced"
    users ||--o{ generation_jobs : "asked for"
    users ||--o{ routine_versions : "made"
    users ||--o{ constraint_settings : "last changed"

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

    lessons {
        int id PK
        int course_id FK
        smallint length_periods "1 to 3 periods in one sitting"
        smallint per_week "1 to 10 meetings a week"
        text week_pattern "all, A or B"
        text room_mode "none, group or fixed"
        int room_group_id FK "set when room_mode is group"
        int fixed_room_id FK "set when room_mode is fixed"
        bool allow_same_day "lets two meetings share a day"
        text note "up to 300 characters"
        text needs_confirmation "why the import was unsure"
        timestamptz created_at
        timestamptz updated_at
    }

    lesson_teachers {
        int lesson_id PK_FK "cascades on delete"
        int teacher_id PK_FK "two teachers means both must be free"
    }

    lesson_audiences {
        int id PK
        int lesson_id FK "cascades on delete"
        int class_id FK
        int group_id FK "null means the whole class"
    }

    cards {
        int id PK
        int lesson_id FK "cascades on delete"
        smallint ordinal "1 to 10, which meeting of the week"
        int fixed_day_id FK "set together with the period"
        int fixed_period_id FK "a slot the solver may not change"
        text fixed_reason "external or committee"
    }

    time_off {
        int id PK
        int teacher_id FK "exactly one of the three is set"
        int room_id FK
        int class_id FK
        int day_id FK
        int period_id FK
        text status "unavailable or preferred"
        text reason "up to 100 characters"
    }

    constraint_settings {
        text code PK "H8, H9, H10, H12, S1 to S4"
        text kind "hard or soft"
        bool enabled
        smallint weight "0 to 10, soft rules only"
        jsonb params "for example max_consecutive"
        timestamptz updated_at
        int updated_by FK
    }

    routine_versions {
        int id PK
        int number UK "from a sequence, so v1 stays v1"
        text name
        text status "draft, published or archived"
        text source "generated, manual, repair or import"
        int parent_id FK "the version this was copied from"
        int job_id FK "the run that produced it"
        int revision "rises on every edit, to catch two editors"
        int score "weighted preference penalty, lower is better"
        json score_detail "the penalty and weight of each preference"
        json snapshot "frozen on publish, what the public page reads"
        text note
        int created_by FK
        int published_by FK
        timestamptz created_at
        timestamptz updated_at
        timestamptz published_at
    }

    placements {
        int id PK
        int version_id FK "cascades on delete"
        int card_id FK "cascades on delete"
        int day_id FK
        int period_id FK
        int room_id FK "null for a lesson needing no room"
        bool is_locked "the next generation leaves it alone"
    }

    generation_jobs {
        int id PK
        text kind "generate, explain or repair"
        text status "queued, running, finished, failed or cancelled"
        text outcome "optimal, feasible, infeasible or no_solution"
        int time_limit_seconds "10 to 600"
        int base_version_id FK "the draft whose locks are kept"
        int result_version_id FK "the routine it produced"
        jsonb params "including use_preferences"
        jsonb progress "the phase and the score, while it runs"
        json explanation "why no routine exists"
        json repair_summary "what a repair moved"
        text stop_mode "keep or discard"
        text error
        int requested_by FK
        timestamptz created_at
        timestamptz started_at
        timestamptz finished_at
        timestamptz heartbeat_at "proves the worker is still alive"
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
- **A room need is one of three things.** `lessons` has `CHECK`s tying `room_mode` to its columns:
  `group` requires `room_group_id` and forbids `fixed_room_id`, `fixed` the other way round, and
  `none` forbids both. So a lesson can never say two different things about where it is held.
- **A fixed slot is a day and a period together.** `cards` has a `CHECK` that either both
  `fixed_day_id` and `fixed_period_id` are set or neither is, because half a slot means nothing.
- **A card is one meeting of its lesson.** Unique (lesson_id, ordinal).
- **Time off belongs to exactly one owner.** A `CHECK` counts the three foreign keys and demands
  that exactly one is filled in, so no row is about a teacher and a room at once. Three partial
  unique indexes, one per owner kind, then stop the same owner having two rows for one slot.
- **One audience per lesson.** Unique (lesson_id, class_id, group_id), so a class cannot be listed
  twice for the same lesson.
- **One published routine.** A partial unique index allows only one row with `status = 'published'`.
- **One job at a time.** A partial unique index allows only one row with status `queued` or
  `running`, so two generations can never fight over the worker.
- **Version numbers come from a sequence**, not from counting the rows, so deleting v2 never makes
  a second v3.
- **A placement is one card in one version.** Unique (version_id, card_id).

## Nothing still to come

Every table of Part 4.2 exists. Later iterations add columns and rows rather than tables: the
explanation and repair fields on `generation_jobs` are already here and are filled in by IT-51 and
IT-61.
