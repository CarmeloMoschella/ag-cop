import json
import os
import sys
from pymongo import MongoClient, ASCENDING, DESCENDING

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    uri = os.getenv("MONGODB_URI")
    if not uri:
        sys.exit("Define MONGODB_URI")
    db = MongoClient(uri)[os.getenv("MONGODB_DB", "ag_cop")]
    with open(os.path.join(ROOT, "data", "seed.json"), encoding="utf-8") as f:
        seed = json.load(f)
    for nombre, docs in seed.items():
        db[nombre].delete_many({})
        db[nombre].insert_many(docs)
        print(nombre, len(docs))
    db.plantillas_copy.create_index([("intencion", ASCENDING), ("tono", ASCENDING)])
    db.ctas.create_index([("intencion", ASCENDING)])
    db.hashtags_banco.create_index([("rubro", ASCENDING), ("peso", DESCENDING)])
    db.reglas_antialucinacion.create_index([("activa", ASCENDING)])
    db.ejecuciones_cop.create_index([("execution_id", ASCENDING), ("iteration", ASCENDING)])
    print("índices creados")


if __name__ == "__main__":
    main()
