"""Stage 3: typed/versioned configuration and independently hand-calculated research-assessment values."""
from datetime import timedelta

import pytest

from app.core.time_utils import utc_now
from app.models.models import Alert, AuditLog, ConfigVersion, Observation
from conftest import make_obs, make_patient


def _assess(c, pid, hours=6):
    r = c.get(f"/api/v1/patients/{pid}/research-assessment", params={"window_hours": hours})
    assert r.status_code == 200, r.text
    return r.json()


def _trend(a, key):
    return next(t for t in a["trends"] if t["parameter"] == key)


# ============================================================ configuration validation
@pytest.mark.parametrize("body", [
    {"validation": {"fhr_min_bpm": "abc"}},                       # wrong type (this one crashed observation entry before)
    {"validation": {"fhr_min_bpm": True}},                        # bool is not a number
    {"validation": {"fhr_min_bpm": 90.5}},                        # int field, fractional value
    {"validation": {"fhr_min_bpm": -1}},                          # below technical bound
    {"validation": {"fhr_min_bpm": 10 ** 6}},                     # above technical bound
    {"validation": {"not_a_real_key": 1}},                        # unknown key (was silently dropped)
    {"unknown_section": {"a": 1}},                                # unknown section
    {"validation": {"fhr_min_bpm": 300, "fhr_max_bpm": 200}},     # min >= max after merge
    {"demo_alerts": {"fhr_critical_low_bpm": 200, "fhr_critical_high_bpm": 50}},  # inverted band
    {"demo_alerts": {"sbp_urgent_high_mmhg": 200}},               # urgent above critical (default critical 160)
    {"validation": {"fhr_min_bpm": 90}, "reason": "x"},           # reason too short
])
def test_invalid_configuration_is_rejected_and_nothing_is_saved(api_client, body):
    c = api_client
    before = c.get("/api/v1/settings").json()
    r = c.put("/api/v1/settings", json=body)
    assert r.status_code == 422, r.text
    assert c.get("/api/v1/settings").json() == before
    with c.session_factory() as s:
        assert s.query(ConfigVersion).count() == 0
        assert s.query(AuditLog).filter(AuditLog.action == "settings.update").count() == 0


def test_rejected_config_cannot_break_observation_entry(api_client):
    c = api_client
    p = make_patient(c, hours_ago=8)
    c.put("/api/v1/settings", json={"validation": {"fhr_min_bpm": "abc"}})
    make_obs(c, p["id"])  # would have raised TypeError (HTTP 500) on the original code


def test_valid_update_creates_version_with_provenance(api_client):
    c = api_client
    r = c.put("/api/v1/settings", json={"demo_alerts": {"fhr_urgent_low_bpm": 112}, "reason": "unit test change"},
              headers={"X-Actor": "researcher.a"})
    assert r.status_code == 200 and r.json()["demo_alerts"]["fhr_urgent_low_bpm"] == 112
    h = c.get("/api/v1/settings/history").json()
    assert h["current_version"] == 1
    v = h["versions"][0]
    assert v["version"] == 1 and v["previous_version"] == 0 and v["change_kind"] == "update"
    assert v["changed_by"] == "researcher.a" and v["reason"] == "unit test change"
    assert v["changed_fields"] == ["demo_alerts.fhr_urgent_low_bpm"] and len(v["config_sha256"]) == 64
    assert v["operation_id"]
    with c.session_factory() as s:
        a = s.query(AuditLog).filter(AuditLog.action == "settings.update").one()
        assert a.operation_id == v["operation_id"] and a.details["config_version"] == 1
        assert a.before_values == {"demo_alerts": {"fhr_urgent_low_bpm": 110}}
        assert a.after_values == {"demo_alerts": {"fhr_urgent_low_bpm": 112}}


def test_chain_of_versions_noop_and_reset(api_client):
    c = api_client
    c.put("/api/v1/settings", json={"validation": {"max_future_minutes": 6}})
    c.put("/api/v1/settings", json={"validation": {"max_future_minutes": 6}})   # no-op: no new version
    c.put("/api/v1/settings", json={"validation": {"max_future_minutes": 7}})
    c.post("/api/v1/settings/reset")
    h = c.get("/api/v1/settings/history").json()
    assert h["current_version"] == 3
    vs = {v["version"]: v for v in h["versions"]}
    assert [vs[i]["previous_version"] for i in (1, 2, 3)] == [0, 1, 2]
    assert vs[3]["change_kind"] == "reset" and vs[3]["changed_fields"] == ["validation.max_future_minutes"]
    assert vs[1]["config_sha256"] != vs[2]["config_sha256"]
    # hash is a function of content only: reset returns to the default hash
    from app.core.config import DEFAULT_CLINICAL_CONFIG
    from app.services.config_service import config_hash
    assert vs[3]["config_sha256"] == config_hash(DEFAULT_CLINICAL_CONFIG)


