import pytest

from models.profile import Profile
from tests.helpers import PDF_BYTES, image_bytes, make_profile

PROFILE = "/api/admin/profile"
LINKS = "/api/admin/social-links"


# ---------- profil ----------

@pytest.mark.parametrize("body", [
    {"full_name": "   "},
    {"full_name": "K", "location": "x" * 151},
    {"full_name": "K", "email": "to-nie-email"},
])
def test_profile_validation(admin_client, body):
    assert admin_client.post(PROFILE, json=body).status_code == 422


def test_profile_ignores_file_urls_sent_by_client(admin_client):
    profile = make_profile(admin_client, location="  ",
                           cv_url="javascript:alert(1)", avatar_url="http://evil.example/a.png")

    assert profile["location"] is None
    assert profile["cv_url"] is None and profile["avatar_url"] is None

    updated = admin_client.put(PROFILE, json={"cv_url": "javascript:alert(1)", "bio_pl": "Bio"}).json()
    assert updated["cv_url"] is None and updated["bio_pl"] == "Bio"


def test_only_one_profile_can_exist(admin_client):
    make_profile(admin_client)

    assert admin_client.post(PROFILE, json={"full_name": "Drugi"}).status_code == 409


# ---------- avatar i CV ----------

def test_files_require_existing_profile(admin_client):
    assert admin_client.post(f"{PROFILE}/avatar", files={"file": ("a.png", b"x", "image/png")}).status_code == 404
    assert admin_client.post(f"{PROFILE}/cv", files={"file": ("a.pdf", PDF_BYTES, "application/pdf")}).status_code == 404


def test_avatar_upload_replace_and_delete(admin_client, uploads):
    make_profile(admin_client)
    png, jpg = image_bytes("PNG", (400, 400)), image_bytes("JPEG", (400, 400))

    first = admin_client.post(f"{PROFILE}/avatar", files={"file": ("ja.png", png, "image/png")}).json()
    assert first["avatar_url"].startswith("/uploads/profile/") and first["avatar_url"].endswith(".png")
    assert admin_client.get(first["avatar_url"]).content == png

    second = admin_client.post(f"{PROFILE}/avatar", files={"file": ("ja.png", jpg, "image/png")}).json()
    assert second["avatar_url"].endswith(".jpg")
    assert len(uploads("profile")) == 1

    deleted = admin_client.delete(f"{PROFILE}/avatar")
    assert deleted.status_code == 200 and deleted.json()["avatar_url"] is None
    assert uploads("profile") == []
    assert admin_client.delete(f"{PROFILE}/avatar").status_code == 404


@pytest.mark.parametrize("content,expected", [
    (image_bytes("GIF", (50, 50)), 422),
    (b"nie obraz" * 50, 422),
    (PDF_BYTES, 422),
    (b"", 422),
    (image_bytes("PNG", (50, 50)) + b"\0" * (5 * 1024 * 1024), 413),
])
def test_bad_avatar_is_rejected(admin_client, uploads, content, expected):
    make_profile(admin_client)

    response = admin_client.post(f"{PROFILE}/avatar", files={"file": ("a.png", content, "image/png")})

    assert response.status_code == expected
    assert uploads("profile") == []


def test_cv_upload_is_served_as_pdf_and_replaced(admin_client, uploads):
    make_profile(admin_client)

    first = admin_client.post(f"{PROFILE}/cv", files={"file": ("CV.pdf", PDF_BYTES, "application/pdf")}).json()
    served = admin_client.get(first["cv_url"])
    assert first["cv_url"].endswith(".pdf")
    assert served.content == PDF_BYTES and served.headers["content-type"] == "application/pdf"

    admin_client.post(f"{PROFILE}/cv", files={"file": ("nowe.pdf", PDF_BYTES + b"\n%v2", "application/pdf")})
    assert len(uploads("profile")) == 1
    assert admin_client.get(first["cv_url"]).status_code == 404


@pytest.mark.parametrize("content,expected", [
    (b"to nie pdf", 422),
    (image_bytes("PNG", (50, 50)), 422),
    (b"", 422),
    (b"%PDF-1.4" + b"\0" * (10 * 1024 * 1024), 413),
])
def test_bad_cv_is_rejected(admin_client, uploads, content, expected):
    make_profile(admin_client)

    response = admin_client.post(f"{PROFILE}/cv", files={"file": ("a.pdf", content, "application/pdf")})

    assert response.status_code == expected
    assert uploads("profile") == []


def test_cv_allows_files_between_5_and_10_mb(admin_client):
    make_profile(admin_client)
    content = b"%PDF-1.4" + b"\0" * (6 * 1024 * 1024)

    assert admin_client.post(f"{PROFILE}/cv", files={"file": ("duze.pdf", content, "application/pdf")}).status_code == 200


def test_deleting_an_external_cv_url_does_not_touch_the_disk(admin_client, db):
    make_profile(admin_client)
    row = db.query(Profile).one()
    row.cv_url = "https://drive.example.com/cv.pdf"
    db.commit()

    response = admin_client.delete(f"{PROFILE}/cv")

    assert response.status_code == 200 and response.json()["cv_url"] is None


# ---------- linki społecznościowe ----------

def create_link(client, platform="GitHub", url="https://github.com/Maltrios", **extra):
    return client.post(LINKS, json={"platform": platform, "url": url, **extra})


def test_links_get_consecutive_sort_order(admin_client):
    orders = [create_link(admin_client, p).json()["sort_order"] for p in ("A", "B", "C")]
    assert orders == [0, 1, 2]

    assert create_link(admin_client, "X", sort_order=10).json()["sort_order"] == 10
    assert create_link(admin_client, "Y").json()["sort_order"] == 11


@pytest.mark.parametrize("body", [
    {"platform": "P", "url": "javascript:alert(1)"},
    {"platform": "P", "url": "ftp://x.com"},
    {"platform": "P", "url": "github.com/x"},
    {"platform": "P", "url": "https://a b.com"},
    {"platform": "  ", "url": "https://a.com"},
    {"platform": "P", "url": "https://a.com", "sort_order": -1},
    {"platform": "x" * 51, "url": "https://a.com"},
])
def test_invalid_links_are_rejected(admin_client, body):
    assert admin_client.post(LINKS, json=body).status_code == 422


def test_update_and_delete_link(admin_client):
    link = create_link(admin_client).json()
    url = f"{LINKS}/{link['id']}"

    hidden = admin_client.put(url, json={"is_visible": False}).json()
    assert hidden["is_visible"] is False and hidden["url"] == link["url"]
    assert admin_client.put(url, json={"url": "javascript:1"}).status_code == 422
    assert admin_client.put(url, json={"platform": None}).status_code == 422
    assert admin_client.put(f"{LINKS}/999", json={"platform": "x"}).status_code == 404
    assert admin_client.delete(url).status_code == 204
    assert admin_client.delete(url).status_code == 404


def test_visibility_and_order_changes_show_up_publicly(admin_client, client):
    make_profile(admin_client)
    github = create_link(admin_client, "GitHub").json()
    linkedin = create_link(admin_client, "LinkedIn", "https://linkedin.com/in/x").json()

    def public_platforms():
        return [l["platform"] for l in client.get("/api/public/profile").json()["social_links"]]

    assert public_platforms() == ["GitHub", "LinkedIn"]

    admin_client.put(f"{LINKS}/{github['id']}", json={"sort_order": 50})
    assert public_platforms() == ["LinkedIn", "GitHub"]

    admin_client.put(f"{LINKS}/{github['id']}", json={"is_visible": False})
    assert public_platforms() == ["LinkedIn"]
