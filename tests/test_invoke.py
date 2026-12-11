import json
import os

os.environ["LLM_MODE"] = "stub"

import mongomock
import pytest
from fastapi.testclient import TestClient
from app import db as appdb
from app.main import app

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture(autouse=True)
def mongo():
    d = mongomock.MongoClient()["t"]
    with open(os.path.join(ROOT, "data", "seed.json"), encoding="utf-8") as f:
        for k, v in json.load(f).items():
            d[k].insert_many(v)
    appdb.set_db(d)
    yield d


client = TestClient(app)


def body(**kw):
    b = {
        "execution_id": "EXE-0001",
        "iteration": 1,
        "input": {
            "parsed_request": {"intent": "promocionar", "topic_or_item": "20% de descuento en calzado", "period": "este fin de semana", "preferred_format": None, "business_profile_id": "BP-001"},
            "contexto_previo": {"AG-CTX": {"tono": "comercial", "rubro": "calzado"}, "AG-EST": {}, "AG-BOR": {}},
            "correction_payload": None,
        },
    }
    b.update(kw)
    return b


def test_health():
    r = client.get("/health")
    assert r.status_code == 200


def test_invoke_ok(mongo):
    r = client.post("/invoke", json=body())
    j = r.json()
    assert r.status_code == 200
    assert j["status"] == "completed"
    assert j["output"]["caption"] and j["output"]["hashtags"] and j["output"]["cta"]
    assert mongo.ejecuciones_cop.count_documents({}) == 1


def test_contexto_incompleto():
    b = body()
    b["input"]["parsed_request"]["topic_or_item"] = ""
    b["input"]["contexto_previo"] = {}
    j = client.post("/invoke", json=b).json()
    assert j["status"] == "error"


def test_json_invalido():
    r = client.post("/invoke", content="no es json", headers={"Content-Type": "application/json"})
    assert r.status_code == 200 and r.json()["status"] == "error"
