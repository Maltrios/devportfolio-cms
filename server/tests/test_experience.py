import pytest

from tests.helpers import make_experience

URL = "/api/admin/experiences"

FINISHED = {"is_current": False, "end_date": "2023-12-01"}


def test_current_position_has_no_end_date(admin_client):
    experience = make_experience(admin_client)

    assert experience["is_current"] is True
    assert experience["end_date"] is None


@pytest.mark.parametrize("override", [
    {"is_current": True, "end_date": "2025-01-01"},
    {"is_current": False},
    {"is_current": False, "end_date": "2023-01-01"},
    {"work_mode": "na księżycu"},
    {"position": "  "},
])
def test_invalid_payload_is_rejected(admin_client, override):
    body = {"position": "FE", "company": "A", "start_date": "2024-01-01",
            "description_pl": "d", "is_current": True, **override}

    assert admin_client.post(URL, json=body).status_code == 422


def test_blank_work_mode_becomes_null(admin_client):
    experience = make_experience(admin_client, work_mode="", employment_type="  ",
                                 start_date="2020-01-01", **FINISHED)

    assert experience["work_mode"] is None
    assert experience["employment_type"] is None


def test_list_current_first_then_newest(admin_client):
    make_experience(admin_client, company="Stara", start_date="2021-07-01",
                    is_current=False, end_date="2022-05-01")
    make_experience(admin_client, company="Aktualna", start_date="2024-01-01")
    make_experience(admin_client, company="Srodkowa", start_date="2022-06-01",
                    is_current=False, end_date="2023-12-01")

    data = admin_client.get(URL).json()

    assert [e["company"] for e in data["items"]] == ["Aktualna", "Srodkowa", "Stara"]
    assert data["counts"] == {"all": 3, "current": 1, "finished": 2}


def test_status_filter_and_search(admin_client):
    make_experience(admin_client, company="Acme")
    make_experience(admin_client, company="Beta", start_date="2020-01-01", **FINISHED)

    assert admin_client.get(URL, params={"status": "current"}).json()["total"] == 1
    finished = admin_client.get(URL, params={"status": "finished", "search": "bet"}).json()
    assert finished["total"] == 1 and finished["counts"]["all"] == 1
    assert admin_client.get(URL, params={"status": "zzz"}).status_code == 422


def test_marking_as_current_clears_end_date(admin_client):
    experience = make_experience(admin_client, start_date="2020-01-01", **FINISHED)

    updated = admin_client.put(f"{URL}/{experience['id']}", json={"is_current": True}).json()

    assert updated["is_current"] is True and updated["end_date"] is None


def test_finishing_a_position_requires_end_date(admin_client):
    experience = make_experience(admin_client)
    url = f"{URL}/{experience['id']}"

    assert admin_client.put(url, json={"is_current": False}).status_code == 422

    done = admin_client.put(url, json={"is_current": False, "end_date": "2025-03-01"})
    assert done.status_code == 200 and done.json()["end_date"] == "2025-03-01"


def test_end_date_before_start_is_rejected_on_update(admin_client):
    experience = make_experience(admin_client, start_date="2022-01-01", **FINISHED)

    response = admin_client.put(f"{URL}/{experience['id']}", json={"end_date": "2020-01-01"})

    assert response.status_code == 422


def test_required_fields_cannot_be_nulled_and_404(admin_client):
    experience = make_experience(admin_client)

    assert admin_client.put(f"{URL}/{experience['id']}", json={"position": None}).status_code == 422
    assert admin_client.put(f"{URL}/999", json={"company": "x"}).status_code == 404
    assert admin_client.delete(f"{URL}/{experience['id']}").status_code == 204
