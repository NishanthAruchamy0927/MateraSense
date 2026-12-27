from datetime import datetime, timedelta, timezone

import pytest
from sqlalchemy import text

from app.core.time_utils import utc_now
from app.models.models import ClinicalEvent, Observation, Patient
from conftest import make_obs, make_patient


@pytest.mark.parametrize(
    ("timestamp", "expected", "identifier"),
    [
        ("2025-03-04T05:06:07Z", "2025-03-04T05:06:07+00:00", "MS-UTC-Z"),
        ("2025-03-04T05:06:07+00:00", "2025-03-04T05:06:07+00:00", "MS-UTC-PLUS"),
        ("2025-03-04T10:36:07+05:30", "2025-03-04T05:06:07+00:00", "MS-UTC-530"),
    ],
)
def test_aware_patient_datetime_inputs_are_normalized_to_utc(
    api_client, timestamp, expected, identifier
):
    response = api_client.post(
        "/api/v1/patients",
        json={
            "patient_identifier": identifier,
            "display_label": "UTC timestamp test",
            "bed_number": f"LR-{identifier[-3:]}",
            "admission_time": timestamp,
        },
    )

    assert response.status_code == 201, response.text
    patient = response.json()
    assert patient["admission_time"] == expected

    observation_response = api_client.post(
        f"/api/v1/patients/{patient['id']}/observations",
        json={
            "recorded_at": timestamp,
            "fetal_heart_rate": 140,
            "allow_warnings": True,
        },
    )
    assert observation_response.status_code == 201, observation_response.text
    assert observation_response.json()["observation"]["recorded_at"] == expected


def test_patient_observation_and_event_responses_share_utc_instants(api_client):
    admission_at = "2025-03-04T04:36:07+05:30"
    patient_response = api_client.post(
        "/api/v1/patients",
        json={
            "patient_identifier": "MS-UTC-FLOW",
            "display_label": "UTC flow test",
            "bed_number": "LR-UTC",
            "admission_time": admission_at,
        },
    )
    assert patient_response.status_code == 201, patient_response.text
    patient = patient_response.json()
    expected_admission = "2025-03-03T23:06:07+00:00"

    listed_patient = next(
        row for row in api_client.get("/api/v1/patients").json() if row["id"] == patient["id"]
    )
    detail = api_client.get(f"/api/v1/patients/{patient['id']}")
    assert detail.status_code == 200, detail.text
    detail_body = detail.json()
    assert patient["admission_time"] == listed_patient["admission_time"] == expected_admission
    assert detail_body["patient"]["admission_time"] == expected_admission
    assert detail_body["summary"]["admission_time"] == expected_admission

    recorded_at = "2025-03-04T06:00:00+05:30"
    expected_recorded = "2025-03-04T00:30:00+00:00"
    observation_response = api_client.post(
        f"/api/v1/patients/{patient['id']}/observations",
        json={
            "recorded_at": recorded_at,
            "fetal_heart_rate": 140,
            "allow_warnings": True,
        },
    )
    assert observation_response.status_code == 201, observation_response.text
    observation_id = observation_response.json()["observation"]["id"]

    observation_list = api_client.get(f"/api/v1/patients/{patient['id']}/observations")
    assert observation_list.status_code == 200, observation_list.text
    timeline = api_client.get(f"/api/v1/patients/{patient['id']}/timeline")
    assert timeline.status_code == 200, timeline.text
    patient_detail = api_client.get(f"/api/v1/patients/{patient['id']}")
    observation_from_detail = next(
        row for row in patient_detail.json()["observations"] if row["id"] == observation_id
    )
    observation_from_list = next(
        row for row in observation_list.json() if row["id"] == observation_id
    )
    event = next(
        row
        for row in timeline.json()
        if row["event_type"] == "observation"
        and row["details"]["observation_id"] == observation_id
    )

    assert observation_response.json()["observation"]["recorded_at"] == expected_recorded
    assert observation_from_list["recorded_at"] == expected_recorded
    assert observation_from_detail["recorded_at"] == expected_recorded
    assert event["occurred_at"] == expected_recorded
    assert observation_response.json()["observation"]["created_at"].endswith("+00:00")

    correction_response = api_client.post(
        f"/api/v1/observations/{observation_id}/correct",
        json={
            "recorded_at": "2025-03-04T06:10:00+05:30",
            "fetal_heart_rate": 141,
            "correction_reason": "Corrected timestamp contract test.",
            "allow_warnings": True,
        },
    )
    assert correction_response.status_code == 201, correction_response.text
    assert (
        correction_response.json()["observation"]["recorded_at"]
        == "2025-03-04T00:40:00+00:00"
    )


