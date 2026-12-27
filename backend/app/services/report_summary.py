
def generate_report_summary(analysis):
    """
    Generate a basic summary from extracted laboratory parameters.
    This is an informational summary, not a medical diagnosis.
    """

    parameters = analysis.get("parameters", [])

    if not parameters:
        return {
            "summary": "No laboratory parameters were extracted.",
            "total_parameters": 0,
            "flagged_parameters": [],
            "message": "Please verify the original report."
        }

    flagged = []

    for item in parameters:
        status = item.get("status", "")

        if "Above" in status or "Below" in status:
            flagged.append({
                "test_name": item.get("test_name"),
                "value": item.get("value"),
                "unit": item.get("unit"),
                "status": status
            })

    if flagged:
        summary = (
            f"{len(flagged)} of {len(parameters)} extracted "
            "parameters are outside the reference ranges "
            "printed in the report."
        )
    else:
        summary = (
            "No extracted parameters were flagged as outside "
            "the reference ranges printed in the report."
        )

    return {
        "summary": summary,
        "total_parameters": len(parameters),
        "flagged_parameters": flagged,
        "message": (
            "This is an automated comparison with the report's "
            "printed reference ranges, not a medical diagnosis."
        )
    }
