import os, sys, tempfile
from io import BytesIO
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-that-is-long-enough-123456")
os.environ["MONGO_URL"] = "mock"
os.chdir(tempfile.mkdtemp())
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw, ImageFont
from app.main import app
from app.auth.database import create_indexes
from app.services.answer_check import check_answer
from app.services.report_analysis import analyze_report_text

def test_parser():
    text = """Serum Creatinine 2.1 mg/dL 0.6-1.2 H
HDL 35 mg/dL > 40
Total Cholesterol 240 mg/dL < 200
Platelet Count 2,50,000 /cumm 150000 - 410000
Age 45
Phone 9876543210"""
    assert [p["status"].split()[0] for p in analyze_report_text(text)] == ["Above", "Below", "Above", "Within"]

def bordered_table():
    image = Image.new("L", (1000, 220), 255)
    draw, font = ImageDraw.Draw(image), ImageFont.load_default(24)
    for i, row in enumerate([("Hemoglobin", "10.5", "g/dL", "12 - 16"), ("Sodium", "139", "mmol/L", "135 - 145")]):
        y = 40 + i * 60
        for x, cell in zip((30, 340, 500, 700), row):
            draw.text((x, y), cell, font=font, fill=0)
        for x in (20, 320, 480, 680, 980):
            draw.line((x, y - 18, x, y + 42), fill=0, width=2)
        draw.line((20, y - 18, 980, y - 18), fill=0, width=2)
        draw.line((20, y + 42, 980, y + 42), fill=0, width=2)
    buffer = BytesIO()
    image.save(buffer, "PNG")
    return buffer.getvalue()

def test_flow():
    create_indexes()
    client = TestClient(app)
    def login(name):
        client.post("/api/auth/register", json={"username": name, "email": f"{name}@example.com", "password": "password123", "consent": True})
        token = client.post("/api/auth/login", data={"username": name, "password": "password123"}).json()["access_token"]
        return {"Authorization": f"Bearer {token}"}
    alice, bob = login("alice"), login("bob")
    report = client.post("/api/reports", headers=alice, files={"file": ("r.png", bordered_table(), "image/png")}).json()
    assert len(report["parameters"]) == 2, report
    assert client.post("/api/ask", headers=alice, json={"question": "hi", "report_id": report["id"]}).status_code == 400
    body = {"report_date": "2026-12-01", "parameters": report["parameters"]}
    saved = client.put(f"/api/reports/{report['id']}", headers=alice, json=body).json()
    assert saved["verified"] and saved["parameters"][0]["status"].startswith("Below")
    assert client.delete(f"/api/reports/{report['id']}", headers=bob).status_code == 404
    assert client.post("/api/ask", json={"question": "hi"}).status_code == 401
    assert client.delete(f"/api/reports/{report['id']}", headers=alice).status_code == 200
    assert client.get("/api/reports/compare", headers=alice).status_code == 200
    assert client.delete("/api/users/me", headers=bob).status_code == 200

def test_answer_check():
    assert len(check_answer("You have disease. Value 99", "value 5", False)) == 3
    assert check_answer("Your value is 5", "value 5.0", True) == []