def test_observations_and_alerts_are_stamped_with_the_threshold_version(api_client):
    c = api_client
    p = make_patient(c, hours_ago=8)
    o0 = make_obs(c, p["id"], minutes_ago=30, fetal_heart_rate=95)       # default config: version 0
    c.put("/api/v1/settings", json={"demo_alerts": {"fhr_critical_low_bpm": 90, "fhr_urgent_low_bpm": 100}, "reason": "tighten"})
    o1 = make_obs(c, p["id"], minutes_ago=10, fetal_heart_rate=95)       # version 1
    with c.session_factory() as s:
        assert s.get(Observation, o0["observation"]["id"]).config_version == 0
        assert s.get(Observation, o1["observation"]["id"]).config_version == 1
        stamped = {a.observation_id: a.config_version for a in s.query(Alert).all()}
    assert stamped[o0["observation"]["id"]] == 0
    assert stamped[o1["observation"]["id"]] == 1


def test_config_history_survives_reset_and_is_append_only(api_client):
    c = api_client
    c.put("/api/v1/settings", json={"validation": {"max_future_minutes": 9}})
    c.post("/api/v1/settings/reset")
    with c.session_factory() as s:
        assert s.query(ConfigVersion).count() == 2   # reset never deletes history


# ============================================================ research assessment: hand-calculated numerics
def _series(c, pid, points, attr="fetal_heart_rate", **extra):
    """points = [(minutes_ago, value)] recorded via the API."""
    for minutes_ago, value in points:
        make_obs(c, pid, minutes_ago=minutes_ago, **{attr: value}, **extra)


def test_slope_regular_sampling_hand_calculated(api_client):
    c = api_client
    p = make_patient(c, hours_ago=8)
    # 5 obs, hourly, +2 bpm/hour exactly -> OLS slope = 2.0 (hand-checkable)
    _series(c, p["id"], [(300, 140), (240, 142), (180, 144), (120, 146), (60, 148)])
    t = _trend(_assess(c, p["id"]), "fetal_heart_rate")
    assert t["n"] == 5 and t["slope_per_hour"] == 2.0 and t["change"] == 8.0
    assert (t["first"], t["last"], t["minimum"], t["maximum"]) == (140.0, 148.0, 140.0, 148.0)


def test_slope_irregular_sampling_hand_calculated(api_client):
    c = api_client
    p = make_patient(c, hours_ago=8)
    # minutes_ago 340,280,160,10 -> x = 0, 1, 3, 5.5 h ; y = 110,112,113,120
    # mean x = 2.375, mean y = 113.75 ; sum(dx*dy) = 30.375 ; sum(dx^2) = 17.6875 ; slope = 1.717314... -> 1.717
    _series(c, p["id"], [(340, 110), (280, 112), (160, 113), (10, 120)])
    t = _trend(_assess(c, p["id"]), "fetal_heart_rate")
    assert t["slope_per_hour"] == pytest.approx(1.717, abs=0.001)


def test_slope_known_four_point_example(api_client):
    c = api_client
    p = make_patient(c, hours_ago=8)
    # hours 0,1,2,3 ; values 1,3,2,5 (offset by 140) -> hand-calculated slope 5.5/5 = 1.1
    _series(c, p["id"], [(240, 141), (180, 143), (120, 142), (60, 145)])
    assert _trend(_assess(c, p["id"]), "fetal_heart_rate")["slope_per_hour"] == pytest.approx(1.1, abs=0.001)


def test_outlier_is_reported_descriptively_not_filtered(api_client):
    c = api_client
    p = make_patient(c, hours_ago=8)
    _series(c, p["id"], [(240, 140), (180, 140), (120, 200), (60, 140), (30, 140)][:4] + [(0.5, 140)])
    t = _trend(_assess(c, p["id"]), "fetal_heart_rate")
    assert t["maximum"] == 200.0 and t["minimum"] == 140.0   # outlier visible, not hidden
    assert t["n"] == 5


def test_fewer_than_three_points_reports_insufficient_data(api_client):
    c = api_client
    p = make_patient(c, hours_ago=8)
    _series(c, p["id"], [(120, 140), (60, 142)])
    t = _trend(_assess(c, p["id"]), "fetal_heart_rate")
    assert t["insufficient_data"] is True and "slope_per_hour" not in t


