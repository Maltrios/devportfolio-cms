import pytest

from models.profile import Profile
from models.project import Project
from models.social_link import SocialLink
from tests.helpers import make_certificate, make_experience, make_profile, make_project

PUBLIC = "/api/public"


def test_everything_is_empty_before_any_content(client):
    assert client.get(f"{PUBLIC}/profile").status_code == 404
    assert client.get(f"{PUBLIC}/projects").json() == []
    assert client.get(f"{PUBLIC}/certificates").json() == []
    assert client.get(f"{PUBLIC}/experience").json() == []

    portfolio = client.get(f"{PUBLIC}/portfolio").json()
    assert portfolio["profile"] is None and portfolio["projects"] == []


def test_public_endpoints_need_no_login_and_set_no_cookies(client):
    response = client.get(f"{PUBLIC}/portfolio")

    assert response.status_code == 200
    assert "set-cookie" not in response.headers


def test_drafts_are_invisible(admin_client, client):
    published = make_project(admin_client, title="Opublikowany", published=True)
    draft = make_project(admin_client, title="Szkic", published=False)

    titles = [p["title"] for p in client.get(f"{PUBLIC}/projects").json()]

    assert titles == ["Opublikowany"]
    assert client.get(f"{PUBLIC}/projects/{published['slug']}").status_code == 200
    assert client.get(f"{PUBLIC}/projects/{draft['slug']}").status_code == 404
    assert client.get(f"{PUBLIC}/projects/nie-ma-takiego").status_code == 404


def test_project_exposes_only_public_fields(admin_client, client):
    make_project(admin_client)

    project = client.get(f"{PUBLIC}/projects").json()[0]

    assert set(project) == {
        "slug", "title", "description", "image_url", "image_width",
        "image_height", "technologies", "github_url", "demo_url",
    }


def test_language_switch_with_fallback_to_polish(admin_client, client):
    with_en = make_project(admin_client, title="Projekt", title_en="Project",
                           description_en="English description")
    without_en = make_project(admin_client, title="Bez EN")

    assert client.get(f"{PUBLIC}/projects/{with_en['slug']}", params={"lang": "en"}).json()["title"] == "Project"
    assert client.get(f"{PUBLIC}/projects/{without_en['slug']}", params={"lang": "en"}).json()["title"] == "Bez EN"
    assert client.get(f"{PUBLIC}/projects/{with_en['slug']}").json()["title"] == "Projekt"
    assert client.get(f"{PUBLIC}/projects", params={"lang": "de"}).status_code == 422


def test_unsafe_urls_never_reach_visitors(admin_client, client, db):
    project = make_project(admin_client)
    row = db.query(Project).one()
    row.github_url, row.demo_url = "javascript:alert(1)", "data:text/html,x"
    db.commit()

    data = client.get(f"{PUBLIC}/projects/{project['slug']}").json()

    assert data["github_url"] is None and data["demo_url"] is None


def test_certificates_newest_first_and_experience_current_first(admin_client, client):
    make_certificate(admin_client, name="stary", obtained_at="2024-02-22")
    make_certificate(admin_client, name="nowy", obtained_at="2026-09-15")
    make_experience(admin_client, position="Stare", start_date="2021-07-01",
                    is_current=False, end_date="2022-05-01", description_en="Old en")
    make_experience(admin_client, position="Teraz")

    assert [c["name"] for c in client.get(f"{PUBLIC}/certificates").json()] == ["nowy", "stary"]
    experience = client.get(f"{PUBLIC}/experience", params={"lang": "en"}).json()
    assert [e["position"] for e in experience] == ["Teraz", "Stare"]
    assert experience[1]["description"] == "Old en"
    assert experience[0]["description"] == "Opis"  # brak EN -> fallback PL


def test_profile_hides_private_data_and_filters_links(admin_client, client, db):
    make_profile(admin_client, phone="+48 600 700 800", email="kamil@example.com",
                 headline_pl="Dobre pomysły.", headline_en="Good ideas.", bio_pl="Bio PL")
    db.add_all([
        SocialLink(platform="GitHub", url="https://github.com/x", sort_order=2),
        SocialLink(platform="LinkedIn", url="https://linkedin.com/in/x", sort_order=1),
        SocialLink(platform="Ukryty", url="https://hidden.example.com", is_visible=False),
        SocialLink(platform="Zly", url="javascript:alert(1)"),
    ])
    row = db.query(Profile).one()
    row.cv_url, row.avatar_url = "javascript:alert(1)", "file:///etc/passwd"
    db.commit()

    profile = client.get(f"{PUBLIC}/profile").json()

    assert "phone" not in profile and "id" not in profile
    assert profile["email"] == "kamil@example.com"
    assert profile["cv_url"] is None and profile["avatar_url"] is None
    assert [l["platform"] for l in profile["social_links"]] == ["LinkedIn", "GitHub"]
    english = client.get(f"{PUBLIC}/profile", params={"lang": "en"}).json()
    assert english["headline"] == "Good ideas." and english["bio"] == "Bio PL"


def test_portfolio_equals_the_sum_of_separate_endpoints(admin_client, client):
    make_profile(admin_client)
    make_project(admin_client, title_en="Project")
    make_certificate(admin_client)
    make_experience(admin_client)

    whole = client.get(f"{PUBLIC}/portfolio", params={"lang": "en"}).json()

    assert whole["language"] == "en"
    assert whole["profile"] == client.get(f"{PUBLIC}/profile", params={"lang": "en"}).json()
    assert whole["projects"] == client.get(f"{PUBLIC}/projects", params={"lang": "en"}).json()
    assert whole["certificates"] == client.get(f"{PUBLIC}/certificates").json()
    assert whole["experience"] == client.get(f"{PUBLIC}/experience", params={"lang": "en"}).json()
