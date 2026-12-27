from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from typing import Annotated
from pydantic import BaseModel, Field, StrictInt, field_serializer, field_validator

from app.core.time_utils import require_aware_utc, utc_isoformat


LabourStage = Literal["latent", "active_first", "second_stage", "postpartum"]
PatientStatus = Literal["active", "discharged"]
AmnioticFluidType = Literal["intact", "clear", "meconium_stained", "blood_stained", "absent"]
AlertCategory = Literal[
    "critical_review",
    "urgent_review",
    "observation_overdue",
    "data_quality_warning",
    "labour_progression_concern",
]
AlertSeverity = Literal["critical", "high", "medium", "low"]
AlertStatus = Literal["active", "acknowledged", "resolved"]


class UtcSerializationModel(BaseModel):
    @field_serializer("*", when_used="json")
    def serialize_datetime_as_utc(self, value: Any) -> Any:
        if isinstance(value, datetime):
            return utc_isoformat(value)
        return value


class PatientBase(UtcSerializationModel):
    patient_identifier: str = Field(..., min_length=2, max_length=40)
    display_label: str = Field(..., min_length=2, max_length=120)
    bed_number: str = Field(..., min_length=1, max_length=24)
    admission_time: Optional[datetime] = None
    status: PatientStatus = "active"
    labour_stage: LabourStage = "latent"
    gravida: int = Field(default=1, ge=1, le=20)
    para: int = Field(default=0, ge=0, le=20)
    gestational_age_weeks: float = Field(default=39.0, ge=20.0, le=45.0)
    risk_notes: Optional[str] = None
    is_synthetic: bool = True


class PatientCreate(PatientBase):
    @field_validator("admission_time")
    @classmethod
    def normalize_admission_time(cls, value: Optional[datetime]) -> Optional[datetime]:
        return require_aware_utc(value)


class PatientUpdate(BaseModel):
    display_label: Optional[str] = Field(default=None, min_length=2, max_length=120)
    bed_number: Optional[str] = Field(default=None, min_length=1, max_length=24)
    admission_time: Optional[datetime] = None
    status: Optional[PatientStatus] = None
    labour_stage: Optional[LabourStage] = None
    gravida: Optional[int] = Field(default=None, ge=1, le=20)
    para: Optional[int] = Field(default=None, ge=0, le=20)
    gestational_age_weeks: Optional[float] = Field(default=None, ge=20.0, le=45.0)
    risk_notes: Optional[str] = None

    @field_validator("admission_time")
    @classmethod
    def normalize_admission_time(cls, value: Optional[datetime]) -> Optional[datetime]:
        return require_aware_utc(value)


class PatientOut(PatientBase):
    id: str
    admission_time: datetime
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ValidationIssue(BaseModel):
    field: str
    code: str
    reason: str
    suggested_correction: str


class ValidationResult(BaseModel):
    is_valid: bool
    status: Literal["valid", "warning", "rejected"]
    errors: List[ValidationIssue] = Field(default_factory=list)
    warnings: List[ValidationIssue] = Field(default_factory=list)


class ObservationCreate(BaseModel):
    recorded_at: Optional[datetime] = None
    fetal_heart_rate: Optional[StrictInt] = None
    maternal_pulse: Optional[StrictInt] = None
    systolic_bp: Optional[StrictInt] = None
    diastolic_bp: Optional[StrictInt] = None
    temperature_c: Optional[Annotated[float, Field(strict=True, allow_inf_nan=False)]] = None
    contractions_per_10min: Optional[StrictInt] = None
    contraction_duration_sec: Optional[StrictInt] = None
    cervical_dilation_cm: Optional[Annotated[float, Field(strict=True, allow_inf_nan=False)]] = None
    amniotic_fluid: Optional[AmnioticFluidType] = None
    maternal_symptoms: List[str] = Field(default_factory=list)
    clinician_notes: Optional[str] = Field(default=None, max_length=4000)
    recorded_by: str = Field(default="demo_clinician", min_length=2, max_length=64)
    allow_warnings: bool = False  # fail-closed: warnings must be explicitly confirmed
    is_synthetic: Literal[True] = True

    model_config = {"extra": "forbid"}

    @field_validator("recorded_at", mode="before")
    @classmethod
    def reject_non_datetime_timestamp_types(cls, value: Any) -> Any:
        if value is not None and not isinstance(value, (datetime, str)):
            raise ValueError("Observation timestamp must be an ISO datetime string.")
        return value

    @field_validator("recorded_at")
    @classmethod
    def normalize_recorded_at(cls, value: Optional[datetime]) -> Optional[datetime]:
        return require_aware_utc(value)


class ObservationCorrectionCreate(ObservationCreate):
    correction_reason: str = Field(..., min_length=3, max_length=500)


