"""Sign-in, roles, ownership and the named activity log."""

import isolated_env  # noqa: F401  (must come first)
import unittest
from datetime import timedelta
from unittest.mock import patch

from accounts import API, PASSWORD, sign_in_as
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from backend.app.main import app
from backend.app.models import AuditEvent, Case, Transcription, User, UserSession
from backend.app.models.case import utc_now
from backend.app.security.passwords import (
    LoginThrottle,
    hash_password,
    login_throttle,
    verify_password,
)
from test_workspace import FAKE_TRANSCRIPT, TRANSCRIBE, WorkspaceTestCase


class PasswordTests(unittest.TestCase):
    def test_hash_is_salted_and_checks_only_the_right_password(self) -> None:
        first, second = hash_password(PASSWORD), hash_password(PASSWORD)
        self.assertNotEqual(first, second)
        self.assertNotIn(PASSWORD, first)
        self.assertTrue(verify_password(PASSWORD, first))
        self.assertFalse(verify_password("wrong", first))
        self.assertFalse(verify_password(PASSWORD, None))

    def test_throttle_blocks_after_repeated_failures_and_recovers(self) -> None:
        throttle = LoginThrottle(max_failures=2, window_seconds=60)
        with patch("backend.app.security.passwords.time.monotonic") as clock:
            clock.return_value = 0
            throttle.record_failure("a")
            self.assertEqual(throttle.seconds_until_allowed("a"), 0)
            throttle.record_failure("a")
            self.assertEqual(throttle.seconds_until_allowed("a"), 60)
            self.assertEqual(throttle.seconds_until_allowed("b"), 0)
            clock.return_value = 61
            self.assertEqual(throttle.seconds_until_allowed("a"), 0)


class AccountTestCase(WorkspaceTestCase):
    def setUp(self) -> None:
        super().setUp()
        login_throttle.clear()
        self.addCleanup(login_throttle.clear)

    def new_client(self) -> TestClient:
        return TestClient(app, base_url="http://localhost")

    def login(self, username: str, password: str = PASSWORD, client=None):
        return (client or self.new_client()).post(
            f"{API}/auth/login", json={"username": username, "password": password}
        )


class SignInTests(AccountTestCase):
    def test_every_data_route_requires_a_session(self) -> None:
        stranger = self.new_client()
        open_paths = {"/auth/status", "/auth/setup", "/auth/login", "/auth/logout"}
        checked = 0
        for path, methods in app.openapi()["paths"].items():
            if not path.startswith(API) or path.removeprefix(API) in open_paths:
                continue
            url = path.replace("{user_id}", "1").replace("{transcription_id}", "1")
            for method in methods:
                with self.subTest(method=method, path=path):
                    response = stranger.request(method.upper(), url)
                    self.assertEqual(response.status_code, 401)
                    checked += 1
        self.assertGreater(checked, 20)

    def test_status_names_the_signed_in_user_without_an_error(self) -> None:
        self.assertEqual(
            self.client.get(f"{API}/auth/status").json()["user"]["username"], "admin"
        )
        self.client.post(f"{API}/auth/logout")
        self.assertEqual(
            self.client.get(f"{API}/auth/status").json(),
            {"setup_required": False, "user": None},
        )

    def test_setup_works_only_once(self) -> None:
        stranger = self.new_client()
        status = stranger.get(f"{API}/auth/status").json()
        self.assertFalse(status["setup_required"])
        response = stranger.post(
            f"{API}/auth/setup",
            json={"username": "intruder", "display_name": "X", "password": PASSWORD},
        )
        self.assertEqual(response.status_code, 409)

    def test_session_cookie_is_protected_and_only_its_hash_is_stored(self) -> None:
        response = self.login("ADMIN ")
        cookie = response.headers["set-cookie"].lower()
        self.assertIn("httponly", cookie)
        self.assertIn("samesite=strict", cookie)
        self.assertNotIn("password", response.text)
        token = response.cookies["sahaara_session"]
        self.assertNotIn(token, {row.token_hash for row in self.rows(UserSession)})

    def test_wrong_and_unknown_logins_look_the_same_and_are_throttled(self) -> None:
        unknown = self.login("nobody", "x")
        wrong = [self.login("admin", "x") for _ in range(5)]
        self.assertEqual(
            (unknown.status_code, unknown.json()),
            (wrong[0].status_code, wrong[0].json()),
        )
        self.assertEqual(wrong[0].status_code, 401)
        blocked = self.login("admin")
        self.assertEqual(blocked.status_code, 429)
        self.assertIn("retry-after", blocked.headers)

    def test_logout_and_expiry_end_the_session(self) -> None:
        client = self.new_client()
        self.login("admin", client=client)
        token = client.cookies["sahaara_session"]
        self.assertEqual(client.post(f"{API}/auth/logout").status_code, 204)
        replay = self.new_client()
        replay.cookies.set("sahaara_session", token)
        self.assertEqual(replay.get(f"{API}/auth/me").status_code, 401)

        self.assertEqual(self.client.get(f"{API}/auth/me").status_code, 200)
        with Session(self.engine) as session:
            session.execute(
                update(UserSession).values(expires_at=utc_now() - timedelta(1))
            )
            session.commit()
        self.assertEqual(self.client.get(f"{API}/auth/me").status_code, 401)

    def test_changing_the_password_ends_other_sessions(self) -> None:
        other = self.new_client()
        self.login("admin", client=other)
        body = {"current_password": "wrong", "new_password": "Another-Pass-2"}
        self.call("POST", "/auth/password", 400, json=body)
        response = self.client.post(
            f"{API}/auth/password", json={**body, "current_password": PASSWORD}
        )
        self.assertEqual(response.status_code, 204)
        self.assertEqual(self.client.get(f"{API}/auth/me").status_code, 200)
        self.assertEqual(other.get(f"{API}/auth/me").status_code, 401)
        self.assertEqual(self.login("admin").status_code, 401)
        self.assertEqual(self.login("admin", "Another-Pass-2").status_code, 200)

    def test_requests_from_other_sites_cannot_use_the_session(self) -> None:
        url = f"{API}/cases/SYN-EN-001/assessments"
        for headers in (
            {"Origin": "https://evil.example"},
            {"Origin": "null"},
            {"Sec-Fetch-Site": "cross-site"},
        ):
            with self.subTest(headers=headers):
                response = self.client.post(url, headers=headers)
                self.assertEqual(response.status_code, 403)
        allowed = {"Origin": "http://localhost:5173", "Sec-Fetch-Site": "same-site"}
        response = self.client.post(url, headers=allowed)
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.headers["access-control-allow-credentials"], "true")


