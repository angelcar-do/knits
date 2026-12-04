from __future__ import annotations
import os
from collections import Counter
from pathlib import Path
from dotenv import load_dotenv
from pymongo import MongoClient

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

def main():
    uri = os.getenv("MONGODB_URI", "").strip()
    db_name = os.getenv("MONGODB_DATABASE", "").strip()
    print("=== Diagnóstico Custom Knits / MongoDB ===")
    print("Archivo .env:", "encontrado" if (BASE_DIR / ".env").is_file() else "NO encontrado")
    print("URI configurada:", "sí" if uri else "NO")
    print("Base configurada:", db_name if db_name else "NO")
    if not uri or not db_name:
        print("FALTA MONGODB_URI o MONGODB_DATABASE en .env")
        return 2
    try:
        client = MongoClient(uri, serverSelectionTimeoutMS=10000)
        client.admin.command("ping")
        database = client[db_name]
        print("Conexión Atlas: OK")
        print("Colecciones:", ", ".join(sorted(database.list_collection_names())) or "(ninguna)")
        users = database["usuarios"]
        count = users.count_documents({})
        print("Usuarios encontrados:", count)
        formats = Counter()
        missing = 0
        for user in users.find({}, {"contrasena_hash": 1}):
            h = user.get("contrasena_hash")
            if not isinstance(h, str) or not h:
                missing += 1
            elif h.startswith("$2y$"):
                formats["bcrypt PHP $2y$"] += 1
            elif h.startswith("$2b$"):
                formats["bcrypt $2b$"] += 1
            elif h.startswith("$2a$"):
                formats["bcrypt $2a$"] += 1
            elif h.startswith("$argon2"):
                formats["Argon2"] += 1
            else:
                formats["otro formato"] += 1
        print("Formatos de contraseña:", dict(formats) if formats else "(no hay hashes)")
        print("Usuarios sin contrasena_hash:", missing)
        print("No se modificó ningún dato.")
        client.close()
        return 0
    except Exception as exc:
        print("ERROR DE CONEXIÓN/CONSULTA:", type(exc).__name__)
        print("Detalle:", str(exc))
        print("Revisa URI, contraseña, Network Access y nombre de base.")
        return 1

if __name__ == "__main__":
    raise SystemExit(main())
