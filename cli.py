import csv
import json
from datetime import date
from decimal import Decimal, InvalidOperation

import click
from flask.cli import with_appcontext

from .extensions import db
from .models import (
    Authority,
    FeeRule,
    LetterTemplate,
    QuestionSuggestion,
    State,
)

PLACEHOLDER_SOURCE = "PLACEHOLDER - add an official source URL"
STATES = [
    ("Andhra Pradesh", "आंध्र प्रदेश", "IN-AP"),
    ("Arunachal Pradesh", "अरुणाचल प्रदेश", "IN-AR"),
    ("Assam", "असम", "IN-AS"),
    ("Bihar", "बिहार", "IN-BR"),
    ("Chhattisgarh", "छत्तीसगढ़", "IN-CG"),
    ("Goa", "गोवा", "IN-GA"),
    ("Gujarat", "गुजरात", "IN-GJ"),
    ("Haryana", "हरियाणा", "IN-HR"),
    ("Himachal Pradesh", "हिमाचल प्रदेश", "IN-HP"),
    ("Jharkhand", "झारखंड", "IN-JH"),
    ("Karnataka", "कर्नाटक", "IN-KA"),
    ("Kerala", "केरल", "IN-KL"),
    ("Madhya Pradesh", "मध्य प्रदेश", "IN-MP"),
    ("Maharashtra", "महाराष्ट्र", "IN-MH"),
    ("Manipur", "मणिपुर", "IN-MN"),
    ("Meghalaya", "मेघालय", "IN-ML"),
    ("Mizoram", "मिज़ोरम", "IN-MZ"),
    ("Nagaland", "नागालैंड", "IN-NL"),
    ("Odisha", "ओडिशा", "IN-OD"),
    ("Punjab", "पंजाब", "IN-PB"),
    ("Rajasthan", "राजस्थान", "IN-RJ"),
    ("Sikkim", "सिक्किम", "IN-SK"),
    ("Tamil Nadu", "तमिलनाडु", "IN-TN"),
    ("Telangana", "तेलंगाना", "IN-TS"),
    ("Tripura", "त्रिपुरा", "IN-TR"),
    ("Uttar Pradesh", "उत्तर प्रदेश", "IN-UP"),
    ("Uttarakhand", "उत्तराखंड", "IN-UT"),
    ("West Bengal", "पश्चिम बंगाल", "IN-WB"),
    ("Andaman and Nicobar Islands", "अंडमान और निकोबार द्वीपसमूह", "IN-AN"),
    ("Chandigarh", "चंडीगढ़", "IN-CH"),
    ("Dadra and Nagar Haveli and Daman and Diu", "दादरा और नगर हवेली तथा दमन और दीव", "IN-DH"),
    ("Delhi", "दिल्ली", "IN-DL"),
    ("Jammu and Kashmir", "जम्मू और कश्मीर", "IN-JK"),
    ("Ladakh", "लद्दाख", "IN-LA"),
    ("Lakshadweep", "लक्षद्वीप", "IN-LD"),
    ("Puducherry", "पुदुच्चेरी", "IN-PY"),
]
HI_TEMPLATE = """सेवा में,
लोक सूचना अधिकारी,
{{authority}}
{{authority_address}}

{{subject}}

महोदय/महोदया,
कृपया निम्नलिखित सूचनाएँ उपलब्ध कराने की कृपा करें:
{{questions}}

आवेदन शुल्क: {{fee_line}}
भुगतान का माध्यम: {{payment_mode}}
{{bpl_line}}

आवेदक का नाम: {{name}}
पिता/पति का नाम: {{relative_name}}
पत्राचार का पता: {{address}}
शहर: {{city}}
राज्य: {{state}}
मोबाइल (वैकल्पिक): {{mobile}}

कृपया अधिनियम में निर्धारित समय-सीमा में सूचना उपलब्ध कराने की कृपा करें।

सादर,
{{name}}
दिनांक: {{date}}"""


