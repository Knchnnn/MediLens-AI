import re
NUM = r"\d+(?:\.\d+)?"
LINE = re.compile(
    rf"^(?P<name>[A-Za-z][A-Za-z0-9 /()._+-]*?)\s*[:|]?\s+(?P<value>{NUM})(?:\s+[HL*]\b)?"
    rf"\s*(?P<unit>[A-Za-zµμ/%][A-Za-z0-9µμ/%^.]*)??\s*[(\[|]?\s*"
    rf"(?:(?P<low>{NUM})\s*(?:-|–|—|to)\s*(?P<high>{NUM})|(?P<op><=?|>=?)\s*(?P<limit>{NUM}))"
    rf"\s*[)\]]?(?:\s*\S{{1,12}})?\s*[HL*]?$")

def status_of(value, low, high):
    if low is None and high is None: return "Reference range not provided"
    if low is not None and value < low: return "Below report reference range"
    if high is not None and value > high: return "Above report reference range"
    return "Within report reference range"

def analyze_report_text(text):
    found = []
    for raw in (text or "").splitlines():
        line = re.sub(r"(?<=\d),(?=\d)", "", raw.strip().strip("|").strip()).replace("\\", "/")
        m = LINE.match(line)
        if not m: continue
        low, high = m["low"], m["high"]
        if m["op"]:
            low, high = (None, m["limit"]) if "<" in m["op"] else (m["limit"], None)
        low, high = (float(x) if x else None for x in (low, high))
        value = float(m["value"])
        found.append({"test_name": m["name"].strip(), "value": value, "unit": m["unit"] or "",
                      "low": low, "high": high, "status": status_of(value, low, high)})
    return found
