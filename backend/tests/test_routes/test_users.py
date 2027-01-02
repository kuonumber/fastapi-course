from secrets import token_hex


def test_create_user(client):
    data = {"username": "testusername", "email": "abc@test.com", "password": token_hex(16)}
    response = client.post("/users/", json=data)
    assert response.status_code == 200
    assert response.json()["email"] == "abc@test.com"
    assert response.json()["is_active"] == True
