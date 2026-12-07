# Todo Application --- Phase 3: User Authentication & Authorization

**Status:** Core MVP authentication implemented; advanced security work
deferred\
**Project:** Todo Application\
**Phase:** 3 --- User Authentication & Authorization\
**Last documented:** 30 November 2026

> This document records the authentication decisions, implementation,
> tests, verification, and remaining security work reported during Phase
> 3. It follows the organization and level of detail used in `phase1.md`
> and `phase2.md`.

------------------------------------------------------------------------

## 1. Project Context

The Todo application is being developed incrementally, backend first,
with an MVP-first approach.

-   **Phase 1** established the FastAPI backend foundation, development
    environment, API router, health endpoint, and initial tests.
-   **Phase 2** connected MySQL, defined the SQLAlchemy `User` and
    `Todo` models, configured Alembic, and applied the initial
    migration.
-   **Phase 3** implemented the core user authentication flow: password
    hashing, registration, JWT access tokens, login, cookie-based token
    delivery, current-user lookup, and logout.

The purpose of this phase was to establish an authentication boundary
that later Todo endpoints can use to identify the requesting user.
Authorization must be enforced on the server for every user-owned
resource.

### Technology decisions carried forward

  -----------------------------------------------------------------------
  Area                                Decision
  ----------------------------------- -----------------------------------
  Backend framework                   FastAPI

  Backend language                    Python

  Frontend                            Vanilla JavaScript, HTML, and CSS

  Database                            MySQL

  ORM                                 SQLAlchemy

  Migrations                          Alembic

  Configuration                       Pydantic and pydantic-settings

  Dependency management               `uv`, `pyproject.toml`, and
                                      `uv.lock`

  Testing                             pytest and FastAPI `TestClient`

  Code quality                        Ruff

  Password hashing                    Argon2id through `pwdlib[argon2]`

  JWT library                         PyJWT

  JWT algorithm                       HS256

  Access-token lifetime               30 minutes

  Token delivery                      HttpOnly cookie

  Refresh tokens                      Deferred

  Calendar                            Independent calendar display/date
                                      navigation; no Todo/calendar
                                      synchronization

  Delivery approach                   MVP first, then advanced features
  -----------------------------------------------------------------------

### Phase 3 scope

Implemented in this phase:

-   Password hashing and verification.
-   User registration service and API.
-   JWT access-token generation and validation.
-   Login service and API.
-   Delivery of the access token through an HttpOnly cookie.
-   Reusable current-user authentication dependency.
-   Logout endpoint that clears the authentication cookie.
-   Unit and API tests for the implemented authentication flows.

Intentionally deferred:

-   Refresh-token issuance and rotation.
-   Server-side token revocation/blacklisting.
-   CSRF protection.
-   Login rate limiting and account lockout.
-   Email verification and password reset.
-   Advanced authentication monitoring.

**Security qualification:** The core MVP authentication flow is
implemented, but the deferred protections mean this phase should not be
described as a complete production-hardened authentication system. In
particular, cookie-based authentication needs an appropriate CSRF
strategy before production use for state-changing requests.

------------------------------------------------------------------------

## 2. Development and Git Workflow

The agreed workflow is feature-branch based. During Phase 3, the user
explicitly chose to keep registration, login, JWT authentication,
current-user authentication, and logout together in the existing branch
rather than committing and merging after registration.

### Phase 3 branch

``` text
feature/user-authentication
```

**Git checkpoint:** The user requested that the branch remain open while
login authentication was added. No Phase 3 commit, merge, push, or
branch cleanup was confirmed in the conversation. Do not assume that the
branch has been merged into `main`.

The usual project workflow remains:

1.  Start from an up-to-date `main` branch.
2.  Create a feature branch.
3.  Implement the feature and tests.
4.  Run tests and lint checks.
5.  Review the changes.
6.  Commit and merge according to the agreed workflow.
7.  Push the updated `main` branch.
8.  Delete the feature branch only after the merge is safely pushed.

------------------------------------------------------------------------

## 3. Password Hashing and Verification

Passwords must never be stored in plaintext. Phase 3 added password
hashing using `pwdlib` with its recommended Argon2 configuration.