def test_naive_datetime_request_inputs_return_422(api_client):
    naive_timestamp = "2025-03-04T05:06:07"
    patient_response = api_client.post(
        "/api/v1/patients",
        json={
            "patient_identifier": "MS-NAIVE",
            "display_label": "Naive timestamp test",
            "bed_number": "LR-NAIVE",
            "admission_time": naive_timestamp,
        },
    )
    assert patient_response.status_code == 422

    patient = make_patient(api_client, identifier="MS-NAIVE-OBS")
    update_response = api_client.patch(
        f"/api/v1/patients/{patient['id']}",
        json={"admission_time": naive_timestamp},
    )
    assert update_response.status_code == 422

    observation_response = api_client.post(
        f"/api/v1/patients/{patient['id']}/observations",
        json={"recorded_at": naive_timestamp, "fetal_heart_rate": 140},
    )
    assert observation_response.status_code == 422

    existing_observation = make_obs(api_client, patient["id"])
    correction_response = api_client.post(
        f"/api/v1/observations/{existing_observation['observation']['id']}/correct",
        json={
            "recorded_at": naive_timestamp,
            "fetal_heart_rate": 141,
            "correction_reason": "Correct timestamp",
            "allow_warnings": True,
        },
    )
    assert correction_response.status_code == 422

    valid_queued_at = utc_now().isoformat()
    queued_at_response = api_client.post(
        "/api/v1/sync/batch",
        json={
            "device_id": "device-timestamp-test",
            "operations": [
                {
                    "client_op_id": "naive-queued-at",
                    "op_type": "alert.acknowledge",
                    "queued_at": naive_timestamp,
                    "payload": {},
                }
            ],
        },
    )
    assert queued_at_response.status_code == 422

    sync_recorded_at_response = api_client.post(
        "/api/v1/sync/batch",
        json={
            "device_id": "device-timestamp-test",
            "operations": [
                {
                    "client_op_id": "naive-recorded-at",
                    "op_type": "observation.create",
                    "queued_at": valid_queued_at,
                    "payload": {
                        "patient_id": patient["id"],
                        "recorded_at": naive_timestamp,
                        "fetal_heart_rate": 140,
                        "allow_warnings": True,
                    },
                }
            ],
        },
    )
    assert sync_recorded_at_response.status_code == 422


