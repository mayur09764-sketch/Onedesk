import re

from flask import Blueprint, jsonify, request
from sqlalchemy import or_

from .extensions import db
from .models import Authority, FeeRule, LetterTemplate, QuestionSuggestion, State

api_bp = Blueprint("rti_api", __name__, url_prefix="/api/rti")
UNVERIFIED_WARNING = "असत्यापित जानकारी — कृपया आधिकारिक स्रोत से जाँचें।"
ALLOWED_LEVELS = {"central", "state", "district", "local"}
ALLOWED_TYPES = {
    "municipal",
    "electricity",
    "police",
    "pension",
    "food_civil",
    "other",
}


class QueryError(ValueError):
    pass


def _reject_unknown_params(allowed):
    unknown = set(request.args.keys()) - set(allowed)
    if unknown:
        raise QueryError("अनुमति न होने वाला query parameter.")


def _positive_int(name, default=None):
    raw = request.args.get(name)
    if raw is None:
        return default
    if len(raw) > 10 or not re.fullmatch(r"[1-9][0-9]*", raw):
        raise QueryError(f"{name} धनात्मक पूर्णांक होना चाहिए.")
    value = int(raw)
    if value > 2_147_483_647:
        raise QueryError(f"{name} सीमा से बाहर है.")
    return value


def _state_id(name="state_id"):
    value = _positive_int(name)
    if value is not None and db.session.get(State, value) is None:
        raise QueryError("अज्ञात state_id.")
    return value


def _error_response(error):
    return jsonify({"error": str(error)}), 400


def _date_value(value):
    return value.isoformat() if value else None


def _authority_json(authority):
    return {
        "id": authority.id,
        "name_hi": authority.name_hi,
        "name_en": authority.name_en,
        "state_id": authority.state_id,
        "state_name_hi": authority.state.name_hi if authority.state else None,
        "level": authority.level,
        "department_type": authority.department_type,
        "pio_address": authority.pio_address,
        "email": authority.email,
        "portal_url": authority.portal_url,
        "accepts_email": authority.accepts_email,
        "source_url": authority.source_url,
        "last_verified_date": _date_value(authority.last_verified_date),
        "is_verified": authority.is_verified,
        "warning": None if authority.is_verified else UNVERIFIED_WARNING,
    }


@api_bp.get("/states")
def states():
    try:
        _reject_unknown_params(set())
    except QueryError as error:
        return _error_response(error)
    rows = State.query.order_by(State.name_en.asc()).all()
    return jsonify(
        {
            "states": [
                {
                    "id": state.id,
                    "name_hi": state.name_hi,
                    "name_en": state.name_en,
                    "code": state.code,
                }
                for state in rows
            ]
        }
    )


@api_bp.get("/authorities")
def authorities():
    try:
        _reject_unknown_params(
            {"state_id", "q", "level", "type", "page", "per_page"}
        )
        state_id = _state_id()
        query = request.args.get("q", "").strip()
        if len(query) > 100 or any(ord(char) < 32 for char in query):
            raise QueryError("q 100 वर्णों से कम और बिना control characters के होना चाहिए.")
        level = request.args.get("level")
        if level and level not in ALLOWED_LEVELS:
            raise QueryError("level central, state या local होना चाहिए.")
        department_type = request.args.get("type")
        if department_type and department_type not in ALLOWED_TYPES:
            raise QueryError("type मान्य department type नहीं है.")
        page = _positive_int("page", 1)
        per_page = _positive_int("per_page", 20)
        if per_page > 20:
            raise QueryError("per_page अधिकतम 20 हो सकता है.")
    except QueryError as error:
        return _error_response(error)

    statement = Authority.query
    if state_id is not None:
        statement = statement.filter(Authority.state_id == state_id)
    if query:
        pattern = f"%{query}%"
        statement = statement.filter(
            or_(Authority.name_hi.ilike(pattern), Authority.name_en.ilike(pattern))
        )
    if level:
        statement = statement.filter(Authority.level == level)
    if department_type:
        statement = statement.filter(
            Authority.department_type == department_type
        )

    pagination = statement.order_by(Authority.name_en.asc()).paginate(
        page=page, per_page=per_page, error_out=False
    )
    return jsonify(
        {
            "authorities": [_authority_json(row) for row in pagination.items],
            "page": pagination.page,
            "per_page": pagination.per_page,
            "total": pagination.total,
            "pages": pagination.pages,
        }
    )


@api_bp.get("/authorities/<int:authority_id>")
def authority_detail(authority_id):
    try:
        _reject_unknown_params(set())
    except QueryError as error:
        return _error_response(error)
    authority = db.session.get(Authority, authority_id)
    if authority is None:
        return jsonify({"error": "अधिकारी नहीं मिला."}), 404
    return jsonify({"authority": _authority_json(authority)})


@api_bp.get("/fee-rule")
def fee_rule():
    try:
        _reject_unknown_params({"state_id"})
        state_id = _state_id()
    except QueryError as error:
        return _error_response(error)
    rule = (
        FeeRule.query.filter(FeeRule.state_id == state_id)
        .order_by(FeeRule.is_verified.desc(), FeeRule.last_verified_date.desc())
        .first()
    )
    if rule is None:
        return jsonify(
            {
                "fee_rule": None,
                "verified": False,
                "source_url": None,
                "warning": "इस क्षेत्र के शुल्क की जानकारी उपलब्ध नहीं है। कृपया आधिकारिक स्रोत जाँचें।",
            }
        )
    return jsonify(
        {
            "fee_rule": {
                "application_fee_amount": (
                    float(rule.application_fee_amount)
                    if rule.application_fee_amount is not None
                    else None
                ),
                "payment_modes": rule.payment_modes or [],
                "bpl_exempt": rule.bpl_exempt,
                "last_verified_date": _date_value(rule.last_verified_date),
            },
            "verified": rule.is_verified,
            "source_url": rule.source_url,
            "warning": None if rule.is_verified else UNVERIFIED_WARNING,
        }
    )


@api_bp.get("/template")
def template():
    try:
        _reject_unknown_params({"lang"})
        language = request.args.get("lang", "hi")
        if language not in {"hi", "en"}:
            raise QueryError("lang hi या en होना चाहिए.")
    except QueryError as error:
        return _error_response(error)
    row = LetterTemplate.query.filter_by(
        key="rti_application", language_code=language
    ).first()
    if row is None:
        return jsonify({"error": "पत्र का template उपलब्ध नहीं है."}), 404
    return jsonify(
        {
            "key": row.key,
            "language_code": row.language_code,
            "body_text": row.body_text,
            "version": row.version,
        }
    )


@api_bp.get("/suggestions")
def suggestions():
    try:
        _reject_unknown_params({"topic"})
        topic = request.args.get("topic", "").strip()
        if len(topic) > 80 or (topic and not re.fullmatch(r"[A-Za-z0-9_-]+", topic)):
            raise QueryError("topic में केवल अक्षर, अंक, _ और - उपयोग करें (अधिकतम 80).")
    except QueryError as error:
        return _error_response(error)
    statement = QuestionSuggestion.query
    if topic:
        statement = statement.filter(QuestionSuggestion.topic_key == topic)
    rows = statement.order_by(
        QuestionSuggestion.topic_key.asc(), QuestionSuggestion.sort_order.asc()
    ).limit(50)
    return jsonify(
        {
            "suggestions": [
                {
                    "topic_key": row.topic_key,
                    "text_hi": row.text_hi,
                    "text_en": row.text_en,
                }
                for row in rows
            ]
        }
    )
