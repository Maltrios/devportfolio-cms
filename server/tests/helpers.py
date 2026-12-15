from io import BytesIO

from PIL import Image

from services.security import hash_password

ADMIN_USERNAME = "kamil"
ADMIN_EMAIL = "kamil@example.com"
PASSWORD = "SuperTajneHaslo123!"
PASSWORD_HASH = hash_password(PASSWORD)

PDF_BYTES = (
    b"%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n"
    b"trailer\n<< /Root 1 0 R >>\n%%EOF\n"
)


def image_bytes(fmt: str = "PNG", size=(1600, 1000)) -> bytes:
    buffer = BytesIO()
    Image.new("RGB", size, (30, 90, 200)).save(buffer, fmt)
    return buffer.getvalue()


def make_project(client, title="Projekt", published=True, technologies=None, **extra):
    body = {
        "title_pl": title,
        "description_pl": f"Opis: {title}",
        "technologies": technologies or ["React"],
        "is_published": published,
        **extra,
    }
    response = client.post("/api/admin/projects", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def make_certificate(client, name="Certyfikat", issuer="Meta",
                     obtained_at="2025-01-01", **extra):
    body = {
        "name": name,
        "issuer": issuer,
        "obtained_at": obtained_at,
        "credential_url": "https://example.com/certificate",
        **extra,
    }
    response = client.post("/api/admin/certificates", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def make_experience(client, position="Frontend Developer", company="Acme",
                    start_date="2024-01-01", **extra):
    body = {
        "position": position,
        "company": company,
        "start_date": start_date,
        "description_pl": "Opis",
        **extra,
    }
    if "is_current" not in body and "end_date" not in body:
        body["is_current"] = True
    response = client.post("/api/admin/experiences", json=body)
    assert response.status_code == 201, response.text
    return response.json()


def make_profile(client, **extra):
    body = {"full_name": "Kamil Magiera", **extra}
    response = client.post("/api/admin/profile", json=body)
    assert response.status_code == 201, response.text
    return response.json()