def test_alert_handover_research_audit_and_sync_timestamps_are_utc(api_client):
    patient = make_patient(api_client, identifier="MS-UTC-ALL")
    observation = make_obs(api_client, patient["id"], minutes_ago=1)
    obs_id = observation["observation"]["id"]

    alert_response = api_client.post(
        "/api/v1/alerts",
        json={
            "patient_id": patient["id"],
            "observation_id": obs_id,
            "category": "critical_review",
            "severity": "high",
            "triggering_observation": "Test alert",
            "explanation": "Timestamp contract regression test.",
        },
    )
    assert alert_response.status_code == 201, alert_response.text
    alert_id = alert_response.json()["id"]
    acknowledged = api_client.post(
        f"/api/v1/alerts/{alert_id}/acknowledge",
        json={"acknowledged_by": "test-clinician"},
    )
    assert acknowledged.status_code == 200, acknowledged.text
    alert = acknowledged.json()
    assert alert["created_at"].endswith("+00:00")
    assert alert["updated_at"].endswith("+00:00")
    assert alert["acknowledged_at"].endswith("+00:00")

    handover_response = api_client.post(
        "/api/v1/handovers/generate",
        json={
            "patient_id": patient["id"],
            "outgoing_staff_id": "RN-OUT",
            "incoming_staff_id": "RN-IN",
        },
    )
    assert handover_response.status_code == 200, handover_response.text
    handover = handover_response.json()
    assert handover["created_at"].endswith("+00:00")
    assert handover["summary_data"]["generated_at"].endswith("+00:00")
    patient_summary = handover["summary_data"]["patients"][0]
    assert patient_summary["latest_observation"]["recorded_at"].endswith("+00:00")
    assert all(
        event["occurred_at"].endswith("+00:00")
        for event in patient_summary["recent_events"]
    )

    completed = api_client.post(
        f"/api/v1/handovers/{handover['id']}/receipt",
        json={"received_by": "RN-IN"},
    )
    assert completed.status_code == 200, completed.text
    assert completed.json()["completed_at"].endswith("+00:00")

    research = api_client.get(
        f"/api/v1/patients/{patient['id']}/research-assessment?window_hours=24"
    )
    assert research.status_code == 200, research.text
    research_body = research.json()
    assert research_body["generated_at"].endswith("+00:00")
    assert research_body["window"]["start"].endswith("+00:00")
    assert research_body["window"]["end"].endswith("+00:00")
    assert research_body["latest_observation_at"].endswith("+00:00")
    assert all(
        point["t"].endswith("+00:00")
        for trend in research_body["trends"]
        for point in trend["points"]
    )

    audit_response = api_client.get("/api/v1/audit")
    assert audit_response.status_code == 200, audit_response.text
    assert audit_response.json()
    assert all(row["occurred_at"].endswith("+00:00") for row in audit_response.json())

    queued_at = utc_now() - timedelta(minutes=20)
    recorded_at = queued_at + timedelta(minutes=1)
    ist = timezone(timedelta(hours=5, minutes=30))
    sync_response = api_client.post(
        "/api/v1/sync/batch",
        json={
            "device_id": "device-timestamp-test",
            "operations": [
                {
                    "client_op_id": "aware-sync-queued-time",
                    "op_type": "observation.create",
                    "queued_at": queued_at.astimezone(ist).isoformat(),
                    "payload": {
                        "patient_id": patient["id"],
                        "recorded_at": recorded_at.astimezone(ist).isoformat(),
                        "fetal_heart_rate": 140,
                        "allow_warnings": True,
                    },
                }
            ],
        },
    )
    assert sync_response.status_code == 200, sync_response.text
    assert sync_response.json()["server_time"].endswith("+00:00")
    sync_result = sync_response.json()["results"][0]
    assert sync_result["status"] == "applied"
    synced_observation = next(
        row
        for row in api_client.get(
            f"/api/v1/patients/{patient['id']}/observations"
        ).json()
        if row["id"] == sync_result["observation_id"]
    )
    assert synced_observation["recorded_at"] == recorded_at.isoformat()
    receipt_response = api_client.get("/api/v1/sync/receipts")
    assert receipt_response.status_code == 200, receipt_response.text
    receipt = next(
        row for row in receipt_response.json() if row["client_op_id"] == "aware-sync-queued-time"
    )
    assert receipt["queued_at"] == queued_at.isoformat()
    assert receipt["processed_at"].endswith("+00:00")


def test_naive_sqlite_timestamps_are_normalized_without_changing_stored_clock(api_client):
    stored_value = datetime(2025, 3, 4, 5, 6, 7)
    patient = Patient(
        patient_identifier="MS-NAIVE-SQLITE",
        display_label="SQLite naive timestamp test",
        bed_number="LR-SQLITE",
        admission_time=stored_value,
        status="active",
        labour_stage="latent",
        gravida=1,
        para=0,
        gestational_age_weeks=39.0,
        is_synthetic=True,
    )
    with api_client.session_factory() as session:
        session.add(patient)
        session.commit()
        patient_id = patient.id
        stored_before = session.execute(
            text("SELECT admission_time FROM patients WHERE id = :patient_id"),
            {"patient_id": patient_id},
        ).scalar_one()

    response = api_client.get(f"/api/v1/patients/{patient_id}")
    assert response.status_code == 200, response.text
    assert response.json()["patient"]["admission_time"] == "2025-03-04T05:06:07+00:00"

    with api_client.session_factory() as session:
        stored_after = session.execute(
            text("SELECT admission_time FROM patients WHERE id = :patient_id"),
            {"patient_id": patient_id},
        ).scalar_one()

    assert stored_before == stored_after == "2025-03-04 05:06:07.000000"


