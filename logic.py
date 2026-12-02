import json
from datetime import date

NACIRA_NOTE = "Demander une heure en + à Nacira OU demander une sortie anticipée pour Anna"

def get_default_day(date_str: str) -> dict:
    d = date.fromisoformat(date_str)
    wd = d.weekday()  # 0=lun, 1=mar, 2=mer, 3=jeu, 4=ven, 5=sam, 6=dim
    if wd == 2:  # Mercredi pré-rempli par défaut
        return {
            "date": date_str,
            "marine": {"am": "Maison", "pm": "Maison", "note": ""},
            "guillaume": {"am": "Bureau", "pm": "Bureau", "note": ""},
            "mode": "maison_marine",
            "morning": {"marine": "", "guillaume": ""},
            "evening": {"marine": "", "guillaume": ""},
            "reminders": []
        }
    return {
        "date": date_str,
        "marine": {"am": "", "pm": "", "note": ""},
        "guillaume": {"am": "", "pm": "", "note": ""},
        "mode": "normal",
        "morning": {"marine": "", "guillaume": ""},
        "evening": {"marine": "", "guillaume": ""},
        "reminders": []
    }

def apply_status_rules(day_json: str, changed_person: str) -> str:
    day = json.loads(day_json)
    if day.get("mode") != "normal":
        return json.dumps(day)

    wd = date.fromisoformat(day["date"]).weekday()  # 0=lun, 1=mar, 2=mer, 3=jeu, 4=ven
    m_am = day["marine"]["am"]
    m_pm = day["marine"]["pm"]
    g_am = day["guillaume"]["am"]
    g_pm = day["guillaume"]["pm"]

    # --- Règles MATIN ---
    if wd in (0, 1, 3, 4) and m_am == "Bureau" and g_am == "Bureau":
        day["morning"]["marine"] = "Anna"
        day["morning"]["guillaume"] = "Antoine"
    elif wd == 4 and m_am == "Bureau" and g_am == "TT":
        day["morning"]["marine"] = "Anna"
        day["morning"]["guillaume"] = "Antoine"
    else:
        if changed_person == "marine":
            if m_am == "Bureau":
                day["morning"]["marine"] = "Anna"
            elif m_am == "TT":
                day["morning"]["marine"] = "Antoine"
                day["morning"]["guillaume"] = "Anna"
        elif changed_person == "guillaume":
            if g_am == "TT":
                day["morning"]["guillaume"] = "Antoine"

    # --- Règles SOIR ---
    if wd == 4 and m_pm == "Bureau" and g_pm == "TT":
        day["evening"]["guillaume"] = "Anna ➔ Antoine"
        day["evening"]["marine"] = ""
    elif wd == 4 and m_pm == "Bureau" and g_pm == "Bureau":
        day["evening"]["marine"] = "Anna ➔ Antoine"
        day["evening"]["guillaume"] = ""
    elif wd in (0, 1, 3) and m_pm == "Bureau" and g_pm == "Bureau":
        day["evening"]["marine"] = "Anna ➔ Antoine"
        day["evening"]["guillaume"] = ""
        reminders = day.setdefault("reminders", [])
        if not any(r.get("text") == NACIRA_NOTE for r in reminders):
            reminders.append({"text": NACIRA_NOTE, "done": False})
    else:
        if changed_person == "marine":
            if m_pm == "Bureau":
                day["evening"]["marine"] = "Anna"
            elif m_pm == "TT":
                day["evening"]["marine"] = "Antoine"
                day["evening"]["guillaume"] = "Anna"
        elif changed_person == "guillaume":
            if g_pm == "TT":
                day["evening"]["guillaume"] = "Antoine"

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
