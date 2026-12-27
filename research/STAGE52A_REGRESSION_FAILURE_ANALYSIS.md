# Stage52A — Regression Failure Analysis

## Failure
The Stage51B top-level backend result contained one failure:

`test_contract_operations_do_not_connect_to_application_database`

The assertion required `Path(engine.url.database)` not to exist before and after fake provider operations.

## Independent result
The test passed independently because its session fixture had not yet created the disposable test database in that isolated invocation.

## Full-suite result before fix
The test failed in the complete top-level suite after earlier tests had legitimately created `MATERNA_TEST_DATABASE`.

## Root cause
The assertion conflated “database file may exist” with “application database is being connected to.” The fake security providers do not use SQLAlchemy or open a database connection. The disposable test database is created normally by the test process and its existence is not a protected-application-data signal.

## Corrected behavior
The test now verifies:

1. SQLAlchemy engine points exactly to `MATERNA_TEST_DATABASE`.
2. The configured database is inside `MATERNA_TEST_ROOT` and outside the project/protected directories.
3. No SQLAlchemy connection is checked out before or after provider operations.
4. The Stage44A synthetic run database is a separate file inside the Stage44A temporary run root.
5. The upload directory remains inside the synthetic run root and does not overlap protected paths.

The invalid `assert not configured_database.exists()` assertions were replaced. This was not a weakening of isolation; it removed an order-dependent assumption while preserving positive isolation and no-connection assertions.

## Verification
- Independent test: 1 passed.
- Complete top-level backend suite: 273 passed, 1 deprecation warning, exit code 0.