class AccountManagementTests(AccountTestCase):
    def test_weak_or_duplicate_accounts_are_refused(self) -> None:
        valid = {
            "username": "meera",
            "display_name": "Meera",
            "password": PASSWORD,
            "role": "reviewer",
        }
        for change in (
            {"password": "short"},
            {"password": "aaaaaaaaaaaa"},
            {"username": "a b"},
            {"role": "superuser"},
        ):
            with self.subTest(change=change):
                error = self.call("POST", "/users", 422, json={**valid, **change})
                self.assertNotIn("aaaaaaaaaaaa", str(error))
        created = self.call("POST", "/users", 201, json=valid)
        self.assertNotIn("password_hash", created)
        self.call("POST", "/users", 409, json={**valid, "username": "MEERA"})

    def test_deactivation_signs_out_and_the_last_administrator_stays(self) -> None:
        operator = sign_in_as(self.client, "operator", "omar")
        user_id = operator.get(f"{API}/auth/me").json()["id"]
        self.call("PATCH", f"/users/{user_id}", json={"is_active": False})
        self.assertEqual(operator.get(f"{API}/auth/me").status_code, 401)
        self.assertEqual(self.login("omar").status_code, 401)

        self.call("PATCH", "/users/1", 409, json={"role": "operator"})
        self.call("PATCH", "/users/1", 409, json={"is_active": False})
        self.call("PATCH", "/users/99", 404, json={"is_active": False})


