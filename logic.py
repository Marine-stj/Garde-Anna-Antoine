import json
from datetime import date

OPT_NACIRA = "Heure supp Nacira (17h40)"
OPT_EARLY_ANNA = "Sortie anticipée Anna (16h40)"

def get_default_day(date_str: str) -> dict:
    d = date.fromisoformat(date_str)
    wd = d.weekday()  # 0=lun, 1=mar, 2=mer, 3=jeu, 4=ven, 5=sam, 6=dim
    if wd == 2:
        return {
            "date": date_str,
            "marine": {"am": "Maison", "pm": "Maison", "note": ""},
            "guillaume": {"am": "Bureau", "pm": "Bureau", "note": ""},
            "mode": "maison_marine",
            "morning": {"marine": "", "guillaume": ""},
            "evening": {"marine": "", "guillaume": ""},
            "note": "",
            "reminders": []
        }
    return {
        "date": date_str,
        "marine": {"am": "", "pm": "", "note": ""},
        "guillaume": {"am": "", "pm": "", "note": ""},
        "mode": "normal",
        "morning": {"marine": "", "guillaume": ""},
        "evening": {"marine": "", "guillaume": ""},
        "note": "",
        "reminders": []
    }

def _compute_slot(wd: int, is_evening: bool, m_st: str, g_st: str) -> tuple[str, str]:
    if m_st == "Bureau" and g_st == "Bureau":
        if not is_evening:
            return ("Anna", "Antoine")
        if wd in (0, 1, 3, 4):
            return ("Anna ➔ Antoine", "")
        return ("Anna", "")

    if m_st == "Bureau" and g_st == "TT":
        if is_evening and wd == 4:
            return ("", "Anna ➔ Antoine")
        return ("Anna", "Antoine")

    if m_st == "TT":
        return ("Antoine", "Anna")

    if m_st == "Bureau":
        return ("Anna", "")

    if g_st == "TT":
        return ("", "Antoine")

    return ("", "")

def apply_status_rules(day_json: str, changed_person: str = "") -> str:
    day = json.loads(day_json)
    if day.get("mode") != "normal":
        return json.dumps(day)

    wd = date.fromisoformat(day["date"]).weekday()
    m_am = day["marine"]["am"]
    m_pm = day["marine"]["pm"]
    g_am = day["guillaume"]["am"]
    g_pm = day["guillaume"]["pm"]

    m_morn, g_morn = _compute_slot(wd, False, m_am, g_am)
    m_eve, g_eve = _compute_slot(wd, True, m_pm, g_pm)

    day["morning"]["marine"] = m_morn
    day["morning"]["guillaume"] = g_morn
    day["evening"]["marine"] = m_eve
    day["evening"]["guillaume"] = g_eve

    reminders = day.setdefault("reminders", [])
    needs_evening_opt = wd in (0, 1, 3) and m_pm == "Bureau" and g_pm == "Bureau"
    if needs_evening_opt:
        has_choice = any(r.get("text") in (OPT_NACIRA, OPT_EARLY_ANNA) for r in reminders)
        if not has_choice:
            reminders.append({"text": OPT_NACIRA, "done": False})
    else:
        day["reminders"] = [
            r for r in reminders if r.get("text") not in (OPT_NACIRA, OPT_EARLY_ANNA)
        ]

    return json.dumps(day)

def validate_day(day_json: str) -> str:
    day = json.loads(day_json)
    if day.get("mode") != "normal":
        return json.dumps([])

    is_blank = (
        not day["marine"]["am"] and not day["marine"]["pm"]
        and not day["guillaume"]["am"] and not day["guillaume"]["pm"]
        and not day["morning"]["marine"] and not day["morning"]["guillaume"]
        and not day["evening"]["marine"] and not day["evening"]["guillaume"]
    )
    if is_blank:
        return json.dumps([])

    warnings = []
    for slot, label in [("morning", "Matin"), ("evening", "Soir")]:
        m = day.get(slot, {}).get("marine", "")
        g = day.get(slot, {}).get("guillaume", "")
        combined = f"{m} {g}"
        for kid in ["Anna", "Antoine"]:
            count = combined.count(kid)
            if count == 0:
                warnings.append(f"{label} : {kid} non assigné(e)")
            elif count > 1:
                warnings.append(f"{label} : {kid} en double")
    return json.dumps(warnings)

def is_day_complete(day_json: str) -> bool:
    day = json.loads(day_json)
    if day.get("mode") != "normal":
        return True
    has_work = bool(
        day.get("marine", {}).get("am")
        and day.get("marine", {}).get("pm")
        and day.get("guillaume", {}).get("am")
        and day.get("guillaume", {}).get("pm")
    )
    if not has_work:
        return False
    warnings = json.loads(validate_day(day_json))
    return len(warnings) == 0
