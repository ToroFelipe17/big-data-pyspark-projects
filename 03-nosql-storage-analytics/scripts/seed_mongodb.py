from __future__ import annotations

from pymongo import ASCENDING

from common import MONGO_DB, mongo_client, read_json


CLIENT_SCHEMA = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["cliente_id", "nombre", "edad", "email", "historial_compras"],
        "properties": {
            "cliente_id": {"bsonType": "string"},
            "nombre": {"bsonType": "string"},
            "edad": {"bsonType": "int", "minimum": 18},
            "email": {"bsonType": "string"},
            "historial_compras": {"bsonType": "array", "items": {"bsonType": "string"}},
            "preferencias": {"bsonType": "object"},
        },
    }
}

PRODUCT_SCHEMA = {
    "$jsonSchema": {
        "bsonType": "object",
        "required": ["producto_id", "nombre", "categoria", "precio_clp", "stock"],
        "properties": {
            "producto_id": {"bsonType": "string"},
            "nombre": {"bsonType": "string"},
            "categoria": {"bsonType": "string"},
            "precio_clp": {"bsonType": ["int", "long"], "minimum": 0},
            "stock": {"bsonType": "int", "minimum": 0},
        },
    }
}


def ensure_collection(db, name: str, validator: dict) -> None:
    if name not in db.list_collection_names():
        db.create_collection(name, validator=validator, validationLevel="moderate")
    else:
        db.command(
            "collMod",
            name,
            validator=validator,
            validationLevel="moderate",
            validationAction="error",
        )


def seed_mongodb() -> tuple[int, int]:
    clients = read_json("clientes.json")
    products = read_json("productos.json")

    with mongo_client() as client:
        db = client[MONGO_DB]
        ensure_collection(db, "clientes", CLIENT_SCHEMA)
        ensure_collection(db, "productos", PRODUCT_SCHEMA)

        db.clientes.delete_many({})
        db.productos.delete_many({})
        db.clientes.insert_many(clients, ordered=True)
        db.productos.insert_many(products, ordered=True)
        db.clientes.create_index([("cliente_id", ASCENDING)], unique=True, name="uq_cliente_id")
        db.productos.create_index([("producto_id", ASCENDING)], unique=True, name="uq_producto_id")

        return db.clientes.count_documents({}), db.productos.count_documents({})


def main() -> None:
    client_count, product_count = seed_mongodb()
    print(f"MongoDB cargado: {client_count} clientes y {product_count} productos en '{MONGO_DB}'.")


if __name__ == "__main__":
    main()