def test_sync_handover_rejects_naive_completion_timestamp(api_client):
    response = api_client.post(
        "/api/v1/sync/batch",
        json={
            "device_id": "device-handover-time",
            "operations": [
                {
                    "client_op_id": "handover-naive-completed",
                    "op_type": "handover.create",
                    "queued_at": utc_now().isoformat(),
                    "payload": {
                        "outgoing_staff_id": "RN-OUT",
                        "incoming_staff_id": "RN-IN",
                        "summary_text": "Offline summary",
                        "completed_at": "2025-03-04T05:06:07",
                        "summary_data": {},
                    },
                }
            ],
        },
    )

    assert response.status_code == 422


def test_sync_handover_stays_unconfirmed_and_preserves_summary_timestamps_and_fields(api_client):
    patient = make_patient(api_client, identifier="MS-SYNC-HANDOVER")
    queued_at = utc_now() - timedelta(minutes=10)
    completion_in_ist = "2025-03-04T10:36:07+05:30"
    summary = {
        "generated_at": "2025-03-04T10:36:07+05:30",
        "patient_count": 1,
        "overdue_count": 0,
        "total_active_alerts": 0,
        "custom_note": "Keep this timestamp-like text: 2025-03-04T10:36:07+05:30",
        "unknown_timestamp_label": "not-a-contract-field",
        "custom_object": {"raw": "2025-03-04T10:36:07"},
        "patients": [
            {
                "patient_id": patient["id"],
                "latest_observation": {
                    "recorded_at": "2025-03-04T10:36:07+05:30",
                    "custom_measurement": "preserve",
                },
                "recent_events": [
                    {
                        "occurred_at": "2025-03-04T05:06:07Z",
                        "summary": "Event text 2025-03-04T10:36:07+05:30",
                        "custom_event_field": 17,
                    }
                ],
                "unknown_patient_field": {"value": True},
            }
        ],
    }

    response = api_client.post(
        "/api/v1/sync/batch",
        json={
            "device_id": "device-handover-time",
            "operations": [
                {
                    "client_op_id": "handover-offset-summary",
                    "op_type": "handover.create",
                    "queued_at": queued_at.isoformat(),
                    "payload": {
                        "outgoing_staff_id": "RN-OUT",
                        "incoming_staff_id": "RN-IN",
                        "summary_text": "Offline summary",
                        "completed_at": completion_in_ist,
                        "summary_data": summary,
                        "unknown_payload_field": "preserve payload extension",
                    },
                }
            ],
        },
    )
    assert response.status_code == 200, response.text
    assert response.json()["results"][0]["status"] == "applied", response.text

    handovers = api_client.get("/api/v1/handovers")
    assert handovers.status_code == 200, handovers.text
    stored = handovers.json()[0]
    assert stored["status"] == "draft"
    assert stored["completed_at"] is None
    assert stored["received_by"] is None
    assert stored["received_at"] is None
    assert stored["confirmed_snapshot"] is None
    summary_data = stored["summary_data"]
    assert summary_data["generated_at"] == "2025-03-04T05:06:07+00:00"
    patient_summary = summary_data["patients"][0]
    assert patient_summary["latest_observation"]["recorded_at"] == "2025-03-04T05:06:07+00:00"
    assert patient_summary["recent_events"][0]["occurred_at"] == "2025-03-04T05:06:07+00:00"
    assert summary_data["custom_note"] == summary["custom_note"]
    assert summary_data["unknown_timestamp_label"] == "not-a-contract-field"
    assert summary_data["custom_object"] == summary["custom_object"]
    assert patient_summary["latest_observation"]["custom_measurement"] == "preserve"
    assert patient_summary["recent_events"][0]["summary"] == summary["patients"][0]["recent_events"][0]["summary"]
    assert patient_summary["recent_events"][0]["custom_event_field"] == 17
    assert patient_summary["unknown_patient_field"] == {"value": True}