def _as_bool(value, field_name):
    normalized = (value or "").strip().lower()
    if normalized in {"1", "true", "yes", "y"}:
        return True
    if normalized in {"0", "false", "no", "n"}:
        return False
    raise click.ClickException(f"{field_name} का मान true/false होना चाहिए.")


def _as_date(value, field_name):
    if not value:
        return None
    try:
        return date.fromisoformat(value)
    except ValueError as error:
        raise click.ClickException(f"{field_name} YYYY-MM-DD होना चाहिए.") from error


def _required(row, field_name):
    value = (row.get(field_name) or "").strip()
    if not value:
        raise click.ClickException(f"CSV में {field_name} आवश्यक है.")
    return value


def _state_for_code(code):
    if not code:
        return None
    state = State.query.filter_by(code=code.strip()).first()
    if state is None:
        raise click.ClickException(f"अज्ञात state_code: {code}")
    return state


def _import_state(row):
    code = _required(row, "code")
    state = State.query.filter_by(code=code).first()
    if state is None:
        state = State(code=code)
    state.name_hi = _required(row, "name_hi")
    state.name_en = _required(row, "name_en")
    db.session.add(state)


def _import_authority(row):
    state = _state_for_code((row.get("state_code") or "").strip())
    level = _required(row, "level").lower()
    if level not in {"central", "state", "local"}:
        raise click.ClickException("level central, state या local होना चाहिए.")
    authority = Authority(
        name_hi=_required(row, "name_hi"),
        name_en=_required(row, "name_en"),
        state=state,
        level=level,
        pio_address=_required(row, "pio_address"),
        email=(row.get("email") or "").strip() or None,
        portal_url=(row.get("portal_url") or "").strip() or None,
        accepts_email=_as_bool(row.get("accepts_email"), "accepts_email"),
        source_url=_required(row, "source_url"),
        last_verified_date=_as_date(row.get("last_verified_date"), "last_verified_date"),
        is_verified=_as_bool(row.get("is_verified"), "is_verified"),
    )
    db.session.add(authority)


def _import_fee_rule(row):
    state = _state_for_code((row.get("state_code") or "").strip())
    raw_amount = (row.get("application_fee_amount") or "").strip()
    try:
        amount = Decimal(raw_amount) if raw_amount else None
    except InvalidOperation as error:
        raise click.ClickException("application_fee_amount वैध दशमलव संख्या होना चाहिए.") from error
    if amount is not None and amount < 0:
        raise click.ClickException("application_fee_amount ऋणात्मक नहीं हो सकता.")
    try:
        payment_modes = json.loads(row.get("payment_modes") or "[]")
    except json.JSONDecodeError as error:
        raise click.ClickException("payment_modes वैध JSON array होना चाहिए.") from error
    if not isinstance(payment_modes, list) or not all(
        isinstance(mode, str) for mode in payment_modes
    ):
        raise click.ClickException("payment_modes वैध JSON array होना चाहिए.")
    db.session.add(
        FeeRule(
            state=state,
            application_fee_amount=amount,
            payment_modes=payment_modes,
            bpl_exempt=_as_bool(row.get("bpl_exempt"), "bpl_exempt"),
            source_url=_required(row, "source_url"),
            last_verified_date=_as_date(
                row.get("last_verified_date"), "last_verified_date"
            ),
            is_verified=_as_bool(row.get("is_verified"), "is_verified"),
        )
    )


def _import_suggestion(row):
    try:
        order = int(row.get("sort_order") or "0")
    except ValueError as error:
        raise click.ClickException("sort_order पूर्णांक होना चाहिए.") from error
    db.session.add(
        QuestionSuggestion(
            topic_key=_required(row, "topic_key"),
            text_hi=_required(row, "text_hi"),
            text_en=_required(row, "text_en"),
            sort_order=order,
        )
    )


