# Todo Application --- Phase 2: Database Integration

**Status:** Completed\
**Project:** Todo Application\
**Phase:** 2 --- Database Integration\
**Last documented:** 18 November 2026

> This document records the database infrastructure, data-model
> decisions, implementation, migration, verification, and Git completion
> reported during Phase 2. It follows the organization and project
> decisions documented in `phase1.md`.

------------------------------------------------------------------------

## 1. Project Context

The Todo application is being developed incrementally, backend first,
with an MVP-first approach. Phase 1 established the FastAPI backend
foundation, development environment, API router, health endpoint, and
initial tests.

Phase 2 implemented the database foundation planned at the end of
Phase 1. It connected the backend to MySQL, defined the initial
SQLAlchemy models, configured Alembic, and created the initial database
migration.

### Technology decisions carried forward

  -----------------------------------------------------------------------
  Area                                Decision
  ----------------------------------- -----------------------------------
  Backend framework                   FastAPI

  Backend language                    Python

  Frontend                            Vanilla JavaScript, HTML, and CSS

  Authentication                      JWT stored in secure HttpOnly
                                      cookies

  Database                            MySQL

  ORM                                 SQLAlchemy

  Database migrations                 Alembic

  MySQL driver                        PyMySQL

  Configuration and validation        Pydantic and pydantic-settings

  Dependency management               `uv`, `pyproject.toml`, and
                                      `uv.lock`

  Testing                             pytest, FastAPI TestClient, and
                                      `httpx2`

  Code quality                        Ruff

  Calendar                            Independent calendar display/date
                                      navigation; no synchronization with
                                      Todo tasks

  Delivery approach                   MVP first, then advanced features
  -----------------------------------------------------------------------

### Phase 2 scope

The initial database scope remains deliberately small:

-   `users`
-   `todos`

This phase establishes database connectivity, model metadata, and schema
migrations. It does **not** implement the Todo CRUD API or user
authentication flows.

------------------------------------------------------------------------

## 2. Development and Git Workflow

The agreed feature-branch workflow was followed:

1.  Start from an up-to-date `main` branch.
2.  Create a dedicated branch for one feature.
3.  Implement the feature and relevant checks.
4.  Run linting and tests.
5.  Commit the completed work.
6.  Merge the feature branch into `main`.
7.  Push the updated `main` branch to the remote repository.
8.  Delete the completed feature branch after the merge and push.
9.  Pull/sync the latest `main` before starting the next feature.

### Phase 2 branch

``` text
feature/database-setup
```

**Git checkpoint:** The user confirmed that the Phase 2 work was
committed, merged into `main`, pushed to the remote, and the feature
branch was cleaned up.

The exact commit hash and remote URL were not recorded in the Phase 2
conversation.

------------------------------------------------------------------------

## 3. MySQL Installation and Database Access

### MySQL setup

MySQL Server was installed for local development. MySQL Workbench was
used to configure and inspect database connections.

Two Workbench connections were created:

-   `Todo-Database` --- administrative/root connection.
-   `Todo-App-Connection` --- application connection using the dedicated
    database account.

The application connection used:

  Setting             Value
  ------------------- -----------------------------------------------
  Host                `127.0.0.1`
  Port                `3306`
  Database            `todo_db`
  Database user       `todo_user`
  Database password   Stored locally in `.env`; not documented here

The application connects using the dedicated `todo_user` account rather
than relying on the administrative account.

**Security rule:** Never place the real database password in source
control or documentation. Keep it in the local `.env` file, which must
remain ignored by Git. Commit `.env.example` with variable names and
safe example values only.

Application tables are managed through Alembic migrations, not manually
created in MySQL Workbench.

------------------------------------------------------------------------

## 4. Database Configuration

### `app/core/config.py`

The existing Pydantic Settings configuration was extended with database
settings:

``` python
from pydantic import SecretStr

DB_HOST: str = "localhost"
DB_PORT: int = 3306
DB_NAME: str = "todo_db"
DB_USER: str = "todo_user"
DB_PASSWORD: SecretStr
```

These fields belong to the existing `Settings` class. The actual
password is supplied through the local environment configuration.

`SecretStr` is used for the password so that it is treated as a secret
when represented by Pydantic. The SQLAlchemy URL builder retrieves the
actual value only when creating the connection URL.

### `.env.example`

Database configuration variables were added to `.env.example`. The
actual `.env` file contains the local database password and is excluded
from Git.

