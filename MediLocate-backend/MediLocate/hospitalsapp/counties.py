"""Kenya's 47 counties and helpers that keep county values consistent.

Hospitals store their county as "<Name> County" (for example "Nairobi County").
Searches accept either form ("Nairobi" or "Nairobi County").
"""

from django.db.models import Q

KENYA_COUNTIES = [
    "Baringo", "Bomet", "Bungoma", "Busia", "Elgeyo-Marakwet", "Embu", "Garissa",
    "Homa Bay", "Isiolo", "Kajiado", "Kakamega", "Kericho", "Kiambu", "Kilifi",
    "Kirinyaga", "Kisii", "Kisumu", "Kitui", "Kwale", "Laikipia", "Lamu", "Machakos",
    "Makueni", "Mandera", "Marsabit", "Meru", "Migori", "Mombasa", "Murang'a",
    "Nairobi", "Nakuru", "Nandi", "Narok", "Nyamira", "Nyandarua", "Nyeri",
    "Samburu", "Siaya", "Taita-Taveta", "Tana River", "Tharaka-Nithi", "Trans Nzoia",
    "Turkana", "Uasin Gishu", "Vihiga", "Wajir", "West Pokot",
]

_COUNTY_LOOKUP = {name.casefold(): name for name in KENYA_COUNTIES}


def county_base_name(value):
    """Return the official county name without the "County" suffix, or None."""
    text = " ".join(str(value or "").replace("’", "'").split())
    if text.casefold().endswith(" county"):
        text = text[: -len(" county")]
    return _COUNTY_LOOKUP.get(text.casefold())


def normalize_county(value):
    """Store a known county as "<Name> County"; keep any other value as typed."""
    base = county_base_name(value)
    if base:
        return f"{base} County"
    return " ".join(str(value or "").split())


def county_filter(value, field="region"):
    """Match a county whether it is stored with or without the "County" suffix."""
    base = county_base_name(value)
    if not base:
        return Q(**{f"{field}__iexact": value.strip()})
    return Q(**{f"{field}__iexact": base}) | Q(**{f"{field}__iexact": f"{base} County"})
