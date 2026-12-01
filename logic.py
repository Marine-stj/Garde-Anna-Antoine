import json
from datetime import date, timedelta

def get_default_day(date_str: str) -> dict:
    d = date.fromisoformat(date_str)
    wd = d.weekday()  # 0=lun ... 2=mer ... 5=sam, 6=dim
    if wd >= 5:
        return {
            "date": date_str,
            "marine": {"am": "Repos", "pm": "Repos", "note": ""},
            "guillaume": {"am": "Repos", "pm": "Repos", "note": ""},
            "mode": "weekend",
            "morning": {"marine": "", "guillaume": ""},
            "evening": {"marine": "", "guillaume": ""},
            "reminders": []
        }
    if wd == 2:  # Mercredi par défaut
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
        "marine": {"am": "Bureau", "pm": "Bureau", "note": ""},
        "guillaume": {"am": "TT", "pm": "TT", "note": ""},
        "mode": "normal",
        "morning": {"marine": "Anna", "guillaume": "Antoine"},
        "evening": {"marine": "Anna", "guillaume": "Antoine"},
        "reminders": []
    }

def validate_day(day_json: str) -> str:
    day = json.loads(day_json)
    if day.get("mode") != "normal":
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