### Dependency

The Argon2 password-hashing support was installed with:

``` powershell
uv add "pwdlib[argon2]"
```

### `app/core/security.py`

The implementation uses one configured `PasswordHash` instance and
exposes two application-level functions:

``` python
from pwdlib import PasswordHash
from pwdlib.exceptions import UnknownHashError

password_hash = PasswordHash.recommended()


def hash_password(plain_password: str) -> str:
    return password_hash.hash(plain_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        return password_hash.verify(plain_password, hashed_password)
    except UnknownHashError:
        return False
```

### Behavior

-   `hash_password()` returns a password hash, not the original
    password.
-   Argon2 generates a unique salt, so hashing the same password more
    than once produces different hash strings.
-   `verify_password()` checks a supplied password against its stored
    hash.
-   An unrecognized/malformed hash is handled as a failed verification
    rather than allowing `UnknownHashError` to escape.

### Password-hashing tests

Tests were added to call the application's own `hash_password()` and
`verify_password()` functions. The reported cases include:

-   A hash differs from the plaintext password.
-   The generated hash uses the Argon2id format.
-   A correct password verifies successfully.
-   An incorrect password does not verify.
-   A malformed hash is handled as a failed verification.
-   Repeated hashing uses distinct salts.

The user confirmed that the password-security tests passed. An uploaded
snapshot of `tests/core/test_security.py` contained three test functions
at that point; later discussion confirmed that the malformed-hash test
was addressed. Do not infer a final test-function count from that
earlier snapshot.

------------------------------------------------------------------------

## 4. User Registration

Registration was implemented with a separation between request
validation, service logic, database persistence, and API response
serialization.

### 4.1 Registration schema

Files:

``` text
app/schemas/register.py
```

The `Register` request schema validates:

-   `username`: 3--50 characters.
-   `email`: validated as an email address using `EmailStr`.
-   `password`: 8--128 characters.
-   `confirm_password`: must match `password`.

A Pydantic `model_validator(mode="after")` checks the password
confirmation. The mismatch is represented as a request validation error
and results in HTTP 422 through FastAPI. The mismatch message was
refined during implementation.

The `RegisterResponse` schema exposes only:

-   `user_id`
-   `username`
-   `email`

It uses `ConfigDict(from_attributes=True)` so Pydantic can serialize
attributes from the returned SQLAlchemy `User` object.

### 4.2 Registration service

File:

``` text
app/services/auth_service.py
```

The registration service:

1.  Looks up an existing user by email.
2.  Returns HTTP 409 Conflict if the email is already registered.
3.  Hashes the submitted password.
4.  Creates a SQLAlchemy `User` with `username`, `email`, and
    `hashed_password`.
5.  Adds and commits the new record.
6.  Refreshes and returns the SQLAlchemy `User` object.

The service accepts a normal SQLAlchemy `Session` argument. FastAPI's
`Depends()` is kept in the route layer rather than the service layer.

### 4.3 Registration API

File:

``` text
app/api/v1/auth.py
```

Endpoint:

``` text
POST /api/v1/auth/register
```

Expected success status:

``` text
201 Created
```

The route declares `response_model=RegisterResponse` and returns the
SQLAlchemy `User` object from the service. FastAPI/Pydantic serializes
that object using `from_attributes=True`, exposing only the fields
declared in `RegisterResponse`. The password and `hashed_password` are
not returned.

### 4.4 Registration tests

Service tests cover:

-   Successful user creation and persistence.
-   Duplicate email rejection with HTTP 409.
-   Password hashing and verification.

API tests cover:

-   Successful registration with HTTP 201.
-   Duplicate email with HTTP 409.
-   Password mismatch with HTTP 422.
-   Invalid email with HTTP 422.
-   Response does not expose password fields.

The user manually verified a new user record in MySQL. The stored
password column contained an Argon2id hash rather than plaintext.

------------------------------------------------------------------------

## 5. JWT Configuration

JWT configuration was added to the existing Pydantic Settings class.

### Settings

The final configuration discussed during Phase 3 included:

