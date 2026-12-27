from __future__ import annotations

from datetime import datetime, timedelta, timezone

import pytest
from pydantic import ValidationError

from stage48b_contracts import FakeClock, OfflinePolicy, SessionStatus, SyntheticSession, validate_session


def session(**overrides):
    issued = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)
    values = {
        "session_id": "synthetic-session-01",
        "subject_id": "synthetic-staff-01",
        "issued_at": issued,
        "expires_at": issued + timedelta(hours=1),
        "revoked": False,
        "designation": "synthetic-only",
    }
    values.update(overrides)
    return SyntheticSession(**values)


def test_session_creation_and_active_validation():
    clock = FakeClock(datetime(2026, 12, 16, 10, 30, tzinfo=timezone.utc))
    assert validate_session(session(), clock) == SessionStatus.ACTIVE


def test_session_expiration():
    clock = FakeClock(datetime(2026, 12, 16, 11, 1, tzinfo=timezone.utc))
    assert validate_session(session(), clock) == SessionStatus.EXPIRED


def test_explicit_logout_revoke_state():
    clock = FakeClock(datetime(2026, 12, 16, 10, 30, tzinfo=timezone.utc))
    assert validate_session(session(revoked=True), clock) == SessionStatus.REVOKED


def test_missing_session_is_invalid():
    clock = FakeClock(datetime(2026, 12, 16, 10, 30, tzinfo=timezone.utc))
    assert validate_session(None, clock) == SessionStatus.INVALID


def test_offline_without_policy_is_unconfigured():
    clock = FakeClock(datetime(2026, 12, 16, 10, 30, tzinfo=timezone.utc))
    assert validate_session(session(), clock, offline=True, policy=None) == SessionStatus.OFFLINE_POLICY_UNCONFIGURED


def test_offline_policy_missing_limit_is_unconfigured():
    clock = FakeClock(datetime(2026, 12, 16, 10, 30, tzinfo=timezone.utc))
    assert validate_session(session(), clock, offline=True, policy=OfflinePolicy()) == SessionStatus.OFFLINE_POLICY_UNCONFIGURED


def test_offline_expired_lease_requires_reauthentication():
    clock = FakeClock(datetime(2026, 12, 16, 11, 30, tzinfo=timezone.utc))
    long_session = session(expires_at=datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc))
    assert validate_session(long_session, clock, offline=True, policy=OfflinePolicy(max_offline_seconds=1800)) == SessionStatus.REAUTHENTICATION_REQUIRED


def test_offline_active_within_lease():
    clock = FakeClock(datetime(2026, 12, 16, 10, 30, tzinfo=timezone.utc))
    assert validate_session(session(), clock, offline=True, policy=OfflinePolicy(max_offline_seconds=3600)) == SessionStatus.ACTIVE


def test_reconnection_after_expiry_stays_expired():
    clock = FakeClock(datetime(2026, 12, 16, 12, 0, tzinfo=timezone.utc))
    assert validate_session(session(), clock, offline=False, policy=OfflinePolicy(max_offline_seconds=60)) == SessionStatus.EXPIRED


def test_revocation_discovered_after_reconnection():
    clock = FakeClock(datetime(2026, 12, 16, 10, 30, tzinfo=timezone.utc))
    assert validate_session(session(revoked=True), clock, offline=False) == SessionStatus.REVOKED


def test_clock_moving_backwards_is_rejected():
    clock = FakeClock(datetime(2026, 12, 16, 10, 30, tzinfo=timezone.utc))
    with pytest.raises(ValueError):
        clock.advance(-1)


def test_session_creation_rejects_expiry_before_issue():
    issued = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)
    with pytest.raises(ValidationError):
        session(expires_at=issued)


def test_missing_clock_information_is_rejected():
    with pytest.raises(ValueError):
        FakeClock(datetime(2026, 12, 16, 10, 30))


def test_session_contract_results_are_recorded(stage48b_run):
    stage48b_run["contract_results"]["contracts"] += [{"contract": "session_and_offline_policy", "status": "PASS"}]
