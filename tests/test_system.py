def bootstrap_admin(client):
    response = client.post(
        "/auth/bootstrap-admin",
        json={
            "email": "admin@example.com",
            "full_name": "Admin",
            "password": "Admin12345!",
            "role": "admin",
        },
    )
    assert response.status_code == 201, response.text

    response = client.post(
        "/auth/login",
        json={"email": "admin@example.com", "password": "Admin12345!"},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def create_billing_service(client, token):
    response = client.post(
        "/services",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "slug": "billing",
            "name": "Billing",
            "description": "Billing service",
            "scopes": [
                {"code": "read:billing", "description": "Read billing data"},
                {"code": "write:billing", "description": "Write billing data"},
            ],
        },
    )
    assert response.status_code == 201, response.text
    service = response.json()
    read_scope_id = next(scope["id"] for scope in service["scopes"] if scope["code"] == "read:billing")
    write_scope_id = next(scope["id"] for scope in service["scopes"] if scope["code"] == "write:billing")
    return service["id"], read_scope_id, write_scope_id


def test_create_api_key_and_check_access(client):
    token = bootstrap_admin(client)
    service_id, read_scope_id, _ = create_billing_service(client, token)

    response = client.post(
        "/api-keys",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "CI key",
            "service_id": service_id,
            "scope_ids": [read_scope_id],
            "rate_limit_per_minute": 10,
        },
    )
    assert response.status_code == 201, response.text
    plain_key = response.json()["plain_key"]
    api_key_id = response.json()["api_key"]["id"]

    response = client.post(
        "/access/check",
        headers={"X-API-Key": plain_key},
        json={"service_slug": "billing", "required_scopes": ["read:billing"]},
    )
    assert response.status_code == 200, response.text
    assert response.json()["allowed"] is True
    assert response.json()["api_key_id"] == api_key_id


def test_missing_scope_is_forbidden(client):
    token = bootstrap_admin(client)
    service_id, read_scope_id, _ = create_billing_service(client, token)

    response = client.post(
        "/api-keys",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Read only", "service_id": service_id, "scope_ids": [read_scope_id]},
    )
    assert response.status_code == 201, response.text
    plain_key = response.json()["plain_key"]

    response = client.post(
        "/access/check",
        headers={"X-API-Key": plain_key},
        json={"service_slug": "billing", "required_scopes": ["write:billing"]},
    )
    assert response.status_code == 403


def test_revoked_key_is_rejected(client):
    token = bootstrap_admin(client)
    service_id, read_scope_id, _ = create_billing_service(client, token)

    response = client.post(
        "/api-keys",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Temporary", "service_id": service_id, "scope_ids": [read_scope_id]},
    )
    assert response.status_code == 201, response.text
    body = response.json()

    response = client.post(
        f"/api-keys/{body['api_key']['id']}/revoke",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert response.status_code == 200, response.text

    response = client.post(
        "/access/check",
        headers={"X-API-Key": body["plain_key"]},
        json={"service_slug": "billing", "required_scopes": ["read:billing"]},
    )
    assert response.status_code == 401


def test_rate_limit_is_enforced(client):
    token = bootstrap_admin(client)
    service_id, read_scope_id, _ = create_billing_service(client, token)

    response = client.post(
        "/api-keys",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "name": "Rate limited",
            "service_id": service_id,
            "scope_ids": [read_scope_id],
            "rate_limit_per_minute": 1,
        },
    )
    assert response.status_code == 201, response.text
    plain_key = response.json()["plain_key"]

    payload = {"service_slug": "billing", "required_scopes": ["read:billing"]}
    assert client.post("/access/check", headers={"X-API-Key": plain_key}, json=payload).status_code == 200
    response = client.post("/access/check", headers={"X-API-Key": plain_key}, json=payload)
    assert response.status_code == 429

