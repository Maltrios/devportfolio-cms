import statistics
import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

from models.login_attempt import LoginAttempt
from tests.helpers import ADMIN_EMAIL, ADMIN_USERNAME, PASSWORD

LOGIN_URL = "/api/admin/auth/login"

ADMIN_ENDPOINTS = [
    "/api/admin/auth/me",
    "/api/admin/overview",
    "/api/admin/profile",
    "/api/admin/projects",
    "/api/admin/certificates",
    "/api/admin/experiences",
    "/api/admin/social-links",
]


def client_from(app, ip):
    return TestClient(app, client=(ip, 50000))


def login(client, username=ADMIN_USERNAME, password="zle-haslo"):
    return client.post(LOGIN_URL, json={"username": username, "password": password})


def failures_count(db):
    db.expire_all()
    return db.query(LoginAttempt).count()


def age_failures(db, minutes):
    db.execute(
        text("UPDATE login_attempts SET created_at = created_at - make_interval(mins => :m)"),
        {"m": minutes},
    )
    db.commit()


# ---------- podstawowe logowanie ----------

@pytest.mark.parametrize("url", ADMIN_ENDPOINTS)
def test_admin_endpoints_require_login(client, url):
    assert client.get(url).status_code == 401


def test_login_sets_session_cookie_and_me_works(client, admin_user):
    response = login(client, password=PASSWORD)

    assert response.status_code == 200
    assert "admin_session" in client.cookies
    assert "httponly" in response.headers["set-cookie"].lower()
    assert client.get("/api/admin/auth/me").json()["username"] == ADMIN_USERNAME


def test_login_by_email_is_case_insensitive(client, admin_user):
    assert login(client, ADMIN_EMAIL.upper(), PASSWORD).status_code == 200


def test_wrong_password_and_unknown_user_give_the_same_error(client, admin_user):
    wrong_password = login(client, password="zle")
    unknown_user = login(client, username="nikt", password="zle")

    assert wrong_password.status_code == unknown_user.status_code == 401
    assert wrong_password.json() == unknown_user.json()


def test_logout_invalidates_session(client, admin_user):
    login(client, password=PASSWORD)

    assert client.post("/api/admin/auth/logout").status_code == 200
    assert client.get("/api/admin/auth/me").status_code == 401


def test_expired_session_is_rejected(app, db, admin_user):
    from datetime import datetime, timedelta, timezone
    from models.admin import AdminSession
    from services.sessions import create_session_token, hash_session_token

    token = create_session_token()
    db.add(AdminSession(
        admin_user_id=admin_user.id,
        token_hash=hash_session_token(token),
        expires_at=datetime.now(timezone.utc) - timedelta(minutes=1),
    ))
    db.commit()

    expired = TestClient(app, headers={"Cookie": f"admin_session={token}"})
    assert expired.get("/api/admin/auth/me").status_code == 401


# ---------- ochrona przed zgadywaniem hasła ----------

def test_account_is_blocked_after_five_failures_even_with_correct_password(
    app, db, admin_user
):
    attacker = client_from(app, "10.0.0.1")

    assert [login(attacker).status_code for _ in range(5)] == [401] * 5

    blocked = login(attacker, password=PASSWORD)
    assert blocked.status_code == 429
    assert 800 <= int(blocked.headers["retry-after"]) <= 900
    assert "Spróbuj ponownie za 15 min" in blocked.json()["detail"]
    assert "admin_session" not in attacker.cookies


def test_blocked_attempts_are_not_recorded(app, db, admin_user):
    attacker = client_from(app, "10.0.0.2")
    for _ in range(5):
        login(attacker)

    for _ in range(3):
        assert login(attacker).status_code == 429

    assert failures_count(db) == 5


def test_other_ip_is_not_blocked(app, admin_user):
    attacker = client_from(app, "10.0.0.3")
    for _ in range(5):
        login(attacker)

    owner = client_from(app, "10.0.0.4")
    assert login(owner, password=PASSWORD).status_code == 200


def test_account_limit_applies_to_ip_and_username_pair(app, admin_user):
    attacker = client_from(app, "10.0.0.5")
    for _ in range(5):
        login(attacker)

    assert login(attacker, username="inny-login").status_code == 401


def test_username_variants_count_together(app, admin_user):
    attacker = client_from(app, "10.0.0.6")
    for variant in ["KAMIL", "Kamil", "kamil", " kamil ", "kAmIl"]:
        login(attacker, username=variant)

    assert login(attacker, password=PASSWORD).status_code == 429


def test_ip_limit_blocks_guessing_across_many_usernames(app, admin_user):
    attacker = client_from(app, "10.0.0.7")

    codes = {login(attacker, username=f"user{i}").status_code for i in range(20)}
    assert codes == {401}

    assert login(attacker, password=PASSWORD).status_code == 429
    assert login(client_from(app, "10.0.0.8"), password=PASSWORD).status_code == 200


def test_block_expires_after_the_window(app, db, admin_user):
    user = client_from(app, "10.0.0.9")
    for _ in range(5):
        login(user)
    assert login(user, password=PASSWORD).status_code == 429

    age_failures(db, minutes=16)

    assert login(user, password=PASSWORD).status_code == 200


def test_retry_after_counts_from_the_oldest_failure(app, db, admin_user):
    user = client_from(app, "10.0.0.10")
    for _ in range(5):
        login(user)
    db.execute(text(
        "UPDATE login_attempts SET created_at = now() - interval '14 minutes' "
        "WHERE id = (SELECT min(id) FROM login_attempts)"
    ))
    db.commit()

    blocked = login(user, password=PASSWORD)

    assert blocked.status_code == 429
    assert 30 <= int(blocked.headers["retry-after"]) <= 70


def test_successful_login_resets_failures(app, db, admin_user):
    user = client_from(app, "10.0.0.11")
    for _ in range(4):
        login(user)

    assert login(user, password=PASSWORD).status_code == 200
    assert failures_count(db) == 0


def test_old_failures_are_purged(app, db, admin_user):
    db.add(LoginAttempt(ip="9.9.9.9", username="stary"))
    db.commit()
    db.execute(text("UPDATE login_attempts SET created_at = now() - interval '2 days'"))
    db.commit()

    login(client_from(app, "10.0.0.12"))

    db.expire_all()
    assert db.query(LoginAttempt).filter(LoginAttempt.ip == "9.9.9.9").count() == 0


def test_response_time_does_not_reveal_whether_login_exists(app, admin_user):
    def median_ms(username, prefix):
        samples = []
        for i in range(5):
            started = time.perf_counter()
            response = login(client_from(app, f"{prefix}.{i}"), username=username)
            samples.append((time.perf_counter() - started) * 1000)
            assert response.status_code == 401
        return statistics.median(samples)

    median_ms(ADMIN_USERNAME, "10.1.0")  # rozgrzewka
    existing = median_ms(ADMIN_USERNAME, "10.2.0")
    missing = median_ms("nieistniejacy", "10.3.0")

    assert missing >= 0.5 * existing, (existing, missing)
