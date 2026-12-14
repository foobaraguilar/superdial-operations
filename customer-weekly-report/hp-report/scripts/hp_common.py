"""Shared Health Prime report logic: failure classification, payer names, payer groups, week dates.

Copied from the 12/07 report scripts (hpi-report-1207/analyze.py and build.py). Do not change a rule here without
re-running the 12/07 reproduction check in SKILL.md, because every number in the PDF and the deck depends on it.
"""
import datetime as dt
import json
import re
from pathlib import Path

HP_CUSTOMER_ID = "fm39SHUS9EV8Rgt4fWfK"
SKILL = Path(__file__).resolve().parent.parent

NO_REP = "Can't reach a rep: IVR navigation failure"
WRONG_DEPT = "Can't reach a rep: wrong department / routing"
DATA_MISSING = "Missing input: a required field was not sent"
DATA_INCORRECT = "Payer could not match a field (SuperDial reviews)"
NUMBER_HP = "Wrong phone number: number Health Prime sent"
NUMBER_SD = "Wrong phone number: number from SuperDial's directory"
REFUSED = "Representative ended call or refused"
OTHER = "Other"
OWNER = {NO_REP: "SuperDial", WRONG_DEPT: "SuperDial", DATA_MISSING: "Health Prime", DATA_INCORRECT: "SuperDial reviews first", NUMBER_HP: "Health Prime", NUMBER_SD: "SuperDial",
         REFUSED: "SuperDial", OTHER: "—"}
GROUP_ORDER = [NO_REP, WRONG_DEPT, DATA_MISSING, DATA_INCORRECT, NUMBER_HP, NUMBER_SD, REFUSED, OTHER]

REASON_LABEL = {
    "IVR_FAILURE": "Phone menu had no path to a rep",
    "REQUIRES_OTHER_CHANNEL": "Wrong department / payer sent us to another channel",
    "UNABLE_TO_REACH_HUMAN_IN_TIME": "Menu and hold did not reach a rep in time",
    "PAYER_REFUSAL": "Representative hung up or refused to give status",
    "PHONE_NUMBER_INCORRECT": "Wrong phone number",
    "INPUT_PHONE_NUMBER_INCORRECT": "Wrong phone number (number sent)",
    "MATCHED_PHONE_NUMBER_INCORRECT": "Wrong phone number (number matched by SuperDial)",
    "MEMBER_ID_INCORRECT": "Member ID not matched",
    "MEMBER_NOT_FOUND": "Member not found (member data not matched)",
    "CLAIM_NOT_FOUND": "Claim not found (claim data not matched)",
    "CLAIM_NUMBER_INCORRECT": "Claim number not matched",
    "CLAIM_CHARGE_AMOUNT_INCORRECT": "Charge amount not matched",
    "MEMBER_ID_MISSING": "Member ID missing",
    "MEMBER_NAME_MISSING": "Patient name missing",
    "PROVIDER_NAME_MISSING": "Provider name missing",
    "PASSCODE_MISSING": "Payer passcode missing",
    "PROVIDER_FACILITY_LOCATION_MISSING": "Facility location missing",
    "PTAN_INCORRECT": "PTAN not matched",
    "CLAIM_EFT_CHECK_NUMBER_INCORRECT": "Check / EFT number not matched",
    "MEMBER_NAME_INCORRECT": "Patient name not matched",
    "PROVIDER_ADDRESS_INCORRECT": "Provider address not matched",
    "PROVIDER_ID_INCORRECT": "Provider ID (NPI) not matched",
    "TAX_ID_INCORRECT": "Tax ID not matched",
    "PROVIDER_ID_MISSING": "Provider ID missing",
    "CLAIM_NUMBER_MISSING": "Claim number missing",
    "PROVIDER_OTHER_LICENSING_MISSING": "Other provider ID missing (e.g., LA Care provider #)",
    "PROVIDER_PTAN_MISSING": "PTAN missing",
    "PROVIDER_FACILITY_INFO_MISSING": "Facility name missing",
    "FACILITY_NAME_INCORRECT": "Facility name not matched",
    "CLAIM_EFT_CHECK_NUMBER_MISSING": "Check / EFT number missing",
    "MEMBER_SSN_MISSING": "Member SSN missing",
    "PROVIDER_NAME_INCORRECT": "Provider name not matched",
    "BEGINNING_DATE_OF_SERVICE_INCORRECT": "Date of service not matched",
    "MEDICARE_NUMBER_MISSING": "Medicare number (MBI) missing",
    "MEMBER_GROUP_MISSING": "Group number missing",
    "MEMBER_DATE_OF_BIRTH_INCORRECT": "Date of birth not matched",
    "MEMBER_ADDRESS_INCORRECT": "Member address not matched",
    "DATE_OF_INJURY_MISSING": "Date of injury missing",
}
DATA_MISSING_FROM_OTHER = {"missing_inputs", "input_missing"}
# Fields a payer may ask for that Health Prime does not send by policy. Not a Health Prime fix, so they count as Other.
NOT_REQUESTED_FIELDS = {"MEMBER_SSN_MISSING", "PASSCODE_MISSING"}
DATA_INCORRECT_FROM_OTHER = {"incorrect_inputs", "input_incorrect", "ivr_incorrect_inputs"}