``` python
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    APP_NAME: str = "Todo API"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = True
    ENVIRONMENT: str = "development"

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # Database configuration
    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_NAME: str = "todo_db"
    DB_USER: str = "todo_user"
    DB_PASSWORD: SecretStr

    # JWT configuration
    JWT_SECRET_KEY: SecretStr
    JWT_ALGORITHM: Literal["HS256"] = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = Field(default=30, gt=0)

    # Authentication cookie configuration
    AUTH_COOKIE_NAME: str = "access_token"
    AUTH_COOKIE_HTTPONLY: bool = True
    AUTH_COOKIE_SECURE: bool = False
    AUTH_COOKIE_SAMESITE: Literal["lax", "strict", "none"] = "lax"
    AUTH_COOKIE_PATH: str = "/"


settings = Settings()
```

This is the configuration shape established during the conversation;
check the current repository before treating the snippet as a guaranteed
byte-for-byte copy of the latest file.

### Environment variables

The local `.env` file was extended with:

``` env
JWT_SECRET_KEY=<generated-secret>
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

AUTH_COOKIE_NAME=access_token
AUTH_COOKIE_HTTPONLY=true
AUTH_COOKIE_SECURE=false
AUTH_COOKIE_SAMESITE=lax
AUTH_COOKIE_PATH=/
```

A strong secret was generated using Python's `secrets` module:

``` powershell
uv run python -c "import secrets; print(secrets.token_urlsafe(64))"
```

The actual secret must remain in the local `.env` file and must never be
committed or copied into documentation.

### Configuration decisions

-   `JWT_SECRET_KEY` uses `SecretStr`.
-   `JWT_ALGORITHM` is restricted to `HS256`.
-   `ACCESS_TOKEN_EXPIRE_MINUTES` defaults to 30 and must be greater
    than zero.
-   The `.env` path is anchored to the backend project directory so
    configuration loading does not depend on the shell's current working
    directory.
-   Cookie `Secure` is false for local HTTP development. It must be true
    when deployed over HTTPS.

------------------------------------------------------------------------

## 6. JWT Access-Token Generation and Validation

File:

``` text
app/core/jwt.py
```

Two application-level functions were implemented.

### `create_access_token(user_id: int) -> str`

The function:

1.  Calculates an expiration time using the configured 30-minute
    lifetime.
2.  Adds the user's ID to the JWT `sub` claim as a string.
3.  Adds the `exp` claim.
4.  Signs the token using the configured secret and HS256 algorithm.
5.  Returns the encoded JWT string.

The token payload contains identity and expiry information only.
Passwords and other sensitive data must never be placed in the JWT
payload.

### `decode_access_token(token: str) -> dict | None`

The function:

-   Verifies the JWT signature.
-   Restricts accepted algorithms to the configured algorithm.
-   Requires the `sub` and `exp` claims.
-   Relies on PyJWT to validate token expiration.
-   Returns the decoded payload for a valid token.
-   Returns `None` when PyJWT raises `InvalidTokenError`.

### JWT tests

File:

``` text
tests/core/test_jwt.py
```

Five tests were reported passing:

1.  Access-token creation returns a non-empty string.
2.  A valid token decodes and contains the expected subject and
    expiration.
3.  An invalid token is rejected.
4.  A token signed with a different secret is rejected.
5.  A token missing the required subject claim is rejected.

During testing, PyJWT emitted an `InsecureKeyLengthWarning` because the
intentionally incorrect test secret was shorter than 32 bytes. The test
secret was lengthened; the user then confirmed all JWT tests passed.

------------------------------------------------------------------------

## 7. Login Service

The login service was added alongside registration in:

``` text
app/services/auth_service.py
```

### Service contract

``` python
def login_user(user: Login, db: Session) -> str:
    ...
```

The service returns a JWT string. It does not set cookies or construct
an HTTP response. Cookie handling belongs to the API route.

### Login behavior

1.  Find the user by email.
2.  If no user exists, return HTTP 401 with a generic
    invalid-credentials message.
3.  Verify the submitted password using `verify_password()`.
4.  If the password is incorrect, return the same HTTP 401 response.
5.  If the account is inactive, return HTTP 403.
6.  Generate and return an access token for the user's ID.