Do not copy real credentials into documentation, terminal output shared
publicly, or commits.

------------------------------------------------------------------------

## 5. SQLAlchemy Database Infrastructure

The database code is organized under `backend/app/db/`.

### `app/db/base.py`

``` python
from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    pass
```

`Base` is the declarative base class inherited by the SQLAlchemy models.
SQLAlchemy uses it to collect model table definitions into
`Base.metadata`.

### `app/db/session.py`

The database setup uses SQLAlchemy's URL builder, engine, and session
factory:

``` python
from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker

from app.core.config import settings

DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username=settings.DB_USER,
    password=settings.DB_PASSWORD.get_secret_value(),
    host=settings.DB_HOST,
    port=settings.DB_PORT,
    database=settings.DB_NAME,
    query={"charset": "utf8mb4"},
)

engine = create_engine(DATABASE_URL, pool_pre_ping=True)

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    autocommit=False,
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

#### Main components

-   **Database URL:** Describes the database dialect, driver,
    credentials, host, port, database name, and connection options.
-   **PyMySQL:** The Python MySQL driver used by SQLAlchemy.
-   **Engine:** The SQLAlchemy object that manages DBAPI connections and
    connection pooling.
-   **`pool_pre_ping=True`:** Checks a pooled connection before using
    it, helping detect stale connections.
-   **Session factory (`SessionLocal`):** Creates individual SQLAlchemy
    sessions bound to the engine.
-   **`get_db()`:** Creates a session, yields it to its caller, and
    closes it in a `finally` block.

The session dependency is infrastructure for later database-backed
routes and services. Phase 2 did not yet implement the CRUD endpoints
that consume it.

------------------------------------------------------------------------

## 6. SQLAlchemy Models and Data Design

The initial model scope contains two tables: `users` and `todos`.

### 6.1 Users table

The `User` model maps to the `users` table.

  ------------------------------------------------------------------------
  Column                  Type                    Rules / purpose
  ----------------------- ----------------------- ------------------------
  `user_id`               `BIGINT`                Primary key,
                                                  auto-increment

  `username`              `VARCHAR(50)`           Not null

  `email`                 `VARCHAR(255)`          Not null, unique

  `hashed_password`       `VARCHAR(255)`          Not null; stores a
                                                  password hash, not a
                                                  plaintext password

  `created_at`            `DATETIME`              Not null; database
                                                  default
                                                  `UTC_TIMESTAMP()`

  `updated_at`            `DATETIME`              Not null; database
                                                  default
                                                  `UTC_TIMESTAMP()`; ORM
                                                  `onupdate` uses
                                                  `func.utc_timestamp()`

  `is_active`             `BOOLEAN`               Not null; default true
  ------------------------------------------------------------------------

Additional decisions:

-   Email is unique.
-   Username is not defined as unique in the agreed schema.
-   Email verification and last-login fields are not included in this
    MVP schema.
-   A profile-picture BLOB is not stored in MySQL. If profile pictures
    are introduced later, store the file in file/object storage and keep
    a path or key in the database.

### 6.2 Todos table

The `Todo` model maps to the `todos` table.

  -----------------------------------------------------------------------
  Column                  Type                    Rules / purpose
  ----------------------- ----------------------- -----------------------
  `todo_id`               `BIGINT`                Primary key,
                                                  auto-increment

  `user_id`               `BIGINT`                Not null; foreign key
                                                  to `users.user_id`

  `title`                 `VARCHAR(200)`          Not null

  `description`           `TEXT`                  Nullable

  `status`                `VARCHAR(20)`           Not null; default
                                                  `pending`; allowed
                                                  values constrained

  `priority`              `VARCHAR(20)`           Not null; default
                                                  `medium`; allowed
                                                  values constrained

  `start_date`            `DATETIME`              Not null; database
                                                  default
                                                  `UTC_TIMESTAMP()`;
                                                  represents the task's
                                                  creation timestamp

  `due_date`              `DATETIME`              Nullable

  `completed_at`          `DATETIME`              Nullable
  -----------------------------------------------------------------------

Allowed values:

-   Status: `pending`, `ongoing`, `done`.
-   Priority: `low`, `medium`, `high`.

Additional decisions:

-   `user_id` references `users.user_id` with `ON DELETE CASCADE`.
-   A task belongs to one user; a user can have multiple tasks.
-   `start_date` represents the original creation timestamp and must not
    be overwritten when a task is edited.
-   `completed_at` should be set when a task becomes `done`; for the
    MVP, it should be cleared if the task moves away from `done`.
-   No separate Todo `created_at` or `updated_at` columns are included.
-   No `reminder_at` column is included in this phase.

### 6.3 Relationships and constraints

The SQLAlchemy models define the bidirectional relationship:

-   `User.todos` uses `relationship()` with `back_populates="user"`.
-   `Todo.user` uses `relationship()` with `back_populates="todos"`.
-   The user-side relationship uses `cascade="all, delete-orphan"` and
    `passive_deletes=True`.
-   The Todo model has a foreign key with `ondelete="CASCADE"`.

The Todo model also defines:

-   A check constraint for valid status values.
-   A check constraint for valid priority values.
-   A composite index named `ix_todos_user_status` on
    `(user_id, status)`.

The foreign key and composite index support common ownership and
status-filtering queries. MySQL also creates/uses an index to support
the foreign key as required.

### 6.4 Timestamp convention

The agreed convention is to use UTC for application timestamps.

MySQL `DATETIME` does not itself store timezone information. The
application must therefore consistently interpret and write these values
as UTC.

The `updated_at` ORM `onupdate` setting is SQLAlchemy ORM behavior; it
is not a MySQL trigger and does not automatically apply to arbitrary
direct SQL updates.

### 6.5 Deferred data-model items

The following were intentionally left out of the initial schema:

-   Email verification fields.
-   Last-login timestamp.
-   Profile-picture storage column.
-   Todo reminder timestamp.
-   Todo status-history table.
-   Separate analytics tables.

Analytics are a future requirement, but the MVP can calculate basic
metrics from the `todos` table using aggregates over status, priority,
`start_date`, and `completed_at`. No analytics table is required now.

------------------------------------------------------------------------

## 7. Model Registration

The model package initializer imports both models:

``` python
from app.models.todo import Todo
from app.models.user import User

