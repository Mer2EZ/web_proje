"""app/main.py'ye eklenen CORSMiddleware yapılandırmasının testleri."""


def test_cors_izinli_origin(client):
    cevap = client.get("/kitaplar", headers={"Origin": "http://localhost:5173"})
    assert cevap.status_code == 200
    assert cevap.headers["access-control-allow-origin"] == "http://localhost:5173"


def test_cors_izinsiz_origin(client):
    cevap = client.get("/kitaplar", headers={"Origin": "http://localhost:4000"})
    assert cevap.status_code == 200
    assert "access-control-allow-origin" not in cevap.headers
