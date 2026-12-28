from io import BytesIO
import cv2, numpy as np, pymupdf, pytesseract
from PIL import Image, ImageOps
from app.services.report_analysis import analyze_report_text

MAX_FILE_SIZE = 10 * 1024 * 1024

def ocr(image):
    gray = np.array(ImageOps.exif_transpose(image).convert("L"))
    if gray.shape[1] < 2000:
        gray = cv2.resize(gray, None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
    ink = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)[1]
    ruled = cv2.bitwise_or(
        cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((1, 80), np.uint8)),
        cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((80, 1), np.uint8)))
    no_lines = gray.copy()
    no_lines[cv2.dilate(ruled, np.ones((3, 3), np.uint8)) > 0] = 255
    # Read with and without table lines, keep whichever yields more results.
    reads = [read_lines(a) for a in (gray, no_lines)]
    return max(reads, key=lambda r: sum(len(analyze_report_text(line)) for line, _ in r))

def read_lines(array):
    d = pytesseract.image_to_data(array, config="--psm 6", output_type=pytesseract.Output.DICT)
    lines = {}
    for i, word in enumerate(d["text"]):
        if word.strip():
            key = (d["block_num"][i], d["par_num"][i], d["line_num"][i])
            lines.setdefault(key, []).append((word, float(d["conf"][i])))
    # A line is only as reliable as its least certain word.
    return [(" ".join(w for w, _ in ws), round(max(0, min(c for _, c in ws)) / 100, 2)) for ws in lines.values()]

def extract_lines(data, filename):
    if not data or len(data) > MAX_FILE_SIZE:
        raise ValueError("File must be between 1 byte and 10 MB.")
    ext = filename.lower().rsplit(".", 1)[-1]
    if ext not in {"pdf", "png", "jpg", "jpeg"}:
        raise ValueError("Only PDF, JPG and PNG files are supported.")
    try:
        if ext != "pdf":
            image = Image.open(BytesIO(data))
            if image.width * image.height > 25_000_000: raise ValueError("Image is too large.")
            return ocr(image)
        with pymupdf.open(stream=data, filetype="pdf") as doc:
            if doc.page_count > 20: raise ValueError("Maximum 20 pages.")
            pages = []
            for page in doc:
                text = page.get_text(sort=True).strip()
                pages += [(l, 1.0) for l in text.splitlines()] if text else ocr(Image.open(BytesIO(page.get_pixmap(dpi=250).tobytes("png"))))
            return pages
    except ValueError: raise
    except Exception as error: raise ValueError("Could not read this file.") from error
