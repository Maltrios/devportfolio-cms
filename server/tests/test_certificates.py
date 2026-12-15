import pytest

from tests.helpers import make_certificate

URL = "/api/admin/certificates"


def test_create_and_blank_credential_id_becomes_null(admin_client):
    certificate = make_certificate(admin_client, credential_id="   ")

    assert certificate["credential_id"] is None


@pytest.mark.parametrize("override", [
    {"credential_url": "http://example.com/c"},
    {"credential_url": "https://a b.com"},
    {"obtained_at": "2099-01-01"},
    {"name": "   "},
    {"issuer": ""},
])
def test_invalid_payload_is_rejected(admin_client, override):
    body = {"name": "N", "issuer": "I", "obtained_at": "2024-01-01",
            "credential_url": "https://example.com/c", **override}

    assert admin_client.post(URL, json=body).status_code == 422


def test_list_is_sorted_newest_first_with_issuer_tabs(admin_client):
    make_certificate(admin_client, name="stary", issuer="Cisco", obtained_at="2024-02-22")
    make_certificate(admin_client, name="nowy", issuer="Meta", obtained_at="2026-09-15")
    make_certificate(admin_client, name="sredni", issuer="Cisco", obtained_at="2025-06-10")

    data = admin_client.get(URL).json()

    assert [c["name"] for c in data["items"]] == ["nowy", "sredni", "stary"]
    assert data["all_count"] == 3
    assert {(i["issuer"], i["count"]) for i in data["issuers"]} == {("Cisco", 2), ("Meta", 1)}


def test_filter_by_issuer_and_search(admin_client):
    make_certificate(admin_client, name="JS", issuer="Cisco")
    make_certificate(admin_client, name="RWD", issuer="Cisco")
    make_certificate(admin_client, name="MFE", issuer="Meta")

    by_issuer = admin_client.get(URL, params={"issuer": "Cisco"}).json()
    assert by_issuer["total"] == 2 and by_issuer["all_count"] == 3

    by_name = admin_client.get(URL, params={"search": "rwd"}).json()
    assert by_name["total"] == 1

    by_issuer_name = admin_client.get(URL, params={"search": "meta"}).json()
    assert by_issuer_name["total"] == 1


def test_update_delete_and_404(admin_client):
    certificate = make_certificate(admin_client)
    url = f"{URL}/{certificate['id']}"

    assert admin_client.put(url, json={"name": "Nowa nazwa"}).json()["name"] == "Nowa nazwa"
    assert admin_client.put(url, json={"issuer": None}).status_code == 422
    assert admin_client.put(url, json={"credential_url": "ftp://x"}).status_code == 422
    assert admin_client.delete(url).status_code == 204
    assert admin_client.get(url).status_code == 404
    assert admin_client.put(f"{URL}/999", json={"name": "x"}).status_code == 404
