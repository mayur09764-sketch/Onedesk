from datetime import datetime, timezone

from sqlalchemy import false

from .extensions import db


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class TimestampMixin:
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)
    updated_at = db.Column(
        db.DateTime, nullable=False, default=_utcnow, onupdate=_utcnow
    )


TABLE_OPTIONS = {"mysql_charset": "utf8mb4", "mysql_collate": "utf8mb4_unicode_ci"}


class State(TimestampMixin, db.Model):
    __tablename__ = "states"
    __table_args__ = (db.UniqueConstraint("code", name="uq_states_code"), TABLE_OPTIONS)

    id = db.Column(db.Integer, primary_key=True)
    name_hi = db.Column(db.String(120), nullable=False)
    name_en = db.Column(db.String(120), nullable=False)
    code = db.Column(db.String(12), nullable=False)
    ration_info = db.relationship(
        "RationStateInfo", back_populates="state", uselist=False
    )


class RationStateInfo(TimestampMixin, db.Model):
    __tablename__ = "ration_state_info"
    __table_args__ = (
        db.UniqueConstraint("state_id", name="uq_ration_state_info_state"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    state_id = db.Column(
        db.Integer, db.ForeignKey("states.id"), nullable=False, index=True
    )
    grain_types_text = db.Column(db.Text, nullable=False)
    extra_state_scheme_text = db.Column(db.Text, nullable=False)
    ekyc_deadline_text = db.Column(db.String(255), nullable=True)
    ekyc_portal_url = db.Column(db.String(500), nullable=True)
    food_portal_url = db.Column(db.String(500), nullable=False)
    helpline_text = db.Column(db.String(255), nullable=True)
    source_url = db.Column(db.String(500), nullable=False)
    last_verified_date = db.Column(db.Date, nullable=True)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    state = db.relationship("State", back_populates="ration_info")


class RationCardType(TimestampMixin, db.Model):
    __tablename__ = "ration_card_types"
    __table_args__ = (
        db.UniqueConstraint("key", name="uq_ration_card_types_key"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(16), nullable=False)
    name_hi = db.Column(db.String(120), nullable=False)
    name_en = db.Column(db.String(120), nullable=False)
    entitlement_text = db.Column(db.Text, nullable=False)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    source_url = db.Column(db.String(500), nullable=False)


class DocumentChecklist(TimestampMixin, db.Model):
    __tablename__ = "document_checklists"
    __table_args__ = (
        db.CheckConstraint(
            "service_key IN ('new_card', 'add_member', 'remove_member', "
            "'correction', 'duplicate')",
            name="ck_document_checklists_service_key",
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    service_key = db.Column(db.String(24), nullable=False, index=True)
    state_id = db.Column(db.Integer, db.ForeignKey("states.id"), nullable=True)
    items = db.Column(db.JSON, nullable=False, default=list)
    source_url = db.Column(db.String(500), nullable=False)
    last_verified_date = db.Column(db.Date, nullable=True)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    state = db.relationship("State")


class EkycStep(TimestampMixin, db.Model):
    __tablename__ = "ekyc_steps"
    __table_args__ = (
        db.UniqueConstraint("step_order", name="uq_ekyc_steps_step_order"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    step_order = db.Column(db.Integer, nullable=False)
    text_hi = db.Column(db.Text, nullable=False)
    text_en = db.Column(db.Text, nullable=False)


class Authority(TimestampMixin, db.Model):
    __tablename__ = "authorities"
    __table_args__ = (
        db.CheckConstraint(
            "level IN ('central', 'state', 'district', 'local')",
            name="ck_authorities_level",
        ),
        db.CheckConstraint(
            "preferred_channel IN ('email', 'portal', 'post', 'in_person')",
            name="ck_authorities_preferred_channel",
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    name_hi = db.Column(db.String(255), nullable=False)
    name_en = db.Column(db.String(255), nullable=False)
    state_id = db.Column(db.Integer, db.ForeignKey("states.id"), nullable=True)
    level = db.Column(db.String(16), nullable=False)
    pio_address = db.Column(db.Text, nullable=False)
    department_type = db.Column(
        db.String(32), nullable=False, default="other", server_default="other"
    )
    city = db.Column(db.String(120), nullable=True)
    address = db.Column(db.Text, nullable=False, default="")
    email = db.Column(db.String(255), nullable=True)
    portal_url = db.Column(db.String(500), nullable=True)
    phone = db.Column(db.String(40), nullable=True)
    preferred_channel = db.Column(
        db.String(16),
        nullable=False,
        default="post",
        server_default="post",
    )
    channel_note_hi = db.Column(
        db.Text,
        nullable=False,
        default="[TO VERIFY]",
        server_default="[TO VERIFY]",
    )
    accepts_email = db.Column(db.Boolean, nullable=False, default=False)
    grievance_portal_url = db.Column(db.String(500), nullable=True)
    source_url = db.Column(db.String(500), nullable=False)
    last_verified_date = db.Column(db.Date, nullable=True)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    verified_by = db.Column(db.String(120), nullable=True)
    state = db.relationship("State")
    reports = db.relationship(
        "OfficeReport", back_populates="office", cascade="all, delete-orphan"
    )


class OfficeReport(db.Model):
    __tablename__ = "office_reports"
    __table_args__ = (
        db.CheckConstraint(
            "issue_type IN ('wrong_email', 'closed', 'moved', 'other')",
            name="ck_office_reports_issue_type",
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    office_id = db.Column(
        db.Integer,
        db.ForeignKey("authorities.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    issue_type = db.Column(db.String(16), nullable=False)
    created_at = db.Column(db.DateTime, nullable=False, default=_utcnow)
    office = db.relationship("Authority", back_populates="reports")


class MailNeed(TimestampMixin, db.Model):
    __tablename__ = "mail_needs"
    __table_args__ = (
        db.UniqueConstraint("key", name="uq_mail_needs_key"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(32), nullable=False)
    name_hi = db.Column(db.String(160), nullable=False)
    name_en = db.Column(db.String(160), nullable=False)
    default_subject_hi = db.Column(db.String(240), nullable=False)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    templates = db.relationship(
        "MailTemplate", back_populates="need", cascade="all, delete-orphan"
    )


class MailTemplate(TimestampMixin, db.Model):
    __tablename__ = "mail_templates"
    __table_args__ = (
        db.UniqueConstraint(
            "need_key", "language_code", name="uq_mail_template_need_language"
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    need_key = db.Column(
        db.String(32),
        db.ForeignKey("mail_needs.key", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    language_code = db.Column(db.String(8), nullable=False)
    body_text = db.Column(db.Text, nullable=False)
    version = db.Column(db.Integer, nullable=False, default=1)
    required_fields = db.Column(db.JSON, nullable=False, default=list)
    need = db.relationship("MailNeed", back_populates="templates")


class ServiceGuide(TimestampMixin, db.Model):
    __tablename__ = "services"
    __table_args__ = (
        db.CheckConstraint(
            "category IN ('identity', 'tax', 'transport', 'certificate', "
            "'property', 'bank', 'railway', 'pension')",
            name="ck_services_category",
        ),
        db.UniqueConstraint("key", name="uq_services_key"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(32), nullable=False)
    name_hi = db.Column(db.String(160), nullable=False)
    name_en = db.Column(db.String(160), nullable=False)
    icon_key = db.Column(db.String(32), nullable=False)
    category = db.Column(db.String(16), nullable=False)
    summary_hi = db.Column(db.Text, nullable=False)
    official_portal_url = db.Column(db.String(500), nullable=False)
    source_url = db.Column(db.String(500), nullable=False)
    last_verified_date = db.Column(db.Date, nullable=True)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    situations = db.relationship(
        "ServiceSituation",
        back_populates="service",
        cascade="all, delete-orphan",
        order_by="ServiceSituation.id",
    )
    questions = db.relationship(
        "ServiceQuestion",
        back_populates="service",
        cascade="all, delete-orphan",
        order_by="ServiceQuestion.sort_order",
    )
    doc_rules = db.relationship(
        "ServiceDocRule",
        back_populates="service",
        cascade="all, delete-orphan",
        order_by="ServiceDocRule.sort_order",
    )
    steps = db.relationship(
        "ServiceStep",
        back_populates="service",
        cascade="all, delete-orphan",
        order_by="ServiceStep.step_order",
    )
    fee_time_info = db.relationship(
        "ServiceFeeTimeInfo",
        back_populates="service",
        cascade="all, delete-orphan",
    )
    common_mistakes = db.relationship(
        "ServiceCommonMistake",
        back_populates="service",
        cascade="all, delete-orphan",
        order_by="ServiceCommonMistake.sort_order",
    )


class ServiceSituation(TimestampMixin, db.Model):
    __tablename__ = "situations"
    __table_args__ = (
        db.UniqueConstraint(
            "service_id", "key", name="uq_situations_service_key"
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    service_id = db.Column(
        db.Integer,
        db.ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    key = db.Column(db.String(32), nullable=False)
    name_hi = db.Column(db.String(160), nullable=False)
    name_en = db.Column(db.String(160), nullable=False)
    service = db.relationship("ServiceGuide", back_populates="situations")
    questions = db.relationship(
        "ServiceQuestion",
        back_populates="situation",
        cascade="all, delete-orphan",
    )
    doc_rules = db.relationship(
        "ServiceDocRule", back_populates="situation"
    )
    steps = db.relationship("ServiceStep", back_populates="situation")
    fee_time_info = db.relationship(
        "ServiceFeeTimeInfo", back_populates="situation"
    )


class ServiceQuestion(TimestampMixin, db.Model):
    __tablename__ = "questions"
    __table_args__ = (
        db.CheckConstraint(
            "type IN ('single', 'multi', 'yes_no')",
            name="ck_questions_type",
        ),
        db.UniqueConstraint(
            "service_id", "situation_id", "key",
            name="uq_questions_service_situation_key",
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    service_id = db.Column(
        db.Integer,
        db.ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    situation_id = db.Column(
        db.Integer,
        db.ForeignKey("situations.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    key = db.Column(db.String(32), nullable=False)
    text_hi = db.Column(db.Text, nullable=False)
    type = db.Column(db.String(16), nullable=False)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    service = db.relationship("ServiceGuide", back_populates="questions")
    situation = db.relationship("ServiceSituation", back_populates="questions")
    options = db.relationship(
        "ServiceQuestionOption",
        back_populates="question",
        cascade="all, delete-orphan",
        order_by="ServiceQuestionOption.sort_order",
    )


class ServiceQuestionOption(TimestampMixin, db.Model):
    __tablename__ = "question_options"
    __table_args__ = (
        db.UniqueConstraint(
            "question_id", "key", name="uq_question_options_question_key"
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    question_id = db.Column(
        db.Integer,
        db.ForeignKey("questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    key = db.Column(db.String(32), nullable=False)
    text_hi = db.Column(db.String(160), nullable=False)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    question = db.relationship("ServiceQuestion", back_populates="options")


class ServiceDocRule(TimestampMixin, db.Model):
    __tablename__ = "doc_rules"
    __table_args__ = (TABLE_OPTIONS,)

    id = db.Column(db.Integer, primary_key=True)
    service_id = db.Column(
        db.Integer,
        db.ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    situation_id = db.Column(
        db.Integer,
        db.ForeignKey("situations.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    state_id = db.Column(
        db.Integer,
        db.ForeignKey("states.id"),
        nullable=True,
        index=True,
    )
    condition_json = db.Column(db.JSON, nullable=True)
    doc_text_hi = db.Column(db.Text, nullable=False)
    is_mandatory = db.Column(db.Boolean, nullable=False, default=True)
    note_hi = db.Column(db.Text, nullable=True)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    source_url = db.Column(db.String(500), nullable=False)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    service = db.relationship("ServiceGuide", back_populates="doc_rules")
    situation = db.relationship("ServiceSituation", back_populates="doc_rules")
    state = db.relationship("State")


class ServiceStep(TimestampMixin, db.Model):
    __tablename__ = "steps"
    __table_args__ = (TABLE_OPTIONS,)

    id = db.Column(db.Integer, primary_key=True)
    service_id = db.Column(
        db.Integer,
        db.ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    situation_id = db.Column(
        db.Integer,
        db.ForeignKey("situations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    state_id = db.Column(
        db.Integer,
        db.ForeignKey("states.id"),
        nullable=True,
        index=True,
    )
    step_order = db.Column(db.Integer, nullable=False)
    text_hi = db.Column(db.Text, nullable=False)
    link_url = db.Column(db.String(500), nullable=True)
    source_url = db.Column(db.String(500), nullable=False)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    service = db.relationship("ServiceGuide", back_populates="steps")
    situation = db.relationship("ServiceSituation", back_populates="steps")
    state = db.relationship("State")


class ServiceFeeTimeInfo(TimestampMixin, db.Model):
    __tablename__ = "fee_time_info"
    __table_args__ = (TABLE_OPTIONS,)

    id = db.Column(db.Integer, primary_key=True)
    service_id = db.Column(
        db.Integer,
        db.ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    situation_id = db.Column(
        db.Integer,
        db.ForeignKey("situations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    state_id = db.Column(
        db.Integer,
        db.ForeignKey("states.id"),
        nullable=True,
        index=True,
    )
    fee_text = db.Column(db.Text, nullable=False)
    time_text = db.Column(db.Text, nullable=False)
    source_url = db.Column(db.String(500), nullable=False)
    last_verified_date = db.Column(db.Date, nullable=True)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    service = db.relationship("ServiceGuide", back_populates="fee_time_info")
    situation = db.relationship(
        "ServiceSituation", back_populates="fee_time_info"
    )
    state = db.relationship("State")


class ServiceCommonMistake(TimestampMixin, db.Model):
    __tablename__ = "common_mistakes"
    __table_args__ = (TABLE_OPTIONS,)

    id = db.Column(db.Integer, primary_key=True)
    service_id = db.Column(
        db.Integer,
        db.ForeignKey("services.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    text_hi = db.Column(db.Text, nullable=False)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    service = db.relationship("ServiceGuide", back_populates="common_mistakes")


class ComplaintLadder(TimestampMixin, db.Model):
    __tablename__ = "complaint_ladders"
    __table_args__ = (
        db.CheckConstraint(
            "service_key IN ('bank', 'railway', 'pension')",
            name="ck_complaint_ladders_service_key",
        ),
        db.UniqueConstraint(
            "service_key", "level_order", name="uq_complaint_ladder_level"
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    service_key = db.Column(db.String(16), nullable=False)
    level_order = db.Column(db.Integer, nullable=False)
    name_hi = db.Column(db.String(160), nullable=False)
    name_en = db.Column(db.String(160), nullable=False)
    who_hi = db.Column(db.Text, nullable=False)
    how_to_file_hi = db.Column(db.Text, nullable=False)
    official_url = db.Column(db.String(500), nullable=True)
    expected_wait_text = db.Column(db.Text, nullable=True)
    after_wait_action_hi = db.Column(db.Text, nullable=False)
    source_url = db.Column(db.String(500), nullable=False)
    last_verified_date = db.Column(db.Date, nullable=True)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    templates = db.relationship(
        "ComplaintTemplate",
        back_populates="ladder_level",
        cascade="all, delete-orphan",
    )


class ComplaintTemplate(TimestampMixin, db.Model):
    __tablename__ = "complaint_templates"
    __table_args__ = (
        db.UniqueConstraint(
            "ladder_level_id",
            "language_code",
            name="uq_complaint_template_level_language",
        ),
        db.CheckConstraint(
            "channel IS NULL OR channel IN ('police', 'online_portal', "
            "'workplace_committee', 'other')",
            name="ck_complaint_templates_channel",
        ),
        db.UniqueConstraint(
            "situation_id", "channel", "language_code", "version",
            name="uq_complaint_templates_situation_channel_language_version",
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    ladder_level_id = db.Column(
        db.Integer,
        db.ForeignKey("complaint_ladders.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    situation_id = db.Column(
        db.Integer,
        db.ForeignKey("safety_situations.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    channel = db.Column(db.String(24), nullable=True)
    language_code = db.Column(db.String(8), nullable=False)
    body_text = db.Column(db.Text, nullable=False)
    required_fields = db.Column(db.JSON, nullable=False, default=list)
    version = db.Column(db.Integer, nullable=False, default=1)
    ladder_level = db.relationship(
        "ComplaintLadder", back_populates="templates"
    )
    situation = db.relationship("SafetySituation", back_populates="templates")


class ScamAlert(TimestampMixin, db.Model):
    __tablename__ = "scam_alerts"
    __table_args__ = (
        db.UniqueConstraint("topic_key", name="uq_scam_alerts_topic_key"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    topic_key = db.Column(db.String(32), nullable=False)
    title_hi = db.Column(db.String(200), nullable=False)
    body_hi = db.Column(db.Text, nullable=False)
    do_hi = db.Column(db.Text, nullable=False)
    dont_hi = db.Column(db.Text, nullable=False)
    source_url = db.Column(db.String(500), nullable=False)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )


class FeeRule(TimestampMixin, db.Model):
    __tablename__ = "fee_rules"
    __table_args__ = TABLE_OPTIONS

    id = db.Column(db.Integer, primary_key=True)
    state_id = db.Column(db.Integer, db.ForeignKey("states.id"), nullable=True)
    application_fee_amount = db.Column(db.Numeric(10, 2), nullable=True)
    payment_modes = db.Column(db.JSON, nullable=False, default=list)
    bpl_exempt = db.Column(db.Boolean, nullable=False, default=False)
    source_url = db.Column(db.String(500), nullable=False)
    last_verified_date = db.Column(db.Date, nullable=True)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    state = db.relationship("State")


class LetterTemplate(TimestampMixin, db.Model):
    __tablename__ = "letter_templates"
    __table_args__ = (
        db.UniqueConstraint("key", "language_code", name="uq_letter_template_language"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(80), nullable=False)
    language_code = db.Column(db.String(8), nullable=False)
    body_text = db.Column(db.Text, nullable=False)
    version = db.Column(db.Integer, nullable=False, default=1)


class QuestionSuggestion(TimestampMixin, db.Model):
    __tablename__ = "question_suggestions"
    __table_args__ = (TABLE_OPTIONS,)

    id = db.Column(db.Integer, primary_key=True)
    topic_key = db.Column(db.String(80), nullable=False, index=True)
    text_hi = db.Column(db.Text, nullable=False)
    text_en = db.Column(db.Text, nullable=False)
    sort_order = db.Column(db.Integer, nullable=False, default=0)


class Helpline(TimestampMixin, db.Model):
    __tablename__ = "helplines"
    __table_args__ = (
        db.CheckConstraint(
            "category IN ('emergency', 'police', 'medical', 'fire', 'women', "
            "'child', 'cyber', 'disaster', 'other')",
            name="ck_helplines_category",
        ),
        db.CheckConstraint(
            "scope IN ('national', 'state')", name="ck_helplines_scope"
        ),
        db.UniqueConstraint("key", name="uq_helplines_key"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(80), nullable=False)
    name_hi = db.Column(db.String(160), nullable=False)
    name_en = db.Column(db.String(160), nullable=False)
    number = db.Column(db.String(40), nullable=False)
    category = db.Column(db.String(16), nullable=False)
    scope = db.Column(db.String(12), nullable=False)
    state_id = db.Column(
        db.Integer, db.ForeignKey("states.id"), nullable=True, index=True
    )
    description_hi = db.Column(db.Text, nullable=False, default="")
    hours_text = db.Column(db.String(160), nullable=False, default="")
    source_url = db.Column(db.String(500), nullable=True)
    last_verified_date = db.Column(db.Date, nullable=True)
    is_verified = db.Column(db.Boolean, nullable=False, default=False)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    state = db.relationship("State")


class PensionScheme(TimestampMixin, db.Model):
    __tablename__ = "pension_schemes"
    __table_args__ = (
        db.CheckConstraint(
            "category IN ('social', 'govt_retiree', 'pf', 'other')",
            name="ck_pension_schemes_category",
        ),
        db.CheckConstraint(
            "level IN ('central', 'state')",
            name="ck_pension_schemes_level",
        ),
        db.CheckConstraint(
            "apply_channel IN ('online', 'office', 'both', 'other')",
            name="ck_pension_schemes_apply_channel",
        ),
        db.UniqueConstraint("key", name="uq_pension_schemes_key"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(80), nullable=False)
    name_hi = db.Column(db.String(200), nullable=False)
    name_en = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(24), nullable=False)
    level = db.Column(db.String(12), nullable=False)
    state_id = db.Column(db.Integer, db.ForeignKey("states.id"), nullable=True, index=True)
    who_for_hi = db.Column(db.Text, nullable=False)
    eligibility_rules = db.Column(db.JSON, nullable=False, default=dict)
    benefit_text_hi = db.Column(db.Text, nullable=True)
    official_url = db.Column(db.String(500), nullable=False)
    apply_channel = db.Column(db.String(12), nullable=False)
    source_url = db.Column(db.String(500), nullable=False)
    last_verified_date = db.Column(db.Date, nullable=True)
    is_verified = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    state = db.relationship("State")
    documents = db.relationship(
        "PensionSchemeDocument",
        back_populates="scheme",
        cascade="all, delete-orphan",
        order_by="PensionSchemeDocument.sort_order",
    )
    steps = db.relationship(
        "PensionSchemeStep",
        back_populates="scheme",
        cascade="all, delete-orphan",
        order_by="PensionSchemeStep.step_order",
    )


class PensionSchemeDocument(TimestampMixin, db.Model):
    __tablename__ = "scheme_documents"
    __table_args__ = (TABLE_OPTIONS,)

    id = db.Column(db.Integer, primary_key=True)
    scheme_id = db.Column(
        db.Integer, db.ForeignKey("pension_schemes.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    doc_text_hi = db.Column(db.Text, nullable=False)
    is_mandatory = db.Column(db.Boolean, nullable=False, default=False)
    note_hi = db.Column(db.Text, nullable=True)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    source_url = db.Column(db.String(500), nullable=False)
    is_verified = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    scheme = db.relationship("PensionScheme", back_populates="documents")


class PensionSchemeStep(TimestampMixin, db.Model):
    __tablename__ = "scheme_steps"
    __table_args__ = (TABLE_OPTIONS,)

    id = db.Column(db.Integer, primary_key=True)
    scheme_id = db.Column(
        db.Integer, db.ForeignKey("pension_schemes.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    situation_key = db.Column(db.String(80), nullable=False, index=True)
    step_order = db.Column(db.Integer, nullable=False)
    text_hi = db.Column(db.Text, nullable=False)
    link_url = db.Column(db.String(500), nullable=True)
    source_url = db.Column(db.String(500), nullable=False)
    is_verified = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    scheme = db.relationship("PensionScheme", back_populates="steps")


class LifeCertificateInfo(TimestampMixin, db.Model):
    __tablename__ = "life_certificate_info"
    __table_args__ = (TABLE_OPTIONS,)

    id = db.Column(db.Integer, primary_key=True)
    scheme_id = db.Column(
        db.Integer, db.ForeignKey("pension_schemes.id", ondelete="CASCADE"),
        nullable=True, index=True,
    )
    state_id = db.Column(db.Integer, db.ForeignKey("states.id"), nullable=True, index=True)
    method_hi = db.Column(db.Text, nullable=False)
    timing_text = db.Column(db.Text, nullable=True)
    official_url = db.Column(db.String(500), nullable=False)
    source_url = db.Column(db.String(500), nullable=False)
    last_verified_date = db.Column(db.Date, nullable=True)
    is_verified = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())
    scheme = db.relationship("PensionScheme")
    state = db.relationship("State")


class PensionProblem(TimestampMixin, db.Model):
    __tablename__ = "pension_problems"
    __table_args__ = (
        db.UniqueConstraint("key", name="uq_pension_problems_key"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(80), nullable=False)
    title_hi = db.Column(db.String(200), nullable=False)
    common_causes = db.Column(db.JSON, nullable=False, default=list)
    first_actions_hi = db.Column(db.Text, nullable=False)
    ladder_service_key = db.Column(db.String(16), nullable=True)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    is_verified = db.Column(db.Boolean, nullable=False, default=False, server_default=db.false())


class PensionTemplate(TimestampMixin, db.Model):
    __tablename__ = "pension_templates"
    __table_args__ = (
        db.UniqueConstraint(
            "problem_key", "language_code", "version",
            name="uq_pension_templates_problem_language_version",
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    problem_key = db.Column(
        db.String(80), db.ForeignKey("pension_problems.key", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    language_code = db.Column(db.String(8), nullable=False)
    body_text = db.Column(db.Text, nullable=False)
    required_fields = db.Column(db.JSON, nullable=False, default=list)
    version = db.Column(db.Integer, nullable=False, default=1)
    problem = db.relationship("PensionProblem")


class PensionReport(TimestampMixin, db.Model):
    __tablename__ = "pension_reports"
    __table_args__ = (
        db.CheckConstraint(
            "issue_type IN ('outdated', 'wrong', 'missing_source')",
            name="ck_pension_reports_issue_type",
        ),
        db.CheckConstraint(
            "item_key IN ('scheme', 'life_certificate', 'problem', 'family', 'safety')",
            name="ck_pension_reports_item_key",
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    issue_type = db.Column(db.String(24), nullable=False)
    item_key = db.Column(db.String(32), nullable=False)


class SituationGuide(TimestampMixin, db.Model):
    __tablename__ = "situation_guides"
    __table_args__ = (
        db.CheckConstraint(
            "category IN ('emergency', 'police', 'medical', 'fire', 'women', "
            "'child', 'cyber', 'disaster', 'other')",
            name="ck_situation_guides_category",
        ),
        db.UniqueConstraint("key", name="uq_situation_guides_key"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(80), nullable=False)
    category = db.Column(db.String(16), nullable=False)
    title_hi = db.Column(db.String(200), nullable=False)
    title_en = db.Column(db.String(200), nullable=False)
    summary_hi = db.Column(db.Text, nullable=False)
    is_verified = db.Column(db.Boolean, nullable=False, default=False)
    source_url = db.Column(db.String(500), nullable=True)
    last_verified_date = db.Column(db.Date, nullable=True)
    steps = db.relationship(
        "GuideStep", back_populates="guide", cascade="all, delete-orphan",
        order_by="GuideStep.step_order",
    )


class GuideStep(TimestampMixin, db.Model):
    __tablename__ = "guide_steps"
    __table_args__ = (TABLE_OPTIONS,)

    id = db.Column(db.Integer, primary_key=True)
    guide_id = db.Column(
        db.Integer, db.ForeignKey("situation_guides.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    step_order = db.Column(db.Integer, nullable=False)
    text_hi = db.Column(db.Text, nullable=False)
    text_en = db.Column(db.Text, nullable=False)
    helpline_key = db.Column(
        db.String(80), db.ForeignKey("helplines.key"), nullable=True
    )
    guide = db.relationship("SituationGuide", back_populates="steps")


class SafetySituation(TimestampMixin, db.Model):
    __tablename__ = "safety_situations"
    __table_args__ = (
        db.CheckConstraint(
            "urgency_level IN ('immediate', 'high', 'medium')",
            name="ck_safety_situations_urgency",
        ),
        db.UniqueConstraint("key", name="uq_safety_situations_key"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(80), nullable=False)
    title_hi = db.Column(db.String(200), nullable=False)
    title_neutral_hi = db.Column(db.String(200), nullable=False)
    summary_hi = db.Column(db.Text, nullable=False)
    urgency_level = db.Column(db.String(16), nullable=False)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    steps = db.relationship(
        "SafetyStep",
        back_populates="situation",
        cascade="all, delete-orphan",
        order_by="SafetyStep.phase, SafetyStep.step_order",
    )
    evidence_tips = db.relationship(
        "EvidenceTip",
        back_populates="situation",
        cascade="all, delete-orphan",
        order_by="EvidenceTip.sort_order",
    )
    templates = db.relationship(
        "ComplaintTemplate",
        back_populates="situation",
        cascade="all, delete-orphan",
    )


class SafetyStep(TimestampMixin, db.Model):
    __tablename__ = "safety_steps"
    __table_args__ = (
        db.CheckConstraint(
            "phase IN ('now', 'next_hour', 'next_days', 'later')",
            name="ck_safety_steps_phase",
        ),
        db.UniqueConstraint(
            "situation_id", "phase", "step_order",
            name="uq_safety_steps_situation_phase_order",
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    situation_id = db.Column(
        db.Integer,
        db.ForeignKey("safety_situations.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    phase = db.Column(db.String(16), nullable=False)
    step_order = db.Column(db.Integer, nullable=False)
    text_hi = db.Column(db.Text, nullable=False)
    helpline_key = db.Column(
        db.String(80), db.ForeignKey("helplines.key"), nullable=True
    )
    link_key = db.Column(db.String(80), nullable=True)
    source_url = db.Column(db.String(500), nullable=False)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    situation = db.relationship("SafetySituation", back_populates="steps")
    helpline = db.relationship("Helpline")


class SupportService(TimestampMixin, db.Model):
    __tablename__ = "support_services"
    __table_args__ = (
        db.CheckConstraint(
            "service_type IN ('legal_aid', 'shelter', 'medical', "
            "'counselling', 'one_stop_centre', 'ngo', 'other')",
            name="ck_support_services_type",
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    name_hi = db.Column(db.String(200), nullable=False)
    service_type = db.Column(db.String(24), nullable=False)
    state_id = db.Column(
        db.Integer, db.ForeignKey("states.id"), nullable=True, index=True
    )
    city = db.Column(db.String(120), nullable=True)
    how_to_reach_hi = db.Column(db.Text, nullable=False)
    official_url = db.Column(db.String(500), nullable=True)
    phone = db.Column(db.String(40), nullable=True)
    source_url = db.Column(db.String(500), nullable=False)
    last_verified_date = db.Column(db.Date, nullable=True)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    state = db.relationship("State")


class EvidenceTip(TimestampMixin, db.Model):
    __tablename__ = "evidence_tips"
    __table_args__ = (TABLE_OPTIONS,)

    id = db.Column(db.Integer, primary_key=True)
    situation_id = db.Column(
        db.Integer,
        db.ForeignKey("safety_situations.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    text_hi = db.Column(db.Text, nullable=False)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    situation = db.relationship("SafetySituation", back_populates="evidence_tips")


class RightsInfo(TimestampMixin, db.Model):
    __tablename__ = "rights_info"
    __table_args__ = (
        db.UniqueConstraint("key", name="uq_rights_info_key"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(80), nullable=False)
    title_hi = db.Column(db.String(200), nullable=False)
    body_hi = db.Column(db.Text, nullable=False)
    source_url = db.Column(db.String(500), nullable=False)
    last_verified_date = db.Column(db.Date, nullable=True)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )


class SafetyReport(TimestampMixin, db.Model):
    __tablename__ = "safety_reports"
    __table_args__ = (
        db.CheckConstraint(
            "issue_type IN ('outdated', 'wrong', 'missing_source', 'other')",
            name="ck_safety_reports_issue_type",
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    issue_type = db.Column(db.String(16), nullable=False)
    item_key = db.Column(db.String(80), nullable=False)


class VoterTopic(TimestampMixin, db.Model):
    __tablename__ = "voter_topics"
    __table_args__ = (
        db.CheckConstraint(
            "category IN ('eligibility', 'documents', 'voting_day', 'rights', "
            "'nota', 'accessibility', 'general')",
            name="ck_voter_topics_category",
        ),
        db.UniqueConstraint("key", name="uq_voter_topics_key"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(32), nullable=False)
    category = db.Column(db.String(16), nullable=False)
    title_hi = db.Column(db.String(200), nullable=False)
    title_en = db.Column(db.String(200), nullable=False)
    summary_hi = db.Column(db.Text, nullable=False)
    body_hi = db.Column(db.Text, nullable=False)
    sort_order = db.Column(db.Integer, nullable=False, default=0)
    source_url = db.Column(db.String(500), nullable=False)
    last_verified_date = db.Column(db.Date, nullable=True)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    steps = db.relationship(
        "VoterTopicStep",
        back_populates="topic",
        cascade="all, delete-orphan",
        order_by="VoterTopicStep.step_order",
    )
    faqs = db.relationship(
        "VoterFaq",
        back_populates="topic",
        cascade="all, delete-orphan",
        order_by="VoterFaq.id",
    )


class VoterTopicStep(TimestampMixin, db.Model):
    __tablename__ = "topic_steps"
    __table_args__ = (
        db.UniqueConstraint(
            "topic_id", "step_order", name="uq_topic_steps_topic_order"
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    topic_id = db.Column(
        db.Integer,
        db.ForeignKey("voter_topics.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    step_order = db.Column(db.Integer, nullable=False)
    text_hi = db.Column(db.Text, nullable=False)
    link_url = db.Column(db.String(500), nullable=True)
    topic = db.relationship("VoterTopic", back_populates="steps")


class VoterDocument(TimestampMixin, db.Model):
    __tablename__ = "documents_accepted"
    __table_args__ = (TABLE_OPTIONS,)

    id = db.Column(db.Integer, primary_key=True)
    state_id = db.Column(
        db.Integer, db.ForeignKey("states.id"), nullable=True, index=True
    )
    doc_name_hi = db.Column(db.String(200), nullable=False)
    note_hi = db.Column(db.Text, nullable=False)
    source_url = db.Column(db.String(500), nullable=False)
    last_verified_date = db.Column(db.Date, nullable=True)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    state = db.relationship("State")


class VoterElection(TimestampMixin, db.Model):
    __tablename__ = "elections"
    __table_args__ = (
        db.CheckConstraint(
            "election_type IN ('lok_sabha', 'vidhan_sabha', 'local', "
            "'by_election', 'other')",
            name="ck_elections_election_type",
        ),
        db.CheckConstraint(
            "status IN ('announced', 'upcoming', 'ongoing', 'completed')",
            name="ck_elections_status",
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    name_hi = db.Column(db.String(200), nullable=False)
    name_en = db.Column(db.String(200), nullable=False)
    election_type = db.Column(db.String(16), nullable=False)
    state_id = db.Column(
        db.Integer, db.ForeignKey("states.id"), nullable=True, index=True
    )
    announcement_text = db.Column(db.Text, nullable=True)
    poll_dates = db.Column(db.JSON, nullable=False, default=list)
    counting_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(16), nullable=False)
    official_url = db.Column(db.String(500), nullable=False)
    source_url = db.Column(db.String(500), nullable=False)
    last_verified_date = db.Column(db.Date, nullable=True)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    state = db.relationship("State")


class VoterOfficialLink(TimestampMixin, db.Model):
    __tablename__ = "official_links"
    __table_args__ = (
        db.CheckConstraint(
            "category IN ('voter_services', 'results', 'affidavits', "
            "'helpline', 'complaints')",
            name="ck_official_links_category",
        ),
        db.UniqueConstraint("key", name="uq_official_links_key"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(32), nullable=False)
    label_hi = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(16), nullable=False)
    url = db.Column(db.String(500), nullable=False)
    source_note = db.Column(db.Text, nullable=False)
    last_verified_date = db.Column(db.Date, nullable=True)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )


class VoterFaq(TimestampMixin, db.Model):
    __tablename__ = "faqs"
    __table_args__ = (TABLE_OPTIONS,)

    id = db.Column(db.Integer, primary_key=True)
    topic_key = db.Column(
        db.String(32),
        db.ForeignKey("voter_topics.key", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_hi = db.Column(db.Text, nullable=False)
    answer_hi = db.Column(db.Text, nullable=False)
    source_url = db.Column(db.String(500), nullable=False)
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    topic = db.relationship("VoterTopic", back_populates="faqs")


class VoterCandidateInfo(TimestampMixin, db.Model):
    __tablename__ = "candidate_info_pages"
    __table_args__ = (
        db.UniqueConstraint("key", name="uq_candidate_info_pages_key"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(32), nullable=False)
    title_hi = db.Column(db.String(200), nullable=False)
    body_hi = db.Column(db.Text, nullable=False)
    official_link_key = db.Column(
        db.String(32),
        db.ForeignKey("official_links.key", ondelete="SET NULL"),
        nullable=True,
    )
    is_verified = db.Column(
        db.Boolean, nullable=False, default=False, server_default=false()
    )
    official_link = db.relationship("VoterOfficialLink")


class VoterReport(TimestampMixin, db.Model):
    __tablename__ = "voter_reports"
    __table_args__ = (
        db.CheckConstraint(
            "issue_type IN ('outdated', 'wrong_fact', 'broken_link', 'other')",
            name="ck_voter_reports_issue_type",
        ),
        db.CheckConstraint(
            "item_type IN ('topic', 'election', 'document', 'link', 'faq', "
            "'candidate', 'general')",
            name="ck_voter_reports_item_type",
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    issue_type = db.Column(db.String(16), nullable=False)
    item_type = db.Column(db.String(16), nullable=False)
    item_key = db.Column(db.String(64), nullable=False)


class User(TimestampMixin, db.Model):
    __tablename__ = "users"
    __table_args__ = (
        db.CheckConstraint(
            "role IN ('user', 'verifier', 'admin')",
            name="ck_users_role",
        ),
        db.CheckConstraint(
            "status IN ('active', 'locked', 'deleted')",
            name="ck_users_status",
        ),
        db.UniqueConstraint("email", name="uq_users_email"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(254), nullable=False)
    email_verified_at = db.Column(db.DateTime, nullable=True)
    password_hash = db.Column(db.String(255), nullable=False)
    display_name = db.Column(db.String(80), nullable=True)
    preferred_language = db.Column(
        db.String(8), nullable=False, default="hi", server_default="hi"
    )
    default_state_id = db.Column(
        db.Integer, db.ForeignKey("states.id"), nullable=True, index=True
    )
    theme = db.Column(db.String(16), nullable=True)
    prefs = db.Column(db.JSON, nullable=False, default=dict)
    role = db.Column(
        db.String(16), nullable=False, default="user", server_default="user"
    )
    status = db.Column(
        db.String(16), nullable=False, default="active", server_default="active"
    )
    failed_login_count = db.Column(
        db.Integer, nullable=False, default=0, server_default="0"
    )
    locked_until = db.Column(db.DateTime, nullable=True)
    last_login_at = db.Column(db.DateTime, nullable=True)
    deleted_at = db.Column(db.DateTime, nullable=True)
    session_version = db.Column(
        db.Integer, nullable=False, default=0, server_default="0"
    )
    default_state = db.relationship("State")
    email_tokens = db.relationship(
        "EmailToken",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    consents = db.relationship(
        "Consent",
        back_populates="user",
        cascade="all, delete-orphan",
    )


class EmailToken(TimestampMixin, db.Model):
    __tablename__ = "email_tokens"
    __table_args__ = (
        db.CheckConstraint(
            "purpose IN ('verify_email', 'reset_password', 'change_email')",
            name="ck_email_tokens_purpose",
        ),
        db.UniqueConstraint("token_hash", name="uq_email_tokens_token_hash"),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    purpose = db.Column(db.String(16), nullable=False)
    token_hash = db.Column(db.String(64), nullable=False)
    new_email = db.Column(db.String(254), nullable=True)
    expires_at = db.Column(db.DateTime, nullable=False)
    used_at = db.Column(db.DateTime, nullable=True)
    user = db.relationship("User", back_populates="email_tokens")


class Consent(TimestampMixin, db.Model):
    __tablename__ = "consents"
    __table_args__ = (
        db.CheckConstraint(
            "consent_type IN ('terms', 'privacy')",
            name="ck_consents_consent_type",
        ),
        TABLE_OPTIONS,
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    consent_type = db.Column(db.String(16), nullable=False)
    policy_version = db.Column(db.String(32), nullable=False)
    given_at = db.Column(db.DateTime, nullable=False)
    withdrawn_at = db.Column(db.DateTime, nullable=True)
    user = db.relationship("User", back_populates="consents")


class AuditLog(TimestampMixin, db.Model):
    __tablename__ = "audit_log"
    __table_args__ = (TABLE_OPTIONS,)

    id = db.Column(db.Integer, primary_key=True)
    actor_user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    action = db.Column(db.String(64), nullable=False)
