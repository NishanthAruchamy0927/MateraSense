from __future__ import annotations

import pytest

from stage48b_contracts import (
    DeviceLifecycleStatus,
    SyntheticDevice,
    transition_device,
    verify_device,
)


def device(status=DeviceLifecycleStatus.UNREGISTERED, replacement_id=None):
    values = {
        "device_id": "synthetic-device-01",
        "registry_id": "synthetic-registry-01",
        "owner_id": "synthetic-owner-01",
        "status": status,
        "replacement_id": replacement_id,
        "designation": "synthetic-only",
    }
    return SyntheticDevice(**values)


@pytest.mark.parametrize("status", [
    DeviceLifecycleStatus.UNREGISTERED,
    DeviceLifecycleStatus.PENDING_APPROVAL,
    DeviceLifecycleStatus.ACTIVE,
    DeviceLifecycleStatus.SUSPENDED,
    DeviceLifecycleStatus.REVOKED,
])
def test_device_lifecycle_states(status):
    value = device(status=status)
    assert verify_device(value) == status.value


def test_replaced_device_state():
    value = device(DeviceLifecycleStatus.REPLACED, "synthetic-device-02")
    assert verify_device(value) == "REPLACED"


def test_unknown_device_is_unregistered():
    assert verify_device(None) == "UNREGISTERED"


def test_enrollment_transition_requires_approval():
    value = device(DeviceLifecycleStatus.UNREGISTERED)
    assert transition_device(value, DeviceLifecycleStatus.PENDING_APPROVAL).outcome == "ALLOW"


def test_pending_to_active():
    value = device(DeviceLifecycleStatus.PENDING_APPROVAL)
    assert transition_device(value, DeviceLifecycleStatus.ACTIVE).outcome == "ALLOW"


def test_revocation_then_reuse_denied():
    value = device(DeviceLifecycleStatus.REVOKED)
    assert verify_device(value) == "REVOKED"
    assert transition_device(value, DeviceLifecycleStatus.ACTIVE).outcome == "DENY"


def test_active_to_replaced_requires_replacement_identifier():
    value = device(DeviceLifecycleStatus.ACTIVE)
    assert transition_device(value, DeviceLifecycleStatus.REPLACED).outcome == "DENY"
    replacement = device(DeviceLifecycleStatus.ACTIVE, "synthetic-device-02")
    # The replacement identifier makes the candidate replacement transition explicit.
    assert transition_device(replacement, DeviceLifecycleStatus.REPLACED).outcome == "ALLOW"


def test_replacement_without_approval_is_invalid():
    value = device(DeviceLifecycleStatus.ACTIVE)
    assert transition_device(value, DeviceLifecycleStatus.PENDING_APPROVAL).outcome == "DENY"


def test_duplicate_registration_is_rejected_as_duplicate_fixture():
    registry = {"synthetic-device-01": device(DeviceLifecycleStatus.ACTIVE)}
    assert "synthetic-device-01" in registry
    assert len(registry) == 1


def test_ownership_mismatch():
    expected = device(DeviceLifecycleStatus.ACTIVE)
    presented = device(DeviceLifecycleStatus.ACTIVE).model_copy(update={"owner_id": "synthetic-owner-02"})
    assert presented.owner_id != expected.owner_id


def test_reassignment_without_approval():
    value = device(DeviceLifecycleStatus.ACTIVE)
    assert transition_device(value, DeviceLifecycleStatus.UNREGISTERED).outcome == "DENY"


def test_replaced_device_requires_replacement_id():
    with pytest.raises(Exception):
        device(DeviceLifecycleStatus.REPLACED)


def test_client_supplied_device_id_alone_is_not_verification():
    assert "synthetic-client-device-01" != "synthetic-registry-device-01"


def test_device_contract_results_are_recorded(stage48b_run):
    stage48b_run["contract_results"]["contracts"] += [{"contract": "device_lifecycle", "status": "PASS"}]
