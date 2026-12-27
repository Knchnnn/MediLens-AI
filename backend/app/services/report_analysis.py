
import re


TABLE_PATTERN = re.compile(
    r"^\s*(?P<name>[A-Za-z][A-Za-z0-9 /()._%+-]*?)"
    r"\s+(?P<value>-?\d+(?:\.\d+)?)"
    r"\s*(?P<unit>[A-Za-zµμ/%^\\]+)?"
    r"\s+(?P<low>-?\d+(?:\.\d+)?)"
    r"\s*[-–—]\s*"
    r"(?P<high>-?\d+(?:\.\d+)?)"
    r"\s*(?P<range_unit>[A-Za-zµμ/%^\\]+)?\s*$",
    re.IGNORECASE
)

COLON_PATTERN = re.compile(
    r"^\s*(?P<name>[A-Za-z][A-Za-z0-9 /()._%+-]{1,40}?)"
    r"\s*:\s*"
    r"(?P<value>-?\d+(?:\.\d+)?)"
    r"\s*(?P<unit>[A-Za-zµμ/%^\\]+)?"
    r"\s*[\(\[]"
    r"\s*(?P<low>-?\d+(?:\.\d+)?)"
    r"\s*[-–—]\s*"
    r"(?P<high>-?\d+(?:\.\d+)?)"
    r"\s*[\)\]]\s*$",
    re.IGNORECASE
)

VALUE_ONLY_PATTERN = re.compile(
    r"^\s*(?P<name>[A-Za-z][A-Za-z0-9 /()._%+-]{1,40}?)"
    r"\s+(?P<value>-?\d+(?:\.\d+)?)"
    r"\s*(?P<unit>[A-Za-zµμ/%^\\°]+)?\s*$",
    re.IGNORECASE
)

# Avoid interpreting report headings and patient details as test results.
EXCLUDED_NAMES = {
    "lab report", "patient name", "date", "age gender",
    "ipd no", "observed values", "biological ref range",
    "bio chemistry", "renal function test", "rft",
    "liver function test", "lft", "conclusion",
    "recommendations", "end of report"
}


def classify_report_type(text: str) -> dict:
    content = (text or "").lower()

    detected = []

    if any(term in content for term in [
        "standard 12-lead ecg", "electrocardiogram",
        "qrs:", "qtc:", "monomorphic", "sinus rhythm"
    ]):
        detected.append("ECG")

    if any(term in content for term in [
        "complete blood count", "haemoglobin", "hemoglobin",
        "platelet count", "wbc", "rbc", "mcv"
    ]):
        detected.append("CBC")

    if any(term in content for term in [
        "renal function test", "blood urea",
        "serum creatinine", "serum uric acid"
    ]):
        detected.append("RFT")

    if any(term in content for term in [
        "liver function test", "sgot", "sgpt",
        "alanine aminotransferase", "aspartate aminotransferase"
    ]):
        detected.append("LFT")

    if any(term in content for term in [
        "thyroid profile", "tsh", "free t3", "free t4"
    ]):
        detected.append("THYROID")

    if any(term in content for term in [
        "lipid profile", "total cholesterol", "triglycerides",
        "hdl cholesterol", "ldl cholesterol"
    ]):
        detected.append("LIPID_PROFILE")

    if any(term in content for term in [
        "blood glucose", "fasting blood sugar", "random blood sugar",
        "rbs", "hba1c"
    ]):
        detected.append("GLUCOSE")

    if not detected:
        report_type = "UNKNOWN"
    elif len(detected) == 1:
        report_type = detected[0]
    else:
        report_type = "MULTI_PANEL_LAB" if "ECG" not in detected else "MULTI_TYPE"

    return {
        "report_type": report_type,
        "detected_sections": detected,
        "message": "Classification is based on text keywords and requires verification."
    }


def analyze_report_text(text: str) -> dict:
    results = []

    if not text or not text.strip():
        return {
            "parameters": [],
            "total_parameters_found": 0,
            "message": "No readable medical text was found."
        }

    for line in text.splitlines():
        cleaned_line = line.strip()

        if not cleaned_line:
            continue

        match = TABLE_PATTERN.match(cleaned_line)

        if not match:
            match = COLON_PATTERN.match(cleaned_line)

        if match:
            name = match.group("name").strip()
            value = float(match.group("value"))
            low = float(match.group("low"))
            high = float(match.group("high"))

            observed_unit = (match.group("unit") or "").strip()
            range_unit = (
                match.groupdict().get("range_unit") or ""
            ).strip()

            if low > high:
                continue

            unit_mismatch = bool(
                observed_unit and range_unit
                and observed_unit.lower() != range_unit.lower()
            )

            if unit_mismatch:
                status = "Needs verification - unit mismatch"
            elif value < low:
                status = "Below report reference range"
            elif value > high:
                status = "Above report reference range"
            else:
                status = "Within report reference range"

            results.append({
                "test_name": name,
                "value": value,
                "unit": observed_unit or range_unit,
                "reference_range": {
                    "minimum": low,
                    "maximum": high
                },
                "status": status,
                "source_text": cleaned_line,
                "verification_required": True,
                "observed_unit": observed_unit,
                "reference_unit": range_unit,
                "unit_mismatch": unit_mismatch,
                "ocr_review_required": unit_mismatch,
                "confidence_level": (
                    "Low" if unit_mismatch
                    else "High"
                ),
                "review_required": unit_mismatch,
            })
            

            continue

        # Extract a value even when no reference range is printed.
        match = VALUE_ONLY_PATTERN.match(cleaned_line)

        if match:
            name = match.group("name").strip()

            if name.lower() in EXCLUDED_NAMES:
                continue

            results.append({
                "test_name": name,
                "value": float(match.group("value")),
                "unit": (match.group("unit") or "").strip(),
                "reference_range": None,
                "status": "Reference range not provided",
                "source_text": cleaned_line,
                "verification_required": True,
                "ocr_review_required": True,
                "confidence_level": "Medium",
                "review_required": True
            })
                

    return {
        "parameters": results,
        "total_parameters_found": len(results),
        "message": (
            "Extracted values are transcribed from the report. "
            "Verify them against the original document. "
            "No clinical diagnosis is performed."
        )
    }
