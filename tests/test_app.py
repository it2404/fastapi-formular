AUTH = ("admin", "admin")

SURVEY_PAYLOAD = {
    "title": "Testovací dotazník",
    "description": "Popis",
    "questions": [
        {"text": "Tvoje jméno?", "qtype": "text", "required": True},
        {
            "text": "Spokojenost?",
            "qtype": "single",
            "required": True,
            "options": ["Ano", "Ne"],
        },
        {
            "text": "Co zlepšit?",
            "qtype": "multiple",
            "required": False,
            "options": ["Rychlost", "Design"],
        },
    ],
}


def test_health(client):
    assert client.get("/healthz").json() == {"status": "ok"}
    assert client.get("/readyz").status_code == 200
    assert client.get("/api/health").status_code == 200


def test_index_ok(client):
    response = client.get("/")
    assert response.status_code == 200


def test_admin_requires_auth(client):
    assert client.get("/admin").status_code == 401
    assert client.get("/admin", auth=AUTH).status_code == 200


def test_create_survey_requires_auth(client):
    assert client.post("/api/surveys", json=SURVEY_PAYLOAD).status_code == 401


def test_create_list_and_submit(client):
    created = client.post("/api/surveys", json=SURVEY_PAYLOAD, auth=AUTH)
    assert created.status_code == 201
    survey = created.json()
    assert survey["title"] == SURVEY_PAYLOAD["title"]
    assert len(survey["questions"]) == 3

    listed = client.get("/api/surveys")
    assert listed.status_code == 200
    assert any(item["id"] == survey["id"] for item in listed.json())

    text_q, single_q, multiple_q = survey["questions"]

    # Chybějící povinné odpovědi -> 422
    missing = client.post(
        f"/api/surveys/{survey['id']}/responses",
        json={"respondent": "Tester", "answers": []},
    )
    assert missing.status_code == 422

    valid = client.post(
        f"/api/surveys/{survey['id']}/responses",
        json={
            "respondent": "Tester",
            "answers": [
                {"question_id": text_q["id"], "value": "Novák"},
                {"question_id": single_q["id"], "value": "Ano"},
                {"question_id": multiple_q["id"], "value": "Rychlost"},
                {"question_id": multiple_q["id"], "value": "Design"},
            ],
        },
    )
    assert valid.status_code == 201

    assert client.get(f"/api/surveys/{survey['id']}/results").status_code == 401
    results = client.get(f"/api/surveys/{survey['id']}/results", auth=AUTH)
    assert results.status_code == 200
    data = results.json()
    assert data["total"] == 1
    single = next(i for i in data["items"] if i["type"] == "single")
    assert {row["option"]: row["count"] for row in single["counts"]}["Ano"] == 1
    multiple = next(i for i in data["items"] if i["type"] == "multiple")
    counts = {row["option"]: row["count"] for row in multiple["counts"]}
    assert counts == {"Rychlost": 1, "Design": 1}


def test_html_form_submission(client):
    created = client.post("/api/surveys", json=SURVEY_PAYLOAD, auth=AUTH).json()
    survey_id = created["id"]
    text_qid = created["questions"][0]["id"]
    single_qid = created["questions"][1]["id"]
    multiple_qid = created["questions"][2]["id"]

    page = client.get(f"/s/{survey_id}")
    assert page.status_code == 200
    assert "Testovací dotazník" in page.text

    response = client.post(
        f"/s/{survey_id}/submit",
        data={
            "respondent": "Jana",
            f"q_{text_qid}": "Jana",
            f"q_{single_qid}": "Ne",
            f"q_{multiple_qid}": ["Rychlost"],
        },
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert response.headers["location"] == f"/s/{survey_id}/thanks"


def test_inactive_survey_hidden(client):
    created = client.post("/api/surveys", json=SURVEY_PAYLOAD, auth=AUTH).json()
    survey_id = created["id"]
    client.post(f"/admin/surveys/{survey_id}/toggle", auth=AUTH, follow_redirects=False)

    assert client.get(f"/s/{survey_id}").status_code == 404
    ids = {s["id"] for s in client.get("/api/surveys").json()}
    assert survey_id not in ids


def test_admin_pages_render(client):
    assert client.get("/admin/new", auth=AUTH).status_code == 200

    created = client.post("/api/surveys", json=SURVEY_PAYLOAD, auth=AUTH).json()
    survey_id = created["id"]
    results = client.get(f"/admin/surveys/{survey_id}/results", auth=AUTH)
    assert results.status_code == 200
    assert "Výsledky" in results.text


def test_html_form_missing_required(client):
    created = client.post("/api/surveys", json=SURVEY_PAYLOAD, auth=AUTH).json()
    survey_id = created["id"]
    response = client.post(
        f"/s/{survey_id}/submit", data={}, follow_redirects=False
    )
    assert response.status_code == 400
    assert "povinné" in response.text


def test_admin_sees_hidden_surveys_on_index(client):
    payload = {**SURVEY_PAYLOAD, "title": "Skryty dotaznik XYZ"}
    survey_id = client.post("/api/surveys", json=payload, auth=AUTH).json()["id"]
    client.post(
        f"/admin/surveys/{survey_id}/toggle",
        auth=AUTH,
        follow_redirects=False,
    )

    assert "Skryty dotaznik XYZ" not in client.get("/").text
    assert "Skryty dotaznik XYZ" in client.get("/", auth=AUTH).text
