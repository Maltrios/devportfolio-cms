import pytest

from models.activity_log import ActivityLog
from models.skill import Skill
from tests.helpers import make_project

URL = "/api/admin/projects"


def test_create_generates_slug_and_cleans_technologies(admin_client):
    project = make_project(
        admin_client,
        title="Łódź — mój projekt",
        technologies=["Next.js", "TypeScript", "next.js", "  ", "API"],
    )

    assert project["slug"] == "lodz-moj-projekt"
    assert sorted(project["technologies"]) == ["API", "Next.js", "TypeScript"]


def test_duplicate_titles_get_unique_slugs(admin_client):
    first = make_project(admin_client, title="What is Lorem Ipsum?")
    second = make_project(admin_client, title="What is Lorem Ipsum?")

    assert first["slug"] == "what-is-lorem-ipsum"
    assert second["slug"] == "what-is-lorem-ipsum-2"


def test_existing_skills_are_reused_case_insensitively(admin_client, db):
    make_project(admin_client, technologies=["React"])
    make_project(admin_client, title="Drugi", technologies=["react"])

    assert db.query(Skill).count() == 1


@pytest.mark.parametrize("override", [
    {"demo_url": "ftp://example.com"},
    {"github_url": "github.com/x/y"},
    {"technologies": []},
    {"technologies": ["   "]},
    {"title_pl": "   "},
    {"description_pl": ""},
])
def test_invalid_payload_is_rejected(admin_client, override):
    body = {"title_pl": "P", "description_pl": "D", "technologies": ["A"], **override}

    assert admin_client.post(URL, json=body).status_code == 422


def test_image_url_cannot_be_set_by_client(admin_client):
    project = make_project(admin_client, image_url="http://evil.example/x.png")
    assert project["image_url"] is None

    updated = admin_client.put(
        f"{URL}/{project['id']}", json={"image_url": "http://evil.example/x.png"}
    )
    assert updated.json()["image_url"] is None


def test_list_filters_search_and_counts(admin_client):
    make_project(admin_client, title="Alfa", published=True)
    make_project(admin_client, title="Beta", published=True)
    make_project(admin_client, title="Gamma", published=False)

    everything = admin_client.get(URL).json()
    assert everything["total"] == 3
    assert everything["counts"] == {"all": 3, "published": 2, "draft": 1}

    drafts = admin_client.get(URL, params={"status": "draft"}).json()
    assert [p["title_pl"] for p in drafts["items"]] == ["Gamma"]

    found = admin_client.get(URL, params={"search": "alf"}).json()
    assert found["total"] == 1
    assert found["counts"]["all"] == 1  # liczniki uwzględniają wyszukiwanie


def test_search_treats_percent_and_underscore_literally(admin_client):
    make_project(admin_client, title="Projekt 100%")
    make_project(admin_client, title="Inny")

    assert admin_client.get(URL, params={"search": "%"}).json()["total"] == 1
    assert admin_client.get(URL, params={"search": "_"}).json()["total"] == 0


def test_pagination(admin_client):
    for i in range(3):
        make_project(admin_client, title=f"P{i}")

    page = admin_client.get(URL, params={"page_size": 2, "page": 2}).json()

    assert len(page["items"]) == 1
    assert page["total"] == 3


def test_invalid_query_parameters(admin_client):
    assert admin_client.get(URL, params={"status": "xxx"}).status_code == 422
    assert admin_client.get(URL, params={"page": 0}).status_code == 422
    assert admin_client.get(URL, params={"page_size": 51}).status_code == 422


def test_update_changes_only_sent_fields_and_logs_it(admin_client, db):
    project = make_project(admin_client, title="Stary")

    response = admin_client.put(f"{URL}/{project['id']}", json={"description_pl": "Nowy opis"})

    assert response.status_code == 200
    assert response.json()["title_pl"] == "Stary"
    last = db.query(ActivityLog).order_by(ActivityLog.id.desc()).first()
    assert (last.action, last.description) == ("updated", "Zaktualizowano opis")


def test_update_without_changes_is_not_logged(admin_client, db):
    project = make_project(admin_client)
    before = db.query(ActivityLog).count()

    admin_client.put(f"{URL}/{project['id']}", json={"description_pl": project["description_pl"]})

    assert db.query(ActivityLog).count() == before


def test_changing_only_technologies_bumps_updated_at(admin_client):
    project = make_project(admin_client, technologies=["React"])

    updated = admin_client.put(f"{URL}/{project['id']}", json={"technologies": ["Vue"]}).json()

    assert updated["technologies"] == ["Vue"]
    assert updated["updated_at"] > project["updated_at"]


@pytest.mark.parametrize("field", ["title_pl", "description_pl", "technologies"])
def test_required_fields_cannot_be_nulled(admin_client, field):
    project = make_project(admin_client)

    assert admin_client.put(f"{URL}/{project['id']}", json={field: None}).status_code == 422


def test_missing_project_returns_404(admin_client):
    assert admin_client.get(f"{URL}/999").status_code == 404
    assert admin_client.put(f"{URL}/999", json={"description_pl": "x"}).status_code == 404
    assert admin_client.delete(f"{URL}/999").status_code == 404


def test_delete_removes_project_and_keeps_history(admin_client, db):
    project = make_project(admin_client)

    assert admin_client.delete(f"{URL}/{project['id']}").status_code == 204
    assert admin_client.get(f"{URL}/{project['id']}").status_code == 404

    actions = [log.action for log in db.query(ActivityLog).order_by(ActivityLog.id)]
    assert actions == ["created", "deleted"]
