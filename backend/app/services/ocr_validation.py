
import re

ECG_FIELDS = {
    "HR": ["HR", "Heart Rate"],
    "PQ": ["PQ", "PR"],
    "QRS": ["QRS"],
    "QTc": ["QTc", "QT"],
    "ST": ["ST"],
    "T_WAVE": ["T", "T Wave", "Tt"]
}


def validate_ecg_text(text: str) -> dict:

    if not text or not text.strip():
        return {
            "is_ecg_report": False,
            "measurements": [],
            "total_fields_found": 0,
            "message": "No readable text available."
        }

    measurements = []

    for line in text.splitlines():
        cleaned_line = line.strip()

        for field, labels in ECG_FIELDS.items():
            matched_label = None
            raw_value = None

            for label in labels:
                pattern = rf"^{re.escape(label)}\s*:\s*(.+)$"
                match = re.match(pattern, cleaned_line, re.IGNORECASE)

                if match:
                    matched_label = label
                    raw_value = match.group(1).strip()
                    break

            if matched_label is None:
                continue

            status = "Needs review"
            reason = "Please verify against the original report."

            if field == "HR":
                if re.fullmatch(r"\d+(?:\.\d+)?\s*(?:bpm)?", raw_value, re.IGNORECASE):
                    status = "Format accepted"
                    reason = "Heart rate text format recognised."

            elif field in ["PQ", "QRS", "QTc"]:
                numeric_match = re.fullmatch(
                    r"(\d+(?:\.\d+)?)\s*(s|ms)?",
                    raw_value,
                    re.IGNORECASE
                )

                if numeric_match:
                    number = numeric_match.group(1)
                    unit = numeric_match.group(2)

                    if "." not in number:
                        reason = "Possible missing decimal point."
                    elif not unit:
                        reason = "Measurement unit is missing."
                    else:
                        status = "Format accepted"
                        reason = "Numeric value and unit detected."
                else:
                    reason = "Measurement could not be parsed reliably."

            elif field in ["ST", "T_WAVE"]:
                status = "Text detected"
                reason = "Description preserved for manual review."

            measurements.append({
                "field": field,
                "label": matched_label,
                "raw_value": raw_value,
                "status": status,
                "reason": reason
            })

            break

    return {
        "is_ecg_report": bool(measurements),
        "measurements": measurements,
        "total_fields_found": len(measurements),
        "message": (
            "This checks OCR formatting only, not ECG clinical meaning. "
            "Verify all measurements against the original report."
        )
    }
