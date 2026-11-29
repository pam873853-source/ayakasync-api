def test_public_ping_and_info_response_format(client):
    ping = client.get("/api/tools/ping")
    assert ping.status_code == 200
    body = ping.json()
    assert body["status"] is True
    assert body["creator"] == "ayakaapi"
    assert body["powered_by"] == "AYAKA SYNC API"
    assert body["branding"] == "Powered by ayakaapi"
    assert body["contact"]["whatsapp_channel"].startswith("https://whatsapp.com/channel/")
    assert body["app_name"] == "AYAKA SYNC API"
    info = client.get("/api/tools/info")
    assert info.status_code == 200
    assert info.json()["data"]["owner"] == "OLPI STORE"


def test_protected_endpoint_rejects_missing_api_key(client):
    response = client.post("/api/tools/base64", json={"text": "hello", "action": "encode"})
    assert response.status_code == 401
    body = response.json()
    assert body["status"] is False
    assert body["error"]["type"] == "AUTHENTICATION_ERROR"


def test_system_status_does_not_leak_secrets(client):
    response = client.get("/api/system/status")
    assert response.status_code == 200
    text = response.text
    assert "DATABASE_URL" not in text
    assert "SECRET_KEY" not in text
    assert "ayaka_" not in text


def test_docs_endpoint_shape(client):
    response = client.get("/api/docs/endpoints")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] is True
    assert isinstance(body["data"], list)
    assert body["meta"]["total"] == len(body["data"])