class ObservationOut(UtcSerializationModel):
    id: str
    patient_id: str
    recorded_at: datetime
    fetal_heart_rate: Optional[int]
    maternal_pulse: Optional[int]
    systolic_bp: Optional[int]
    diastolic_bp: Optional[int]
    temperature_c: Optional[float]
    contractions_per_10min: Optional[int]
    contraction_duration_sec: Optional[int]
    cervical_dilation_cm: Optional[float]
    amniotic_fluid: Optional[str]
    maternal_symptoms: List[str]
    clinician_notes: Optional[str]
    data_quality_status: str
    validation_warnings: List[Dict[str, Any]]
    is_correction: bool
    corrects_observation_id: Optional[str]
    correction_reason: Optional[str]
    recorded_by: str
    is_synthetic: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class ObservationSubmitResponse(BaseModel):
    observation: ObservationOut
    validation: ValidationResult
    generated_alerts: List["AlertOut"]


class AlertCreate(BaseModel):
    patient_id: str
    observation_id: Optional[str] = None
    category: AlertCategory
    severity: AlertSeverity
    triggering_observation: str
    explanation: str


class AlertAcknowledgeRequest(BaseModel):
    acknowledged_by: str = Field(default="demo_clinician", min_length=2, max_length=64)


class AlertResolveRequest(BaseModel):
    resolved_by: str = Field(default="demo_clinician", min_length=2, max_length=64)
    resolution_notes: Optional[str] = None


class AlertEscalateRequest(BaseModel):
    actor: str = Field(default="demo_clinician", min_length=2, max_length=64)
    reason: Optional[str] = None


class AlertOut(UtcSerializationModel):
    id: str
    patient_id: str
    patient_identifier: Optional[str] = None
    bed_number: Optional[str] = None
    observation_id: Optional[str]
    category: str
    severity: str
    triggering_observation: str
    explanation: str
    rule_metadata: Dict[str, Any] = Field(default_factory=dict)
    status: str
    escalation_level: int
    acknowledged_by: Optional[str]
    acknowledged_at: Optional[datetime]
    resolved_by: Optional[str]
    resolved_at: Optional[datetime]
    resolution_notes: Optional[str]
    is_synthetic: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class ClinicalEventOut(UtcSerializationModel):
    id: str
    patient_id: str
    patient_identifier: Optional[str] = None
    bed_number: Optional[str] = None
    event_type: str
    summary: str
    details: Dict[str, Any]
    actor: str
    occurred_at: datetime
    is_synthetic: bool

    model_config = {"from_attributes": True}


class PatientSummaryRow(UtcSerializationModel):
    id: str
    patient_identifier: str
    display_label: str
    bed_number: str
    labour_stage: str
    status: str
    admission_time: datetime
    latest_fhr: Optional[int]
    latest_maternal_pulse: Optional[int]
    latest_systolic_bp: Optional[int]
    latest_diastolic_bp: Optional[int]
    latest_cervical_dilation_cm: Optional[float]
    last_observation_time: Optional[datetime]
    minutes_since_last_observation: Optional[int]
    is_overdue: bool
    overdue_threshold_minutes: int
    data_quality_status: str
    current_alert_level: Literal["critical", "review", "stable"]
    active_alert_count: int
    unacknowledged_alert_count: int
    urgency_score: int
    is_synthetic: bool


class DashboardResponse(UtcSerializationModel):
    prototype_notice: str
    generated_at: datetime
    metrics: Dict[str, int]
    patients: List[PatientSummaryRow]
    recent_events: List[ClinicalEventOut]
    fhr_trends: List[Dict[str, Any]]
    maternal_trends: List[Dict[str, Any]]


class PatientDetailResponse(BaseModel):
    patient: PatientOut
    summary: PatientSummaryRow
    observations: List[ObservationOut]
    alerts: List[AlertOut]
    events: List[ClinicalEventOut]
    signals: List["UploadedSignalOut"]