@pytest.mark.parametrize(
    "summary_data",
    [
        {"generated_at": "2025-03-04T05:06:07"},
        {"generated_at": "not-a-datetime"},
        {"patients": [{"latest_observation": {"recorded_at": "2025-03-04T05:06:07"}}]},
        {"patients": [{"latest_observation": {"recorded_at": "not-a-datetime"}}]},
        {"patients": [{"recent_events": [{"occurred_at": "2025-03-04T05:06:07"}]}]},
        {"patients": [{"recent_events": [{"occurred_at": "not-a-datetime"}]}]},
    ],
)
def test_sync_handover_rejects_naive_or_malformed_supported_summary_timestamps(
    api_client, summary_data
):
    response = api_client.post(
        "/api/v1/sync/batch",
        json={
            "device_id": "device-handover-time",
            "operations": [
                {
                    "client_op_id": f"handover-bad-summary-{len(summary_data)}",
                    "op_type": "handover.create",
                    "queued_at": utc_now().isoformat(),
                    "payload": {
                        "outgoing_staff_id": "RN-OUT",
                        "incoming_staff_id": "RN-IN",
                        "summary_text": "Offline summary",
                        "summary_data": summary_data,
                    },
                }
            ],
        },
    )

    assert response.status_code == 422


def test_sync_handover_rejects_malformed_completion_timestamp(api_client):
    response = api_client.post(
        "/api/v1/sync/batch",
        json={
            "device_id": "device-handover-time",
            "operations": [
                {
                    "client_op_id": "handover-malformed-completed",
                    "op_type": "handover.create",
                    "queued_at": utc_now().isoformat(),
                    "payload": {
                        "outgoing_staff_id": "RN-OUT",
                        "incoming_staff_id": "RN-IN",
                        "summary_text": "Offline summary",
                        "completed_at": "not-a-datetime",
                        "summary_data": {},
                    },
                }
            ],
        },
    )

    assert response.status_code == 422


def test_naive_sqlite_observation_and_event_timestamps_are_normalized_in_memory(api_client):
    stored_value = datetime(2025, 3, 4, 5, 6, 7)
    patient = Patient(
        patient_identifier="MS-NAIVE-RELATED",
        display_label="Related SQLite timestamp test",
        bed_number="LR-RELATED",
        admission_time=stored_value,
        status="active",
        labour_stage="latent",
        gravida=1,
        para=0,
        gestational_age_weeks=39.0,
        is_synthetic=True,
    )
    with api_client.session_factory() as session:
        session.add(patient)
        session.commit()
        patient_id = patient.id
        observation = Observation(
            patient_id=patient_id,
            recorded_at=stored_value,
            fetal_heart_rate=140,
            is_synthetic=True,
        )
        event = ClinicalEvent(
            patient_id=patient_id,
            event_type="timestamp_test",
            summary="Naive SQLite timestamp",
            occurred_at=stored_value,
            is_synthetic=True,
        )
        session.add_all([observation, event])
        session.commit()
        observation_id = observation.id
        event_id = event.id
        stored_observation_before = session.execute(
            text("SELECT recorded_at FROM observations WHERE id = :record_id"),
            {"record_id": observation_id},
        ).scalar_one()
        stored_event_before = session.execute(
            text("SELECT occurred_at FROM clinical_events WHERE id = :record_id"),
            {"record_id": event_id},
        ).scalar_one()

    observations_response = api_client.get(f"/api/v1/patients/{patient_id}/observations")
    timeline_response = api_client.get(f"/api/v1/patients/{patient_id}/timeline")
    assert observations_response.status_code == 200, observations_response.text
    assert timeline_response.status_code == 200, timeline_response.text
    observation_json = next(
        item for item in observations_response.json() if item["id"] == observation_id
    )
    event_json = next(item for item in timeline_response.json() if item["id"] == event_id)
    assert observation_json["recorded_at"] == "2025-03-04T05:06:07+00:00"
    assert event_json["occurred_at"] == "2025-03-04T05:06:07+00:00"

    with api_client.session_factory() as session:
        stored_observation = session.execute(
            text("SELECT recorded_at FROM observations WHERE id = :record_id"),
            {"record_id": observation_id},
        ).scalar_one()
        stored_event = session.execute(
            text("SELECT occurred_at FROM clinical_events WHERE id = :record_id"),
            {"record_id": event_id},
        ).scalar_one()

    expected_stored = "2025-03-04 05:06:07.000000"
    assert stored_observation_before == stored_observation == expected_stored
    assert stored_event_before == stored_event == expected_stored
