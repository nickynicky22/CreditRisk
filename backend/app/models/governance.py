import uuid
from sqlalchemy import Column, String, Boolean, BigInteger, DateTime, Date, Numeric, Integer, ForeignKey, Text, func, UniqueConstraint, Index
from sqlalchemy.dialects.postgresql import UUID, JSONB

from app.database import Base


class Model(Base):
    __tablename__ = "models"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_name = Column(String(100), nullable=False, unique=True)
    model_purpose = Column(String(30), nullable=False)
    model_family = Column(String(50))
    status = Column(String(20), nullable=False, default="developpement")
    created_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ModelVersion(Base):
    __tablename__ = "model_versions"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_id = Column(UUID(as_uuid=True), ForeignKey("models.id", ondelete="CASCADE"), nullable=False)
    version_label = Column(String(30), nullable=False)
    training_dataset_reference = Column(String(200))
    training_period_start = Column(Date)
    training_period_end = Column(Date)
    feature_list = Column(JSONB)
    hyperparameters = Column(JSONB)

    auc_roc = Column(Numeric(6, 4))
    gini_coefficient = Column(Numeric(6, 4))
    ks_statistic = Column(Numeric(6, 4))
    precision_score = Column(Numeric(6, 4))
    recall_score = Column(Numeric(6, 4))
    f1_score = Column(Numeric(6, 4))
    calibration_error = Column(Numeric(6, 4))
    brier_score = Column(Numeric(6, 4))
    lift_score = Column(Numeric(6, 4))

    validated_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    validation_status = Column(String(20), nullable=False, default="en_attente")
    approved_by_committee = Column(Boolean, nullable=False, default=False)
    deployed_at = Column(DateTime(timezone=True))
    retired_at = Column(DateTime(timezone=True))
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (UniqueConstraint("model_id", "version_label", name="uq_model_version_label"),)


class ModelMonitoring(Base):
    __tablename__ = "model_monitoring"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_version_id = Column(UUID(as_uuid=True), ForeignKey("model_versions.id", ondelete="CASCADE"), nullable=False)
    monitoring_date = Column(Date, nullable=False)
    population_stability_index = Column(Numeric(6, 4))
    characteristic_stability_index = Column(Numeric(6, 4))
    feature_drift_detected = Column(Boolean, nullable=False, default=False)
    performance_degradation_detected = Column(Boolean, nullable=False, default=False)
    current_auc_roc = Column(Numeric(6, 4))
    predictions_count_period = Column(Integer, nullable=False, default=0)
    actual_default_rate_period = Column(Numeric(6, 4))
    predicted_default_rate_period = Column(Numeric(6, 4))
    alert_triggered = Column(Boolean, nullable=False, default=False)
    alert_notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class ModelPrediction(Base):
    __tablename__ = "model_predictions"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_version_id = Column(UUID(as_uuid=True), ForeignKey("model_versions.id"), nullable=False)
    loan_application_id = Column(UUID(as_uuid=True))
    customer_id = Column(UUID(as_uuid=True), ForeignKey("customers.id"), nullable=False)
    prediction_type = Column(String(20), nullable=False)
    prediction_value = Column(Numeric(14, 4), nullable=False)
    prediction_reference_id = Column(UUID(as_uuid=True))
    predicted_at = Column(DateTime(timezone=True), server_default=func.now())


class FairnessAuditResult(Base):
    __tablename__ = "fairness_audit_results"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_version_id = Column(UUID(as_uuid=True), ForeignKey("model_versions.id", ondelete="CASCADE"), nullable=False)
    audit_date = Column(Date, nullable=False)
    protected_dimension = Column(String(50), nullable=False)
    group_a_label = Column(String(100))
    group_b_label = Column(String(100))
    approval_rate_group_a = Column(Numeric(6, 4))
    approval_rate_group_b = Column(Numeric(6, 4))
    default_rate_group_a = Column(Numeric(6, 4))
    default_rate_group_b = Column(Numeric(6, 4))
    disparate_impact_ratio = Column(Numeric(6, 4))
    is_within_fairness_threshold = Column(Boolean, nullable=False)
    reviewed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id = Column(BigInteger, primary_key=True)
    table_name = Column(String(100), nullable=False)
    record_id = Column(UUID(as_uuid=True), nullable=False)
    action = Column(String(20), nullable=False)
    performed_by = Column(UUID(as_uuid=True), ForeignKey("users.id"))
    old_values = Column(JSONB)
    new_values = Column(JSONB)
    performed_at = Column(DateTime(timezone=True), server_default=func.now())
    # LOT 5B — chaînage d'intégrité (journal non modifiable).
    chain_sequence = Column(BigInteger, nullable=True, index=True)
    prev_hash = Column(String(64), nullable=True)
    entry_hash = Column(String(64), nullable=True, index=True)

    __table_args__ = (
        Index("ix_audit_logs_performed_at", "performed_at"),
        Index("ix_audit_logs_record", "table_name", "record_id"),
    )


class ModelApproval(Base):
    __tablename__ = "model_approvals"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_version_id = Column(UUID(as_uuid=True), ForeignKey("model_versions.id", ondelete="CASCADE"), nullable=False)
    approved_by = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    approval_role = Column(String(30), nullable=False, default="credit_committee")
    approval_notes = Column(Text)
    approved_at = Column(DateTime(timezone=True), server_default=func.now())


class DataQualityCheck(Base):
    __tablename__ = "data_quality_checks"
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    table_name = Column(String(100), nullable=False)
    check_date = Column(Date, nullable=False)
    completeness_rate = Column(Numeric(6, 4))
    freshness_hours = Column(Numeric(10, 2))
    consistency_issues_count = Column(Integer, nullable=False, default=0)
    duplicate_records_count = Column(Integer, nullable=False, default=0)
    notes = Column(Text)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