def test_parameter_coverage_counts_missing_values(api_client):
    c = api_client
    p = make_patient(c, hours_ago=8)
    for m, temp in ((200, 36.8), (150, None), (100, 37.0), (50, None)):
        extra = {"temperature_c": temp} if temp is not None else {}
        make_obs(c, p["id"], minutes_ago=m, fetal_heart_rate=140 + m // 50, **extra)
    cov = _assess(c, p["id"])["data_completeness"]["parameter_coverage"]
    assert cov["temperature_c"] == {"label": "Temperature", "recorded": 2, "of": 4, "missing": 2}
    assert cov["fetal_heart_rate"]["recorded"] == 4 and cov["maternal_pulse"]["recorded"] == 0


def test_gaps_are_computed_against_the_configured_interval(api_client):
    c = api_client
    p = make_patient(c, stage="latent", hours_ago=8)            # latent interval default = 60 min (config overdue_latent_minutes)
    _series(c, p["id"], [(300, 140), (290, 141), (100, 142)])
    d = _assess(c, p["id"])["data_completeness"]
    assert d["expected_interval_minutes"] == 60
    mins = [(g["minutes"], g["open_ended"]) for g in d["gaps"]]
    # 290->100 = 190 min (closed); 100->now = 100 min (open-ended); 300->290 = 10 min is below the interval
    assert [m for m, _ in mins] == pytest.approx([190, 100], abs=1) and [o for _, o in mins] == [False, True]


def test_active_stage_uses_the_active_interval_and_empty_window_is_one_open_gap(api_client):
    c = api_client
    p = make_patient(c, stage="active_first", hours_ago=8)      # active interval default = 30 min
    d = _assess(c, p["id"])["data_completeness"]
    assert d["expected_interval_minutes"] == 30 and d["expected_observations"] == 12   # 360 // 30
    assert len(d["gaps"]) == 1 and d["gaps"][0]["open_ended"] is True and d["gaps"][0]["minutes"] == pytest.approx(360, abs=1)


def test_rule_trace_boundaries_follow_the_operators_exactly(api_client):
    c = api_client
    # defaults: critical_low 100 '<', urgent_low 110 '<', urgent_high 160 '>', critical_high 175 '>'
    expected = {  # fhr -> (critical_low, urgent_low, urgent_high, critical_high)  [hand-derived from the operators]
        99: (True, True, False, False), 100: (False, True, False, False), 109: (False, True, False, False),
        110: (False, False, False, False), 160: (False, False, False, False), 161: (False, False, True, False),
        175: (False, False, True, False), 176: (False, False, True, True),
    }
    for i, (fhr, want) in enumerate(expected.items()):
        p = make_patient(c, identifier=f"MS-B-{i:03d}", bed=f"B{i}", hours_ago=8)
        make_obs(c, p["id"], minutes_ago=1, fetal_heart_rate=fhr)
        tr = {t["rule_key"]: t["crossed"] for t in _assess(c, p["id"])["demo_rule_trace"] if t["parameter"] == "FHR"}
        got = (tr["fhr_critical_low_bpm"], tr["fhr_urgent_low_bpm"], tr["fhr_urgent_high_bpm"], tr["fhr_critical_high_bpm"])
        assert got == want, f"FHR {fhr}: {got} != {want}"


def test_rule_trace_unevaluated_when_value_missing_and_uses_current_thresholds(api_client):
    c = api_client
    p = make_patient(c, hours_ago=8)
    make_obs(c, p["id"], minutes_ago=2, fetal_heart_rate=150, systolic_bp=140, diastolic_bp=70)
    tr = {t["rule_key"]: t for t in _assess(c, p["id"])["demo_rule_trace"]}
    assert tr["sbp_urgent_high_mmhg"]["crossed"] is True            # '>=' 140 at exactly 140
    assert tr["sbp_critical_high_mmhg"]["crossed"] is False
    assert tr["pulse_urgent_high_bpm"]["evaluated"] is False and tr["pulse_urgent_high_bpm"]["crossed"] is False
    c.put("/api/v1/settings", json={"demo_alerts": {"sbp_urgent_high_mmhg": 141}})
    tr2 = {t["rule_key"]: t for t in _assess(c, p["id"])["demo_rule_trace"]}
    assert tr2["sbp_urgent_high_mmhg"]["threshold"] == 141 and tr2["sbp_urgent_high_mmhg"]["crossed"] is False


def test_superseded_originals_are_excluded_from_descriptive_statistics(api_client):
    c = api_client
    p = make_patient(c, hours_ago=8)
    ids = [make_obs(c, p["id"], minutes_ago=m, fetal_heart_rate=v)["observation"]["id"]
           for m, v in ((180, 140), (120, 141), (60, 142))]
    r = c.post(f"/api/v1/observations/{ids[1]}/correct",
               json={"recorded_at": (utc_now() - timedelta(minutes=120)).isoformat(), "fetal_heart_rate": 150,
                     "correction_reason": "transcription", "recorded_by": "n1", "allow_warnings": True})
    assert r.status_code == 201, r.text
    a = _assess(c, p["id"])
    t = _trend(a, "fetal_heart_rate")
    assert a["window"]["observation_count"] == 3                 # 4 stored rows, 1 superseded
    assert a["data_completeness"]["superseded_excluded"] == 1
    assert [pt["v"] for pt in t["points"]] == [140, 150, 142]    # the corrected value replaces the original