IMPORTERS = {
    "state": _import_state,
    "authority": _import_authority,
    "fee-rule": _import_fee_rule,
    "suggestion": _import_suggestion,
}


def register_commands(app):
    @app.cli.command("seed")
    @with_appcontext
    def seed():
        """Insert Hindi RTI template and explicitly unverified placeholder records."""
        try:
            for name_en, name_hi, code in STATES:
                if State.query.filter_by(code=code).first() is None:
                    db.session.add(State(name_en=name_en, name_hi=name_hi, code=code))
            template = LetterTemplate.query.filter_by(
                key="rti_application", language_code="hi"
            ).first()
            if template is None:
                db.session.add(
                    LetterTemplate(
                        key="rti_application",
                        language_code="hi",
                        body_text=HI_TEMPLATE,
                        version=1,
                    )
                )
            if not Authority.query.filter_by(name_en="PLACEHOLDER authority").first():
                db.session.add(
                    Authority(
                        name_hi="PLACEHOLDER: प्राधिकरण का नाम जोड़ें",
                        name_en="PLACEHOLDER authority",
                        level="central",
                        pio_address="PLACEHOLDER - add the verified PIO postal address",
                        source_url=PLACEHOLDER_SOURCE,
                        accepts_email=False,
                        is_verified=False,
                    )
                )
            if not FeeRule.query.filter_by(source_url=PLACEHOLDER_SOURCE).first():
                db.session.add(
                    FeeRule(
                        application_fee_amount=None,
                        payment_modes=[],
                        bpl_exempt=False,
                        source_url=PLACEHOLDER_SOURCE,
                        is_verified=False,
                    )
                )
            if not QuestionSuggestion.query.filter_by(
                topic_key="public_services"
            ).first():
                db.session.add_all(
                    [
                        QuestionSuggestion(
                            topic_key="public_services",
                            text_hi="मेरे आवेदन/सेवा अनुरोध की वर्तमान स्थिति क्या है?",
                            text_en="What is the current status of my application/service request?",
                            sort_order=1,
                        ),
                        QuestionSuggestion(
                            topic_key="public_services",
                            text_hi="इस विषय पर निर्णय लेने वाले अधिकारी का पदनाम क्या है?",
                            text_en="What is the designation of the officer who decides this matter?",
                            sort_order=2,
                        ),
                        QuestionSuggestion(
                            topic_key="public_services",
                            text_hi="इस प्रक्रिया के लिए लागू नियम/आदेश की प्रति दें।",
                            text_en="Please provide a copy of the applicable rule/order for this process.",
                            sort_order=3,
                        ),
                    ]
                )
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        click.echo("RTI seed data added. Placeholder records are unverified.")

    @app.cli.command("import-rti-csv")
    @click.argument("csv_path", type=click.Path(exists=True, dir_okay=False, readable=True))
    @click.option(
        "--type",
        "record_type",
        type=click.Choice(tuple(IMPORTERS), case_sensitive=False),
        required=True,
        help="CSV row type: state, authority, fee-rule, or suggestion.",
    )
    @with_appcontext
    def import_rti_csv(csv_path, record_type):
        """Import public reference data from a UTF-8 CSV file."""
        imported = 0
        try:
            with open(csv_path, "r", encoding="utf-8-sig", newline="") as csv_file:
                reader = csv.DictReader(csv_file)
                if not reader.fieldnames:
                    raise click.ClickException("CSV header row आवश्यक है.")
                for row_number, row in enumerate(reader, start=2):
                    try:
                        IMPORTERS[record_type.lower()](row)
                    except click.ClickException as error:
                        raise click.ClickException(
                            f"CSV पंक्ति {row_number}: {error}"
                        ) from error
                    imported += 1
            db.session.commit()
        except Exception:
            db.session.rollback()
            raise
        click.echo(f"{imported} {record_type} row(s) imported.")
