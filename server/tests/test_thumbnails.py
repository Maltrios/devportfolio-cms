import pytest

from tests.helpers import image_bytes, make_project

PNG = image_bytes("PNG")


def upload(client, project_id, content, filename="miniatura.png", content_type="image/png"):
    return client.post(
        f"/api/admin/projects/{project_id}/thumbnail",
        files={"file": (filename, content, content_type)},
    )


def test_upload_stores_file_and_metadata(admin_client, uploads):
    project = make_project(admin_client)

    response = upload(admin_client, project["id"], PNG, "Moja miniatura.png")
    data = response.json()

    assert response.status_code == 200
    assert data["image_url"].startswith("/uploads/projects/")
    assert (data["image_width"], data["image_height"]) == (1600, 1000)
    assert data["image_size"] == len(PNG)
    assert data["image_filename"] == "Moja miniatura.png"
    assert len(uploads("projects")) == 1

    served = admin_client.get(data["image_url"])
    assert served.status_code == 200 and served.content == PNG


@pytest.mark.parametrize("fmt,extension", [("PNG", ".png"), ("JPEG", ".jpg"), ("WEBP", ".webp")])
def test_extension_comes_from_real_format_not_from_filename(admin_client, fmt, extension):
    project = make_project(admin_client)

    response = upload(admin_client, project["id"], image_bytes(fmt), "wprowadzajaca-w-blad.gif")

    assert response.json()["image_url"].endswith(extension)


def test_filename_with_path_is_sanitized(admin_client):
    project = make_project(admin_client)

    response = upload(admin_client, project["id"], PNG, "../../etc/passwd.png")

    assert response.json()["image_filename"] == "passwd.png"


def test_replacing_thumbnail_removes_old_file(admin_client, uploads):
    project = make_project(admin_client)
    first = upload(admin_client, project["id"], PNG).json()["image_url"]

    second = upload(admin_client, project["id"], image_bytes("JPEG")).json()["image_url"]

    assert first != second
    assert len(uploads("projects")) == 1
    assert admin_client.get(first).status_code == 404


@pytest.mark.parametrize("name,content,expected", [
    ("gif", image_bytes("GIF"), 422),
    ("tekst udający png", b"to nie jest obraz " * 50, 422),
    ("html udający png", b"<html><script>alert(1)</script></html>", 422),
    ("pdf udający png", b"%PDF-1.4 abc", 422),
    ("uciety png", PNG[:200], 422),
    ("pusty plik", b"", 422),
    ("ponad 5 MB", PNG + b"\0" * (5 * 1024 * 1024), 413),
    ("za duza rozdzielczosc", image_bytes("PNG", size=(8000, 8000)), 422),
])
def test_bad_files_are_rejected_and_nothing_changes(admin_client, uploads, name, content, expected):
    project = make_project(admin_client)
    good_url = upload(admin_client, project["id"], PNG).json()["image_url"]

    response = upload(admin_client, project["id"], content)

    assert response.status_code == expected, name
    assert admin_client.get(f"/api/admin/projects/{project['id']}").json()["image_url"] == good_url
    assert len(uploads("projects")) == 1


def test_upload_requires_login_and_existing_project(client, admin_client):
    assert upload(client, 1, PNG).status_code == 401
    assert upload(admin_client, 999, PNG).status_code == 404
    assert admin_client.post("/api/admin/projects/1/thumbnail").status_code in (404, 422)


def test_delete_thumbnail_removes_file(admin_client, uploads):
    project = make_project(admin_client)
    upload(admin_client, project["id"], PNG)

    response = admin_client.delete(f"/api/admin/projects/{project['id']}/thumbnail")

    assert response.status_code == 200
    assert response.json()["image_url"] is None
    assert uploads("projects") == []
    assert admin_client.delete(f"/api/admin/projects/{project['id']}/thumbnail").status_code == 404


def test_deleting_project_removes_its_thumbnail_file(admin_client, uploads):
    project = make_project(admin_client)
    upload(admin_client, project["id"], PNG)
    assert len(uploads("projects")) == 1

    admin_client.delete(f"/api/admin/projects/{project['id']}")

    assert uploads("projects") == []
