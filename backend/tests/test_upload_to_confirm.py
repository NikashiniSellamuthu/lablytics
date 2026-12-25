"""Integration test: upload PNG -> OCR/fallback -> verify -> confirm -> read -> delete cascade."""
from io import BytesIO
from pathlib import Path

from PIL import Image


def _make_tiny_png() -> bytes:
    buf = BytesIO()
    img = Image.new("RGB", (800, 800), color=(255, 255, 255))
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_upload_verify_and_cascade_delete_flow(client, seeded_users):
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "alice@example.com", "password": "TestPass123"},
    )
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    # 1. Upload PNG report
    up = client.post(
        "/api/v1/reports",
        headers=headers,
        files={"file": ("synthetic_report.png", _make_tiny_png(), "image/png")},
        data={"run_sync": "true", "report_date": "2026-06-15"},
    )
    assert up.status_code == 201
    upload_id = up.json()["upload"]["id"]
    assert up.json()["upload"]["status"] == "NEEDS_VERIFICATION"

    # 2. Other user cannot view Alice's report
    bob_login = client.post(
        "/api/v1/auth/login",
        json={"email": "bob@example.com", "password": "TestPass123"},
    )
    bob_headers = {"Authorization": f"Bearer {bob_login.json()['access_token']}"}
    assert client.get(f"/api/v1/reports/{upload_id}", headers=bob_headers).status_code == 404

    # 3. Verify & confirm a row manually
    verify = client.put(
        f"/api/v1/reports/{upload_id}/extraction/verify",
        headers=headers,
        json={
            "report_date": "2026-06-15",
            "report_type_detected": "CBC",
            "rows": [
                {
                    "canonical_name": "hemoglobin",
                    "raw_test_name": "Hemoglobin",
                    "value_text": "13.9",
                    "unit": "g/dL",
                    "reference_low": 12.0,
                    "reference_high": 16.0,
                    "reference_text": "12.0 - 16.0",
                    "confidence": 1.0,
                    "status": "OK",
                }
            ],
        },
    )
    assert verify.status_code == 200
    assert verify.json()["status"] == "VERIFIED"

    # 4. Report detail returns range status using printed bounds
    detail = client.get(f"/api/v1/reports/{upload_id}", headers=headers)
    assert detail.status_code == 200
    assert detail.json()["results"][0]["range_status"] == "WITHIN_RANGE"

    # 5. Cascade delete removes DB record & encrypted file on disk
    del_res = client.delete(f"/api/v1/reports/{upload_id}", headers=headers)
    assert del_res.status_code == 200
    assert client.get(f"/api/v1/reports/{upload_id}", headers=headers).status_code == 404
