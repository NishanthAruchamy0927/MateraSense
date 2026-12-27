import uuid
from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from app.core.database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def new_uuid() -> str:
    return str(uuid.uuid4())


class Patient(Base):
    __tablename__ = "patients"

    id = Column(String(36), primary_key=True, default=new_uuid)
    patient_identifier = Column(String(40), unique=True, nullable=False, index=True)
    display_label = Column(String(120), nullable=False)
    bed_number = Column(String(24), nullable=False, index=True)
    admission_time = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    status = Column(String(24), nullable=False, default="active", index=True)  # active | discharged
    labour_stage = Column(String(32), nullable=False, default="latent")  # latent | active_first | second_stage | postpartum
    gravida = Column(Integer, nullable=False, default=1)
    para = Column(Integer, nullable=False, default=0)
    gestational_age_weeks = Column(Float, nullable=False, default=39.0)
    risk_notes = Column(Text, nullable=True)
    is_synthetic = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    observations = relationship(
        "Observation",
        back_populates="patient",
        cascade="all, delete-orphan",
        order_by="Observation.recorded_at.desc()",
    )
    alerts = relationship(
        "Alert",
        back_populates="patient",
        cascade="all, delete-orphan",
        order_by="Alert.created_at.desc()",
    )
    clinical_events = relationship(
        "ClinicalEvent",
        back_populates="patient",
        cascade="all, delete-orphan",
        order_by="ClinicalEvent.occurred_at.desc()",
    )
    follow_up_tasks = relationship(
        "FollowUpTask",
        back_populates="patient",
        cascade="all, delete-orphan",
        order_by="FollowUpTask.due_at.asc()",
    )
    uploaded_signals = relationship(
        "UploadedSignal",
        back_populates="patient",
        cascade="all, delete-orphan",
        order_by="UploadedSignal.created_at.desc()",
    )


class Observation(Base):
    __tablename__ = "observations"

    id = Column(String(36), primary_key=True, default=new_uuid)
    config_version = Column(Integer, nullable=True)  # validation-threshold version applied (NULL = pre-versioning)
    patient_id = Column(String(36), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    recorded_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, index=True)

    fetal_heart_rate = Column(Integer, nullable=True)
    maternal_pulse = Column(Integer, nullable=True)
    systolic_bp = Column(Integer, nullable=True)
    diastolic_bp = Column(Integer, nullable=True)
    temperature_c = Column(Float, nullable=True)
    contractions_per_10min = Column(Integer, nullable=True)
    contraction_duration_sec = Column(Integer, nullable=True)
    cervical_dilation_cm = Column(Float, nullable=True)
    amniotic_fluid = Column(String(40), nullable=True)  # intact | clear | meconium_stained | blood_stained | absent
    maternal_symptoms = Column(JSON, nullable=False, default=list)
    clinician_notes = Column(Text, nullable=True)

    data_quality_status = Column(String(24), nullable=False, default="valid")  # valid | warning | corrected
    validation_warnings = Column(JSON, nullable=False, default=list)
    is_correction = Column(Boolean, nullable=False, default=False)
    corrects_observation_id = Column(String(36), ForeignKey("observations.id"), nullable=True)
    correction_reason = Column(Text, nullable=True)
    recorded_by = Column(String(64), nullable=False, default="demo_clinician")
    is_synthetic = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)

    patient = relationship("Patient", back_populates="observations")


class Alert(Base):
    __tablename__ = "alerts"

    id = Column(String(36), primary_key=True, default=new_uuid)
    config_version = Column(Integer, nullable=True)  # threshold version in force when the rule fired (NULL = pre-versioning)
    patient_id = Column(String(36), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    observation_id = Column(String(36), ForeignKey("observations.id", ondelete="SET NULL"), nullable=True)
    category = Column(String(48), nullable=False, index=True)
    severity = Column(String(24), nullable=False, index=True)  # critical | high | medium | low
    triggering_observation = Column(Text, nullable=False)
    explanation = Column(Text, nullable=False)
    rule_metadata = Column(JSON, nullable=False, default=dict)
    status = Column(String(24), nullable=False, default="active", index=True)  # active | acknowledged | resolved
    escalation_level = Column(Integer, nullable=False, default=0)
    acknowledged_by = Column(String(64), nullable=True)
    acknowledged_at = Column(DateTime(timezone=True), nullable=True)
    resolved_by = Column(String(64), nullable=True)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    resolution_notes = Column(Text, nullable=True)
    is_synthetic = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, index=True)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    patient = relationship("Patient", back_populates="alerts")


class ClinicalEvent(Base):
    __tablename__ = "clinical_events"

    id = Column(String(36), primary_key=True, default=new_uuid)
    patient_id = Column(String(36), ForeignKey("patients.id", ondelete="CASCADE"), nullable=False, index=True)
    event_type = Column(String(48), nullable=False, index=True)
    summary = Column(Text, nullable=False)
    details = Column(JSON, nullable=False, default=dict)
    actor = Column(String(64), nullable=False, default="system")
    occurred_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, index=True)
    is_synthetic = Column(Boolean, nullable=False, default=True)

    patient = relationship("Patient", back_populates="clinical_events")