Using the same error for unknown email and incorrect password avoids
disclosing whether an email address is registered.

### Login service tests

File:

``` text
tests/services/test_login_service.py
```

Four tests were reported passing:

-   Valid credentials return a token whose `sub` identifies the user.
-   Incorrect password returns HTTP 401.
-   Unknown email returns HTTP 401.
-   Inactive account returns HTTP 403.

------------------------------------------------------------------------

## 8. Login API and Authentication Cookie

### 8.1 Login schema

File:

``` text
app/schemas/login.py
```

The `Login` schema accepts an email and password.

The `LoginResponse` schema returns a simple JSON response, such as:

``` json
{
  "message": "Login successful",
  "token_type": "bearer"
}
```

The access token is deliberately not included in the JSON body. It is
delivered through the `Set-Cookie` response header.

### 8.2 Login endpoint

File:

``` text
app/api/v1/auth.py
```

Endpoint:

``` text
POST /api/v1/auth/login
```

The route:

1.  Receives and validates the `Login` request.
2.  Gets a database session through `Depends(get_db)`.
3.  Calls `login_user()`.
4.  Uses FastAPI's injected `Response` object to set the authentication
    cookie.
5.  Returns the `LoginResponse` JSON object.

The cookie is configured using the settings:

-   Name: `access_token`
-   `HttpOnly`: true
-   `Secure`: false for the local development environment
-   `SameSite`: `lax`
-   Path: `/`
-   Max-Age: 1800 seconds

The `Response` parameter is FastAPI's injected HTTP response object. It
is used to set headers/cookies while the route still returns the normal
Pydantic response model.

### 8.3 Login API tests

File:

``` text
tests/api/test_login.py
```

Two API tests were reported passing:

-   Successful login returns HTTP 200, sets the cookie, and returns no
    access token in the JSON body. The cookie token is decoded to verify
    its subject.
-   Incorrect password returns HTTP 401.

The tests used the SQLite test database and FastAPI dependency overrides
rather than writing test records to the production MySQL database.

------------------------------------------------------------------------

## 9. Current-User Authentication Dependency

File:

``` text
app/api/dependencies.py
```

A reusable `get_current_user()` dependency was implemented.

### Responsibility

For a protected request, it:

1.  Reads the authentication cookie using FastAPI's `Cookie()`
    dependency and the configured cookie name.
2.  Rejects a missing cookie.
3.  Calls `decode_access_token()` and rejects an invalid or expired
    token.
4.  Reads the `sub` claim and converts it to a user ID.
5.  Retrieves the user from the database.
6.  Rejects a user who no longer exists or whose account is inactive.
7.  Returns the SQLAlchemy `User` object when authentication succeeds.

The dependency obtains the database session through `Depends(get_db)`.

### Example use

A route can request the authenticated user with:

``` python
current_user: User = Depends(get_current_user)
```

This means route handlers do not need to repeat JWT parsing and user
lookup logic.

### Temporary current-user endpoint

A protected endpoint was added to the authentication router for testing:

``` text
GET /api/v1/auth/me
```

It returns basic current-user information (`user_id`, `username`, and
`email`) and is protected by `get_current_user()`.

### Current-user dependency tests

File:

``` text
tests/api/test_dependencies.py
```

Six tests were reported passing:

  Scenario                        Expected result
  ------------------------------- ------------------------
  Missing authentication cookie   HTTP 401
  Invalid JWT                     HTTP 401
  Expired JWT                     HTTP 401
  Valid JWT and active user       HTTP 200 and user data
  User ID does not exist          HTTP 401
  User account is inactive        HTTP 401

The tests confirmed that the dependency rejects missing, invalid,
expired, nonexistent-user, and inactive-user cases, and returns the
correct user for a valid token.

A Starlette `TestClient` deprecation warning was observed because
cookies were passed per request. The recommended test-client approach is
to set cookies on the client instance. The warning was not a test
failure; whether the test code was subsequently updated should be
checked in the current repository.

------------------------------------------------------------------------

## 10. Logout API

File:

``` text
app/api/v1/auth.py
```

Endpoint:

``` text
POST /api/v1/auth/logout
```

The logout endpoint calls `response.delete_cookie()` using the
configured authentication cookie name, HttpOnly, Secure, SameSite, and
path settings. It returns a confirmation message:

``` json
{
  "message": "Logout successful"
}
```

A logout API test was added in:

``` text
tests/api/test_logout.py
```

The test flow:

1.  Registers a user.
2.  Logs in and confirms the authentication cookie exists.
3.  Calls the logout endpoint.
4.  Confirms the response reports successful logout.
5.  Confirms the test client's authentication cookie is cleared.

The user reported that the logout implementation and test were done.

### Logout limitation

This logout implementation clears the browser cookie. It does **not**
revoke the JWT on the server. A previously copied token remains
cryptographically valid until its expiration time. Server-side token
revocation is deferred as an advanced feature.

------------------------------------------------------------------------

## 11. Test Database and Test Configuration

The tests use a SQLite in-memory database rather than the local MySQL
database.

File:

``` text
tests/conftest.py
```

The shared `db_session` fixture:

-   Creates an in-memory SQLite engine.
-   Uses `StaticPool` so the in-memory database is shared across the
    test connection usage.
-   Registers a SQLite `utc_timestamp()` function to support the
    MySQL-oriented timestamp defaults used by the SQLAlchemy models.
-   Creates the SQLAlchemy metadata before a test.
-   Yields a session to the test.
-   Closes the session, drops the test tables, and disposes of the
    engine after the test.

The `client` fixture overrides the application's `get_db` dependency so
API requests use the SQLite test session.

### Test configuration issue encountered

At one point, pytest collection failed because importing `app.main`
initialized Pydantic Settings and the required `DB_PASSWORD` environment
value was not found. The working-directory-sensitive `.env` path was
identified as the likely cause. The configuration was subsequently
changed to resolve `.env` relative to the backend project directory.

A separate fixture-discovery issue occurred when running a test from the
repository root rather than from the backend directory. Running pytest
from `backend/` allowed pytest to discover the `tests/conftest.py`
fixture.

### Commands used

Run these commands from `backend/`:

``` powershell
uv run pytest -v
uv run ruff check .
```

The user reported that the full test suite passed after the test
configuration and fixture-discovery issues were resolved. Individual
reported results included:

-   4 registration API tests passing.
-   3 registration service tests passing.
-   5 JWT tests passing.
-   4 login service tests passing.
-   2 login API tests passing.
-   6 current-user dependency tests passing.
-   1 logout API test was added and reported done.

These counts are reported checkpoint results, not a guaranteed final
total for the current repository. Run the complete suite to obtain the
current authoritative count.

------------------------------------------------------------------------

## 12. Phase 3 Completion Checklist

### Core implementation

-   [x] Installed `pwdlib[argon2]`.
-   [x] Implemented password hashing.
-   [x] Implemented password verification.
-   [x] Handled unknown/malformed password hashes.
-   [x] Added registration request and response schemas.
-   [x] Added password-confirmation validation.
-   [x] Implemented the registration service.
-   [x] Implemented duplicate-email handling with HTTP 409.
-   [x] Added the registration endpoint.
-   [x] Added JWT settings to Pydantic Settings.
-   [x] Added a strong JWT secret to local environment configuration.
-   [x] Selected HS256 as the JWT algorithm.
-   [x] Set the access-token lifetime to 30 minutes.
-   [x] Implemented JWT creation.
-   [x] Implemented JWT decoding and validation.
-   [x] Added the login request and response schemas.
-   [x] Implemented the login service.
-   [x] Implemented the login endpoint.
-   [x] Delivered the access token through an HttpOnly cookie.
-   [x] Added configurable cookie settings.
-   [x] Implemented `get_current_user()`.
-   [x] Added a protected current-user test endpoint.
-   [x] Implemented logout by clearing the authentication cookie.

### Testing and verification