class RoleTests(AccountTestCase):
    def setUp(self) -> None:
        super().setUp()
        self.operator = sign_in_as(self.client, "operator", "omar")
        self.reviewer = sign_in_as(self.client, "reviewer", "riya")

    def submit(self, client: TestClient, expected: int = 201) -> dict:
        response = client.post(
            f"{API}/cases",
            json={
                "confirm_synthetic": True,
                "language": "English",
                "text": "I am scared.",
                "run_analysis": True,
            },
        )
        self.assertEqual(response.status_code, expected, response.text)
        return response.json()

    def test_roles_limit_what_each_account_may_do(self) -> None:
        case = "/cases/SYN-EN-001"
        start = {"json": {"status": "in_review"}}
        note = {"json": {"text": "Note"}}
        decision = {"json": {"decision": "added"}}
        for client, method, path, options, expected in (
            (self.operator, "PATCH", f"{case}/review", start, 403),
            (self.operator, "POST", f"{case}/review/notes", note, 403),
            (self.operator, "PUT", f"{case}/review/corrections/fear", decision, 403),
            (self.operator, "DELETE", case, {}, 403),
            (self.operator, "GET", "/users", {}, 403),
            (self.operator, "GET", "/activity", {}, 403),
            (self.reviewer, "DELETE", case, {}, 403),
            (self.reviewer, "GET", "/transcriptions", {}, 403),
            (self.reviewer, "POST", "/users", {"json": {}}, 403),
            (self.reviewer, "PATCH", f"{case}/review", start, 200),
            (self.operator, "GET", case, {}, 200),
            (self.operator, "POST", f"{case}/assessments", {}, 201),
        ):
            with self.subTest(method=method, path=path, expected=expected):
                response = client.request(method, API + path, **options)
                self.assertEqual(response.status_code, expected, response.text)
        self.submit(self.reviewer, 403)

    def test_operators_cannot_see_cases_of_other_operators(self) -> None:
        case_id = self.submit(self.operator)["case_id"]
        other = sign_in_as(self.client, "operator", "olga")
        path = f"{API}/cases/{case_id}"
        self.assertEqual(other.get(path).status_code, 404)
        self.assertEqual(other.delete(path).status_code, 404)
        self.assertEqual(other.post(f"{path}/assessments").status_code, 404)
        for client, total in ((other, 12), (self.operator, 13), (self.reviewer, 13)):
            self.assertEqual(client.get(f"{API}/cases").json()["total"], total)
            self.assertEqual(
                client.get(f"{API}/analytics").json()["total_cases"], total
            )
        dashboard = other.get(f"{API}/dashboard").text
        self.assertNotIn(case_id, dashboard)

    def test_operator_may_withdraw_a_case_only_before_its_review(self) -> None:
        first, second = (self.submit(self.operator)["case_id"] for _ in range(2))
        path = f"{API}/cases/{second}"
        self.reviewer.patch(f"{path}/review", json={"status": "in_review"})
        self.assertFalse(self.operator.get(path).json()["permissions"]["delete"])
        self.assertEqual(self.operator.delete(path).status_code, 403)
        self.assertEqual(
            self.operator.delete(f"{API}/cases/{first}").status_code, 200
        )

    def test_submission_and_review_are_recorded_with_names(self) -> None:
        case = self.submit(self.operator)
        self.assertEqual(case["submitted_by"], "Omar")
        self.assertEqual(
            set(case["latest_assessment"]["result"]["indicators"]), {"fear"}
        )
        path = f"{API}/cases/{case['case_id']}/review"
        self.reviewer.patch(path, json={"status": "in_review"})
        self.reviewer.put(
            f"{path}/corrections/fear",
            json={"decision": "rejected", "reason": "Fictional film"},
        )
        self.reviewer.post(f"{path}/notes", json={"text": "Checked"})
        self.reviewer.patch(path, json={"status": "reviewed", "conclusion": "Done"})

        seen = self.operator.get(f"{API}/cases/{case['case_id']}").json()
        review = seen["review"]
        self.assertEqual(
            (
                review["reviewer"],
                review["notes"][0]["author"],
                review["corrections"][0]["author"],
            ),
            ("Riya", "Riya", "Riya"),
        )
        self.assertEqual(
            [(item["action"], item["actor"]) for item in seen["history"]],
            [
                ("status_changed", "Riya"),
                ("conclusion_saved", "Riya"),
                ("note_added", "Riya"),
                ("indicator_corrected", "Riya"),
                ("status_changed", "Riya"),
                ("analysis_run", "Omar"),
                ("case_created", "Omar"),
            ],
        )
        figures = self.client.get(f"{API}/analytics").json()
        self.assertEqual(
            figures["review_actions_by_person"], [{"label": "Riya", "count": 5}]
        )
        self.assertEqual(
            figures["corrections_by_decision"], [{"label": "rejected", "count": 1}]
        )
        self.assertEqual(figures["review_actions_per_day"][0]["count"], 5)

    def test_transcripts_belong_to_the_person_who_saved_them(self) -> None:
        with patch(TRANSCRIBE, return_value=FAKE_TRANSCRIPT):
            saved = self.operator.post(
                f"{API}/transcriptions",
                data={
                    "confirm_synthetic": "true",
                    "save": "true",
                    "sample_id": "synthetic_whisper_smoke_test.wav",
                },
            ).json()["saved_id"]
        other = sign_in_as(self.client, "operator", "olga")
        path = f"{API}/transcriptions/{saved}"
        self.assertEqual(other.get(f"{API}/transcriptions").json(), [])
        body = {"corrected_text": "Changed"}
        self.assertEqual(other.patch(path, json=body).status_code, 404)
        self.assertEqual(other.delete(path).status_code, 404)
        self.assertEqual(len(self.rows(Transcription)), 1)
        self.assertEqual(self.client.patch(path, json=body).status_code, 200)

    def test_activity_log_lists_account_events_without_secrets(self) -> None:
        self.login("omar", "my-wrong-password")
        page = self.call("GET", "/activity?page_size=100")
        actions = {item["action"] for item in page["items"]}
        self.assertLessEqual({"user_created", "signed_in", "sign_in_failed"}, actions)
        self.assertNotIn("my-wrong-password", str(page))
        self.assertEqual(page["total"], len(self.rows(AuditEvent)))

    def test_upgraded_rows_without_an_owner_stay_hidden_from_operators(self) -> None:
        with Session(self.engine) as session:
            case = session.scalar(select(Case).where(Case.case_id == "SYN-EN-001"))
            case.source = "user_created"
            session.commit()
            self.assertEqual(len(session.scalars(select(User)).all()), 3)
        path = f"{API}/cases/SYN-EN-001"
        self.assertEqual(self.operator.get(path).status_code, 404)
        self.assertIsNone(self.reviewer.get(path).json()["submitted_by"])


if __name__ == "__main__":
    unittest.main()