class FollowUpTask(Base):
    __tablename__ = "follow_up_tasks"

    id = Column(String(36), primary_key=True, default=new_uuid)
    patient_id = Column(String(36), ForeignKey("patients.id", ondelete="CASCADE"), nullable=True, index=True)
    alert_id = Column(String(36), ForeignKey("alerts.id", ondelete="SET NULL"), nullable=True, index=True)
    title = Column(String(160), nullable=False)
    description = Column(Text, nullable=True)
    owner = Column(String(64), nullable=False, default="demo_clinician")
    status = Column(String(24), nullable=False, default="open", index=True)  # open | completed | cancelled
    due_at = Column(DateTime(timezone=True), nullable=True, index=True)
    source_type = Column(String(32), nullable=False, default="manual")
    source_id = Column(String(36), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    completed_by = Column(String(64), nullable=True)
    is_synthetic = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    patient = relationship("Patient", back_populates="follow_up_tasks")


class Handover(Base):
    __tablename__ = "handovers"

    id = Column(String(36), primary_key=True, default=new_uuid)
    patient_id = Column(String(36), ForeignKey("patients.id", ondelete="SET NULL"), nullable=True)
    scope = Column(String(24), nullable=False, default="ward")  # ward | patient
    outgoing_staff_id = Column(String(64), nullable=False)
    incoming_staff_id = Column(String(64), nullable=False)
    status = Column(String(24), nullable=False, default="draft")  # draft | completed
    summary_text = Column(Text, nullable=False)
    summary_data = Column(JSON, nullable=False, default=dict)
    confirmed_snapshot = Column(JSON, nullable=True)
    received_by = Column(String(64), nullable=True)
    received_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, index=True)
    is_synthetic = Column(Boolean, nullable=False, default=True)


class UploadedSignal(Base):
    __tablename__ = "uploaded_signals"

    id = Column(String(36), primary_key=True, default=new_uuid)
    patient_id = Column(String(36), ForeignKey("patients.id", ondelete="SET NULL"), nullable=True, index=True)
    original_filename = Column(String(255), nullable=False)
    stored_filename = Column(String(255), nullable=False)
    content_type = Column(String(100), nullable=False)
    file_size_bytes = Column(Integer, nullable=False)
    extraction_status = Column(String(32), nullable=False, default="pending_algorithm")
    status_message = Column(
        String(255),
        nullable=False,
        default="Image received — extraction algorithm pending.",
    )
    signal_quality_score = Column(Float, nullable=True)
    confidence_score = Column(Float, nullable=True)
    uncertainty_note = Column(
        Text,
        nullable=False,
        default="Automated CTG digitization is not implemented in Phase 1; manual verification required.",
    )
    extracted_values = Column(JSON, nullable=False, default=dict)
    is_synthetic = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, index=True)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)

    patient = relationship("Patient", back_populates="uploaded_signals")


class SystemSetting(Base):
    __tablename__ = "system_settings"

    key = Column(String(64), primary_key=True)
    value_json = Column(JSON, nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, onupdate=utc_now)


class ConfigVersion(Base):
    """Append-only history of threshold configuration. Version 0 is the built-in default (no row)."""

    __tablename__ = "config_versions"

    version = Column(Integer, primary_key=True, autoincrement=True)
    previous_version = Column(Integer, nullable=True)  # 0/None = built-in defaults
    config = Column(JSON, nullable=False)  # full effective configuration at this version
    config_sha256 = Column(String(64), nullable=False)
    changed_by = Column(String(64), nullable=False, default="unknown")  # self-declared, not authenticated
    reason = Column(String(300), nullable=True)
    change_kind = Column(String(16), nullable=False, default="update")  # update | reset
    changed_fields = Column(JSON, nullable=False, default=list)
    operation_id = Column(String(64), nullable=True)
    effective_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)


class AuditLog(Base):
    """System-level audit trail of mutating actions (who/what/when/outcome). No clinical payloads."""

    __tablename__ = "audit_log"

    id = Column(String(36), primary_key=True, default=new_uuid)
    occurred_at = Column(DateTime(timezone=True), nullable=False, default=utc_now, index=True)
    actor = Column(String(64), nullable=False, default="unknown")
    action = Column(String(96), nullable=False, index=True)
    entity_type = Column(String(48), nullable=True)
    entity_id = Column(String(64), nullable=True)
    outcome = Column(String(24), nullable=False, default="success")  # success | rejected | conflict | error
    details = Column(JSON, nullable=False, default=dict)
    # --- audit v2 (additive; NULL for rows written before the upgrade) ---
    operation_id = Column(String(64), nullable=True, index=True)  # correlates all rows of one request / sync op
    source = Column(String(24), nullable=True)  # api | offline_sync | system
    actor_identity = Column(String(24), nullable=True)  # self_declared (no authenticated identity exists)
    before_values = Column(JSON, nullable=True)  # allow-listed, minimised fields only
    after_values = Column(JSON, nullable=True)
    schema_version = Column(Integer, nullable=True)


class SyncReceipt(Base):
    """Idempotency record for offline-queued operations (one row per client operation id)."""

    __tablename__ = "sync_receipts"
    __table_args__ = (
        CheckConstraint(
            "op_type NOT IN ('observation.create', 'observation.correct') "
            "OR status != 'applied' OR observation_id IS NOT NULL",
            name="ck_sync_receipt_applied_observation_link",
        ),
    )

    client_op_id = Column(String(64), primary_key=True)
    device_id = Column(String(64), nullable=False, default="unknown")
    op_type = Column(String(48), nullable=False)
    status = Column(String(24), nullable=False)  # applied | conflict | rejected
    result = Column(JSON, nullable=False, default=dict)
    observation_id = Column(
        String(36), ForeignKey("observations.id", ondelete="RESTRICT"), nullable=True, index=True
    )
    queued_at = Column(DateTime(timezone=True), nullable=True)
    processed_at = Column(DateTime(timezone=True), nullable=False, default=utc_now)
    payload_version = Column(Integer, nullable=True)
    payload_hash = Column(String(64), nullable=True, index=True)
    received_at = Column(DateTime(timezone=True), nullable=True)
