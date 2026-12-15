from tests.helpers import make_certificate, make_experience, make_project

URL = "/api/admin/overview"


def test_empty_overview(admin_client):
    data = admin_client.get(URL).json()

    assert data["projects"] == {"total": 0, "published": 0, "draft": 0}
    assert data["certificates"] == {"total": 0}
    assert data["experience"] == {"total": 0, "current": 0}
    assert data["recent_changes"] == [] and data["last_change_at"] is None


def test_counters_match_the_design(admin_client):
    make_project(admin_client, title="A", published=True)
    make_project(admin_client, title="B", published=True)
    make_project(admin_client, title="C", published=False)
    for i in range(3):
        make_certificate(admin_client, name=f"C{i}")
    make_experience(admin_client, company="Teraz")
    make_experience(admin_client, company="Kiedys", start_date="2020-01-01",
                    is_current=False, end_date="2021-01-01")

    data = admin_client.get(URL).json()

    assert data["projects"] == {"total": 3, "published": 2, "draft": 1}
    assert data["certificates"]["total"] == 3
    assert data["experience"] == {"total": 2, "current": 1}


def test_recent_changes_newest_first_with_limit(admin_client):
    for i in range(7):
        make_project(admin_client, title=f"P{i}")

    default = admin_client.get(URL).json()
    assert len(default["recent_changes"]) == 5
    assert default["recent_changes"][0]["entity_title"] == "P6"
    assert default["last_change_at"] == default["recent_changes"][0]["created_at"]

    assert len(admin_client.get(URL, params={"limit": 3}).json()["recent_changes"]) == 3
    assert admin_client.get(URL, params={"limit": 0}).status_code == 422
    assert admin_client.get(URL, params={"limit": 21}).status_code == 422


def test_can_edit_is_false_for_deleted_items(admin_client):
    kept = make_project(admin_client, title="Zostaje")
    removed = make_project(admin_client, title="Znika")
    admin_client.delete(f"/api/admin/projects/{removed['id']}")

    changes = admin_client.get(URL, params={"limit": 20}).json()["recent_changes"]

    by_project = {}
    for change in changes:
        by_project.setdefault(change["entity_id"], []).append(change["can_edit"])
    assert by_project[kept["id"]] == [True]
    assert by_project[removed["id"]] == [False, False]  # deleted + created