def classify(err_cat, err_code, reason, we_chose=False):
    """Return (failure group, reason label) for one failed claim.

    Wrong-number ownership: MATCHED_PHONE_NUMBER_INCORRECT is SuperDial's (the attempt dialed a number from our directory
    or our agents) and INPUT_PHONE_NUMBER_INCORRECT is Health Prime's. The older PHONE_NUMBER_INCORRECT code has no
    provenance, so it is SuperDial's only when the dialed number differs from the number Health Prime sent (we_chose).
    """
    if err_code == "IVR_FAILURE":
        return NO_REP, REASON_LABEL[err_code]
    if err_code == "REQUIRES_OTHER_CHANNEL":
        return WRONG_DEPT, REASON_LABEL[err_code]
    if err_code == "UNABLE_TO_REACH_HUMAN_IN_TIME":
        return NO_REP, REASON_LABEL[err_code]
    if err_code == "PAYER_REFUSAL":
        return REFUSED, REASON_LABEL[err_code]
    if err_code == "MATCHED_PHONE_NUMBER_INCORRECT":
        return NUMBER_SD, "Wrong number (SuperDial chose it)"
    if err_code == "INPUT_PHONE_NUMBER_INCORRECT":
        return NUMBER_HP, "Wrong number (Health Prime sent it)"
    if err_code == "PHONE_NUMBER_INCORRECT":
        if we_chose:
            return NUMBER_SD, "Wrong number (SuperDial chose it)"
        return NUMBER_HP, "Wrong number (Health Prime sent it)"
    if err_code == "OTHER" or err_code == "":
        if reason in DATA_MISSING_FROM_OTHER:
            return DATA_MISSING, "Other required field missing"
        if reason in DATA_INCORRECT_FROM_OTHER:
            return DATA_INCORRECT, "Other field not matched"
        if reason == "phone":
            # Checked 11/30: every OTHER + "phone" final failure (11/2-11/25) has detail info_not_available, not a wrong number.
            return OTHER, "Payer said the information is not available"
        return OTHER, "Other"
    if err_code in NOT_REQUESTED_FIELDS:
        return OTHER, "Payer asked for a field Health Prime does not send (member SSN, payer passcode)"
    if err_cat == "NOT_FOUND":
        if err_code in ("FAX_NUMBER_INCORRECT", "REPRESENTATIVE_PHONE_NUMBER_INCORRECT"):
            return OTHER, "Other"
        if err_code.endswith("_MISSING"):
            return DATA_MISSING, REASON_LABEL.get(err_code, "Other required field missing")
        return DATA_INCORRECT, REASON_LABEL.get(err_code, "Other field not matched")
    return OTHER, "Other"


def norm_payer(raw: str) -> str:
    """Collapse case and spacing so 'UHC PLan' and 'Uhc Plan' group together."""
    s = re.sub(r"[^\x20-\x7e]", "", raw)
    s = re.sub(r"\s+", " ", s).strip()
    return s.title() if s else "(No payer name)"


def fmt_phone(p: str) -> str:
    return f"{p[0:3]}-{p[3:6]}-{p[6:]}" if len(p) == 10 else (p or "—")


FAMILIES = [
    ("Angeles IPA", r"angeles ipa"),
    ("Preferred IPA", r"preferred ipa"),
    ("LA Care", r"l\.?\s?a\.? care"),
    ("Anthem / Blue Cross of California", r"anthem|blue cross of ca|california bcbs|^blue cross\b(?!.*shield)"),
    # Blue Shield of California only: "Blue Cross Blue Shield of NE", out-of-state and federal Blue Shield plans are other Blue plans.
    ("Blue Shield of California", r"blue shield of ca|^(?!.*(blue cross|out of state|illinois|new jersey|horizon|idaho|ohio|arkansas|highmark|regence"
                                  r"|carefirst|\bmn\b|federal|community plan)).*blue shield"),
    ("Other BCBS plans", r"bcbs|blue cross|blue shield|empire|highmark|carefirst|regence|premera|wellmark|excellus|horizon"),
    ("UnitedHealthcare (incl. AARP, UBH, UMR)", r"united ?health|uhc|aarp|ubh|umr|pacificare"),
    ("Aetna (all lines)", r"aetna"),
    ("Cigna / HealthSpring", r"cigna|health ?spr"),
    ("Humana", r"humana"),
    ("Health Net", r"health ?net"),
    ("Allied Pacific (APC)", r"allied pacific"),
    ("Healthcare LA IPA", r"health ?care la"),
    ("Global Care", r"global care"),
    ("Molina", r"molina"),
    ("Healthfirst", r"healthfirst"),
    ("MetroPlus", r"metroplus"),
    ("Tricare / VA", r"tricare|veteran|\bva\b|champva"),
    ("Wellcare", r"wellcare"),
    ("Optum Care Network", r"optum"),
]


def family(name: str) -> str:
    for fam, pat in FAMILIES:
        if re.search(pat, name, re.I):
            return fam
    return name




def load_json(path: Path) -> dict:
    return json.loads(Path(path).read_text())


def week_label(w: str) -> str:
    """'2026-11-30' -> '11/30'."""
    d = dt.date.fromisoformat(w)
    return f"{d.month}/{d.day}"


def long_date(d: str) -> str:
    """'2026-11-30' -> 'November 30'."""
    x = dt.date.fromisoformat(d)
    return f"{x:%B} {x.day}"


def read_base(path: Path) -> list:
    """Parse base.psv into dict rows. A payer name with a newline splits one row over two lines; join them back."""
    out, buf = [], ""
    for line in Path(path).read_text().split("\n"):
        buf = f"{buf} {line}" if buf else line
        if buf.count("|") < 10:
            continue
        wk, due, payer, phone, status, cat, code, reason, n, dial_src, sent_phone = buf.split("|")
        buf = ""
        out.append(dict(wk=wk, due=due, payer_raw=payer, phone=phone, status=status, cat=cat, code=code, reason=reason,
                        n=int(n), dial_src=dial_src, sent_phone=sent_phone))
    return out