class HandoverGenerateRequest(BaseModel):
    patient_id: Optional[str] = None
    outgoing_staff_id: str = Field(..., min_length=2, max_length=64)
    incoming_staff_id: str = Field(..., min_length=2, max_length=64)
    shift_label: str = Field(default="Unspecified shift", min_length=2, max_length=80)
    handover_notes: Optional[str] = Field(default=None, max_length=2000)
    outstanding_actions: List[str] = Field(default_factory=list, max_length=20)
    save_draft: bool = True

    @field_validator("outgoing_staff_id", "incoming_staff_id", "shift_label")
    @classmethod
    def strip_required_handover_text(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("must contain at least 2 non-whitespace characters")
        return value

    @field_validator("handover_notes")
    @classmethod
    def strip_handover_notes(cls, value: Optional[str]) -> Optional[str]:
        value = value.strip() if value else None
        return value or None

    @field_validator("outstanding_actions")
    @classmethod
    def strip_outstanding_actions(cls, values: List[str]) -> List[str]:
        cleaned = [value.strip() for value in values if value.strip()]
        if any(len(value) > 300 for value in cleaned):
            raise ValueError("each action must be at most 300 characters")
        return cleaned


class HandoverCompleteRequest(BaseModel):
    outgoing_staff_id: Optional[str] = None
    incoming_staff_id: Optional[str] = None
    received_by: Optional[str] = Field(default=None, min_length=2, max_length=64)


class HandoverReceiptRequest(BaseModel):
    received_by: str = Field(..., min_length=2, max_length=64)

    @field_validator("received_by")
    @classmethod
    def strip_receipt_identity(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("must contain at least 2 non-whitespace characters")
        return value


class FollowUpTaskCreate(UtcSerializationModel):
    patient_id: Optional[str] = None
    alert_id: Optional[str] = None
    title: str = Field(..., min_length=3, max_length=160)
    description: Optional[str] = Field(default=None, max_length=1000)
    owner: str = Field(default="demo_clinician", min_length=2, max_length=64)
    due_at: Optional[datetime] = None
    source_type: Literal["manual", "alert", "observation", "handover"] = "manual"
    source_id: Optional[str] = Field(default=None, max_length=36)


class FollowUpTaskComplete(UtcSerializationModel):
    completed_by: str = Field(default="demo_clinician", min_length=2, max_length=64)


class FollowUpTaskOut(UtcSerializationModel):
    id: str
    patient_id: Optional[str]
    patient_identifier: Optional[str] = None
    bed_number: Optional[str] = None
    alert_id: Optional[str]
    title: str
    description: Optional[str]
    owner: str
    status: Literal["open", "completed", "cancelled"]
    due_at: Optional[datetime]
    source_type: str
    source_id: Optional[str]
    completed_at: Optional[datetime]
    completed_by: Optional[str]
    is_synthetic: bool
    created_at: datetime
    updated_at: datetime


class HandoverOut(UtcSerializationModel):
    id: str
    patient_id: Optional[str]
    scope: str
    outgoing_staff_id: str
    incoming_staff_id: str
    status: str
    summary_text: str
    summary_data: Dict[str, Any]
    confirmed_snapshot: Optional[Dict[str, Any]]
    received_by: Optional[str]
    received_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime
    is_synthetic: bool

    model_config = {"from_attributes": True}


class SignalManualCorrectionRequest(BaseModel):
    baseline_fhr: Optional[int] = Field(default=None, ge=40, le=240)
    variability_bpm: Optional[int] = Field(default=None, ge=0, le=60)
    accelerations_present: Optional[bool] = None
    decelerations_type: Optional[str] = None
    contractions_per_10min: Optional[int] = Field(default=None, ge=0, le=12)
    signal_quality_score: Optional[float] = Field(default=None, ge=0.0, le=1.0)
    manual_notes: Optional[str] = None
    corrected_by: str = "demo_clinician"


class UploadedSignalOut(UtcSerializationModel):
    id: str
    patient_id: Optional[str]
    original_filename: str
    stored_filename: str
    content_type: str
    file_size_bytes: int
    extraction_status: str
    status_message: str
    signal_quality_score: Optional[float]
    confidence_score: Optional[float]
    uncertainty_note: str
    extracted_values: Dict[str, Any]
    image_url: str
    is_synthetic: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class HandoverSummaryObservation(UtcSerializationModel):
    recorded_at: Optional[datetime] = None

    model_config = {"extra": "allow"}

    @field_validator("recorded_at")
    @classmethod
    def normalize_recorded_at(cls, value: Optional[datetime]) -> Optional[datetime]:
        return require_aware_utc(value)


class HandoverSummaryEvent(UtcSerializationModel):
    occurred_at: Optional[datetime] = None

    model_config = {"extra": "allow"}

    @field_validator("occurred_at")
    @classmethod
    def normalize_occurred_at(cls, value: Optional[datetime]) -> Optional[datetime]:
        return require_aware_utc(value)


class HandoverSummaryPatient(UtcSerializationModel):
    latest_observation: Optional[HandoverSummaryObservation] = None
    recent_events: Optional[List[HandoverSummaryEvent]] = None

    model_config = {"extra": "allow"}


class HandoverSummaryData(UtcSerializationModel):
    generated_at: Optional[datetime] = None
    patients: Optional[List[HandoverSummaryPatient]] = None

    model_config = {"extra": "allow"}

    @field_validator("generated_at")
    @classmethod
    def normalize_generated_at(cls, value: Optional[datetime]) -> Optional[datetime]:
        return require_aware_utc(value)


class SyncHandoverPayload(BaseModel):
    completed_at: Optional[datetime] = None
    summary_data: Optional[HandoverSummaryData] = None

    model_config = {"extra": "allow"}

    @field_validator("completed_at")
    @classmethod
    def normalize_completed_at(cls, value: Optional[datetime]) -> Optional[datetime]:
        return require_aware_utc(value)


from app.schemas.config_schema import ClinicalConfigUpdate  # noqa: E402,F401  (typed; extra keys rejected)
