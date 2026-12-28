import re

def check_answer(answer, evidence, has_sources):
    """Rule-based warnings. This cannot prove an answer is correct."""
    warnings = []
    known = {float(n) for n in re.findall(r"\d+(?:\.\d+)?", evidence)}
    body = re.sub(r"(?m)^\s*\d+[.)]\s", "", answer)
    unknown = sorted({n for n in re.findall(r"\d+(?:\.\d+)?", body) if float(n) not in known})
    if unknown:
        warnings.append("These numbers are not in your report or the sources: " + ", ".join(unknown[:8]))
    if re.search(r"\b(you have|you are suffering|this confirms|you should take)\b", answer, re.I):
        warnings.append("Part of this answer sounds like a diagnosis or treatment advice. Do not rely on it.")
    if not has_sources:
        warnings.append("No medical reference was found for this answer.")
    return warnings
