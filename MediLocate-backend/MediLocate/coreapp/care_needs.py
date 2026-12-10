"""Care needs: what a patient asks for, mapped to how hospitals record it.

A hospital can record the same kind of care as a facility, a piece of
equipment or a service (for example "Dialysis Unit", "Dialysis Machine" and
"Dialysis"). A patient should not have to guess which one the hospital chose,
so each need lists every resource name that satisfies it. The names match the
options hospital administrators pick from in the dashboard
(MediLocate-frontend/src/constants/options.js).
"""

FACILITY = "FACILITY"
EQUIPMENT = "EQUIPMENT"
SERVICE = "SERVICE"

CATEGORIES = [
    ("EMERGENCY", "Emergency and critical care"),
    ("TESTS", "Tests and imaging"),
    ("TREATMENT", "Treatment and specialist care"),
    ("EQUIPMENT", "Medical equipment"),
]


def need(key, label, category, resources, keywords=()):
    return {
        "key": key,
        "label": label,
        "category": category,
        "resources": tuple(resources),
        "keywords": tuple(keywords),
    }


CARE_NEEDS = [
    # Emergency and critical care
    need("emergency", "Emergency care", "EMERGENCY",
         [(FACILITY, "Emergency Department"), (SERVICE, "Emergency Care")],
         ["casualty", "accident", "a&e", "trauma"]),
    need("icu", "Intensive care (ICU)", "EMERGENCY",
         [(FACILITY, "Intensive Care Unit (ICU)"), (SERVICE, "Intensive Care")],
         ["icu", "critical care"]),
    need("nicu", "Newborn intensive care (NICU)", "EMERGENCY",
         [(FACILITY, "Neonatal Intensive Care Unit (NICU)")],
         ["nicu", "newborn", "neonatal", "premature baby"]),
    need("ventilator", "Ventilator", "EMERGENCY",
         [(EQUIPMENT, "Ventilator")], ["breathing machine", "life support"]),
    need("oxygen", "Oxygen", "EMERGENCY",
         [(EQUIPMENT, "Oxygen Concentrator")], ["oxygen"]),
    need("blood", "Blood transfusion", "EMERGENCY",
         [(FACILITY, "Blood Bank"), (SERVICE, "Blood Transfusion")], ["blood"]),
    need("burns", "Burns care", "EMERGENCY",
         [(FACILITY, "Burn Unit")], ["burn"]),
    need("isolation", "Isolation ward", "EMERGENCY",
         [(FACILITY, "Isolation Ward")], ["infectious", "quarantine"]),

    # Tests and imaging
    need("laboratory", "Laboratory tests", "TESTS",
         [(FACILITY, "Laboratory"), (SERVICE, "Laboratory Services")],
         ["lab", "tests"]),
    need("radiology", "Radiology and imaging", "TESTS",
         [(FACILITY, "Radiology Department"), (SERVICE, "Radiology Services")],
         ["imaging", "scan"]),
    need("xray", "X-ray", "TESTS", [(EQUIPMENT, "X-ray Machine")], ["xray", "x ray"]),
    need("ct", "CT scan", "TESTS", [(EQUIPMENT, "CT Scanner")], ["ct scan", "cat scan"]),
    need("mri", "MRI scan", "TESTS", [(EQUIPMENT, "MRI Machine")], ["mri"]),
    need("ultrasound", "Ultrasound", "TESTS", [(EQUIPMENT, "Ultrasound Machine")], ["sonography"]),
    need("ecg", "ECG (heart tracing)", "TESTS", [(EQUIPMENT, "ECG Machine")], ["ecg", "ekg"]),

    # Treatment and specialist care
    need("surgery", "Surgery", "TREATMENT",
         [(FACILITY, "Operating Theatre"), (SERVICE, "Surgery")],
         ["theatre", "operation"]),
    need("maternity", "Maternity and childbirth", "TREATMENT",
         [(FACILITY, "Maternity Ward"), (SERVICE, "Maternity Services")],
         ["delivery", "birth", "pregnancy", "labour"]),
    need("dialysis", "Dialysis", "TREATMENT",
         [(FACILITY, "Dialysis Unit"), (EQUIPMENT, "Dialysis Machine"), (SERVICE, "Dialysis")],
         ["kidney", "renal"]),
    need("paediatrics", "Children's care", "TREATMENT",
         [(FACILITY, "Paediatric Ward"), (SERVICE, "Paediatrics")],
         ["child", "children", "pediatric", "paediatric"]),
    need("admission", "Hospital admission (general ward)", "TREATMENT",
         [(FACILITY, "General Ward")], ["ward", "admission", "bed"]),
    need("outpatient", "Outpatient clinic", "TREATMENT",
         [(FACILITY, "Outpatient Clinic")], ["clinic", "opd"]),
    need("pharmacy", "Pharmacy", "TREATMENT",
         [(FACILITY, "Pharmacy"), (SERVICE, "Pharmacy Services")],
         ["medicine", "drugs", "chemist"]),
    need("cardiology", "Heart care (cardiology)", "TREATMENT",
         [(SERVICE, "Cardiology")], ["heart", "cardiac"]),
    need("oncology", "Cancer care (oncology)", "TREATMENT",
         [(SERVICE, "Oncology")], ["cancer", "chemotherapy"]),
    need("orthopaedics", "Bone and fracture care", "TREATMENT",
         [(SERVICE, "Orthopaedics")], ["bone", "fracture", "orthopedic"]),
    need("mental_health", "Mental health care", "TREATMENT",
         [(SERVICE, "Mental Health Services")], ["psychiatric", "mental"]),
    need("dental", "Dental care", "TREATMENT",
         [(SERVICE, "Dental Care")], ["dentist", "teeth", "tooth"]),

    # Other equipment
    need("patient_monitor", "Patient monitor", "EQUIPMENT", [(EQUIPMENT, "Patient Monitor")]),
    need("infusion_pump", "Infusion pump", "EQUIPMENT", [(EQUIPMENT, "Infusion Pump")]),
    need("defibrillator", "Defibrillator", "EQUIPMENT", [(EQUIPMENT, "Defibrillator")]),
    need("anaesthesia", "Anaesthesia machine", "EQUIPMENT",
         [(EQUIPMENT, "Anaesthesia Machine")], ["anesthesia"]),
    need("incubator", "Baby incubator", "EQUIPMENT", [(EQUIPMENT, "Incubator")]),
    need("suction", "Suction machine", "EQUIPMENT", [(EQUIPMENT, "Suction Machine")]),
    need("autoclave", "Autoclave (sterilisation)", "EQUIPMENT", [(EQUIPMENT, "Autoclave")]),
]

CARE_NEEDS_BY_KEY = {item["key"]: item for item in CARE_NEEDS}


def need_for_resource(capability_type, name):
    """Return the need a resource belongs to, or None for an "Other" name."""
    lookup = name.casefold()
    for item in CARE_NEEDS:
        for resource_type, resource_name in item["resources"]:
            if resource_type == capability_type and resource_name.casefold() == lookup:
                return item
    return None
