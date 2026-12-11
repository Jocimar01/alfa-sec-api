def test_login_rate_limited_after_5_per_minute(client):
    for _ in range(5):
        r = client.post("/auth/login", json={"username": "auditor", "password": "errada"})
        assert r.status_code == 401

    r = client.post("/auth/login", json={"username": "auditor", "password": "errada"})
    assert r.status_code == 429