__all__ = ["Todo", "User"]
```

Importing the models ensures that their table definitions are registered
with the shared declarative metadata.

The following command was run from `backend/`:

``` powershell
uv run python -c "from app.db.base import Base; from app.models import User, Todo; print(Base.metadata.tables.keys())"
```

Reported output:

``` text
dict_keys(['todos', 'users'])
```

This verified that both model tables were registered in `Base.metadata`.

------------------------------------------------------------------------

## 8. Alembic Migration Setup

Alembic was initialized from the `backend/` directory:

``` powershell
uv run alembic init alembic
```

This created the Alembic configuration and migration structure,
including:

``` text
backend/
├── alembic/
│   ├── versions/
│   └── env.py
└── alembic.ini
```

### `alembic/env.py`

The environment file was configured to:

-   Import the shared `Base` metadata.
-   Import the `User` and `Todo` models so their tables are registered.
-   Use the SQLAlchemy database URL and engine from `app.db.session`.
-   Set `target_metadata = Base.metadata`.
-   Enable `compare_type=True` so Alembic can compare column types
    during autogeneration/checks.
-   Support both offline and online migration execution.

### Initial migration

The initial migration was generated with:

``` powershell
uv run alembic revision --autogenerate -m "create users and todos tables"
```

Migration file:

``` text
backend/alembic/versions/290f1df75987_create_users_and_todos_tables.py
```

The generated migration creates:

1.  The `users` table.
2.  The `todos` table.
3.  Primary keys and the unique email constraint.
4.  Todo status and priority check constraints.
5.  The foreign key from `todos.user_id` to `users.user_id` with
    `ON DELETE CASCADE`.
6.  The composite index `ix_todos_user_status`.

The downgrade operation drops the index, then the `todos` table, then
the `users` table, respecting the dependency order.

The migration was reviewed before it was applied.

### Applying the migration

The migration was applied using:

``` powershell
uv run alembic upgrade head
```

This applies all migrations up to the latest revision.

------------------------------------------------------------------------

## 9. Verification and Quality Checks

The user reported that the following checks completed successfully.

### Database and migration checks

  -------------------------------------------------------------------------------
  Check                   Command / method                Reported result
  ----------------------- ------------------------------- -----------------------
  SQLAlchemy model        Python import and               Both `todos` and
  registration            `Base.metadata` check           `users` registered

  Database connection     `uv run alembic current`        Connection worked

  Initial migration       `uv run alembic upgrade head`   Applied successfully

  Current migration       `uv run alembic current`        Verified working
  revision                                                

  Schema comparison       `uv run alembic check`          Reported working; no
                                                          outstanding schema
                                                          changes
  -------------------------------------------------------------------------------

### Linting and tests

The Ruff check initially identified import-order, style, and
forward-reference annotation issues. The model relationship references
were resolved using `TYPE_CHECKING` imports.

The final checks reported by the user:

``` powershell
uv run ruff check .
uv run pytest
```

Both Ruff and the test suite passed.

**Scope clarification:** The conversation confirms that the project test
suite passed. It does not establish that a separate database CRUD
integration-test suite was implemented during Phase 2.

------------------------------------------------------------------------

## 10. Phase 2 Completion Checklist

-   [x] Installed MySQL Server for local development.
-   [x] Configured the administrative MySQL Workbench connection.
-   [x] Created/configured the application database connection.
-   [x] Configured the `todo_db` database and `todo_user` application
    account.
-   [x] Added database settings to Pydantic Settings.
-   [x] Added database variables to `.env.example`.
-   [x] Kept the actual database password in local `.env`, excluded from
    Git.
-   [x] Created SQLAlchemy declarative `Base`.
-   [x] Configured the SQLAlchemy database URL and engine.
-   [x] Configured the session factory and `get_db()` generator.
-   [x] Created the `User` SQLAlchemy model.
-   [x] Created the `Todo` SQLAlchemy model.
-   [x] Defined the user-to-todos relationship.
-   [x] Added database constraints and the composite Todo index.
-   [x] Registered the models in `Base.metadata`.
-   [x] Initialized Alembic.
-   [x] Configured Alembic metadata and database connection.
-   [x] Generated the initial users/todos migration.
-   [x] Reviewed the migration.
-   [x] Applied the migration with `alembic upgrade head`.
-   [x] Verified the current migration and schema comparison.
-   [x] Resolved Ruff findings.
-   [x] Confirmed Ruff checks pass.
-   [x] Confirmed the pytest suite passes.
-   [x] Committed the feature branch.
-   [x] Merged `feature/database-setup` into `main`.
-   [x] Pushed updated `main` to the remote repository.
-   [x] Cleaned up the completed feature branch.

------------------------------------------------------------------------

## 11. What Phase 2 Delivered --- and What It Did Not

### Delivered

Phase 2 provides the database foundation required by future backend
features:

-   MySQL is configured for the application.
-   SQLAlchemy can construct the database engine and sessions.
-   The initial `users` and `todos` table structures are represented by
    SQLAlchemy models.
-   Alembic manages the database schema through migrations.
-   The initial migration has been applied and checked.
-   Linting and the existing test suite pass.

### Not implemented in Phase 2

The following work remains for later phases:

-   User registration and login.
-   Password hashing and JWT authentication.
-   Todo create/read/update/delete operations.
-   Repository or service-layer CRUD implementation.
-   API endpoints that read and write Todo records.
-   Dedicated database CRUD integration tests.
-   Frontend integration.
-   Google Calendar integration.

The database infrastructure should not be mistaken for completed
application CRUD functionality.

------------------------------------------------------------------------

## 12. Next Phase

The next development phase should begin from the latest `main` branch
using the agreed feature-branch workflow.

The next feature's exact scope and branch name should be confirmed
before implementation. A likely next area is the database
access/repository layer and CRUD operations, but this document does not
treat that as finalized scope.

Before starting the next phase:

``` powershell
git switch main
git pull origin main
git switch -c feature/<confirmed-feature-name>
```

Continue to:

-   Build backend features first.
-   Work on one feature branch at a time.
-   Explain concepts before implementation.
-   Use small implementation and verification checkpoints.
-   Run relevant tests and lint checks before merging.
-   Keep secrets out of source control.
-   Preserve the independent calendar scope; do not add Todo/calendar
    synchronization without an explicit project decision.

------------------------------------------------------------------------

## 13. Working and Learning Agreement

The project is also a learning exercise. For each feature:

-   Explain the purpose of the technology or concept before using it.
-   Explain the relevant code and commands.
-   Work in small checkpoints.
-   Verify behavior before moving to the next step.
-   Avoid large unexplained code dumps.
-   Keep the MVP scope controlled.
-   Do not claim a feature is implemented merely because its
    infrastructure exists.

**End of Phase 2 documentation.**