-   [x] Added password-hashing tests.
-   [x] Added registration service tests.
-   [x] Added registration API tests.
-   [x] Added JWT tests.
-   [x] Added login service tests.
-   [x] Added login API tests.
-   [x] Added current-user dependency tests.
-   [x] Added logout API test.
-   [x] Confirmed the user record was persisted in MySQL with an
    Argon2id password hash.
-   [x] Confirmed the reported test checkpoints passed.
-   [ ] Re-run the complete current test suite and record its final
    count.
-   [ ] Re-run Ruff and record the final result.
-   [ ] Review the final Git diff and confirm no secrets or local `.env`
    files are included.
-   [ ] Commit and merge the feature branch according to the user's
    chosen timing.

### Explicitly deferred

-   [ ] CSRF protection for cookie-authenticated state-changing
    requests.
-   [ ] Refresh tokens and refresh-token rotation.
-   [ ] Server-side JWT revocation/blacklisting.
-   [ ] Login rate limiting and account lockout.
-   [ ] Email verification.
-   [ ] Password reset.
-   [ ] Advanced authentication monitoring.

**Important:** `AUTH_COOKIE_SECURE` was set to false for local HTTP
development. It must be true when deployed over HTTPS. Cookie-based
authentication must receive an appropriate CSRF defense before
production use for state-changing requests.

------------------------------------------------------------------------

## 13. What Phase 3 Delivered --- and What It Did Not

### Delivered

Phase 3 provides the core authentication functionality needed by future
user-owned API resources:

-   Users can register with validated input.
-   Passwords are stored as Argon2id hashes.
-   Duplicate email registration is rejected.
-   Users can log in with email and password.
-   A signed JWT access token is generated with a 30-minute expiration.
-   The token is delivered through an HttpOnly cookie rather than the
    JSON response body.
-   Protected routes can use `get_current_user()` to identify an active
    user.
-   Logout clears the authentication cookie.
-   Service and API tests cover the core authentication paths.

### Not delivered in Phase 3

The following functionality remains for future work:

-   Todo create/read/update/delete API endpoints.
-   Ownership checks for each Todo operation.
-   CSRF protection.
-   Refresh-token support.
-   Server-side token revocation.
-   Login rate limiting and account lockout.
-   Email verification and password reset.
-   Frontend login/registration integration.
-   Google Calendar integration.

Authentication identifies the requesting user. It does not by itself
guarantee that every Todo operation is correctly authorized. Each future
Todo endpoint must scope database access to the authenticated user's ID.

------------------------------------------------------------------------

## 14. Next Phase --- Todo CRUD APIs

The next planned phase is **Phase 4 --- Todo CRUD APIs with user
authorization**.

The planned implementation sequence is:

1.  Inspect and confirm the existing `Todo` SQLAlchemy model and
    schemas.
2.  Create Todo service logic.
3.  Test Todo service behavior.
4.  Add the Create Todo endpoint.
5.  Add the Get Todos endpoint, scoped to the authenticated user.
6.  Add the Get Todo by ID endpoint, scoped to the authenticated user.
7.  Add Update Todo.
8.  Add Delete Todo.
9.  Add API tests for success, validation, missing resources, and
    cross-user access.
10. Run the full test suite and Ruff.

### Authorization rule

Every Todo belongs to one user through `todos.user_id`.

The authenticated user's ID must come from `get_current_user()`, not
from a client-supplied `user_id`. Queries and mutations must be scoped
to that authenticated user so one user cannot read, update, or delete
another user's Todo by guessing its ID.

The user has chosen to continue the authentication work in the existing
`feature/user-authentication` branch rather than creating a separate
branch for the login portion. Confirm the current Git state and agree on
the branch transition before beginning Phase 4.

------------------------------------------------------------------------

## 15. Working and Learning Agreement

The project is also a learning exercise. For each feature:

-   Explain the purpose of the technology or concept before using it.
-   Explain the relevant code and commands.
-   Work in small implementation and verification checkpoints.
-   Write and run tests before moving to the next feature.
-   Avoid large unexplained code dumps.
-   Keep the MVP scope controlled.
-   Distinguish implemented functionality from planned or deferred work.
-   Keep secrets out of source control.
-   Enforce authorization on the server for every user-owned resource.

**End of Phase 3 documentation.**
