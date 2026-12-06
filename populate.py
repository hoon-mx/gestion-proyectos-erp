#!/usr/bin/env python3
# Pobla las tres bases con los datos de data/ (los genera data/generar_datos.py con Faker).
#   python populate.py poblar   borra lo que haya y carga los datos en las tres bases
#   python populate.py borrar   solo borra los datos de las tres bases
#   python populate.py contar   muestra cuántos datos tiene cada base
import argparse

import connect
from Cassandra import model as cassandra_model
from Dgraph import model as dgraph_model
from Mongo import model as mongo_model


def contar(db, session, client):
    print("\nDatos en cada base:")
    print(f"  MongoDB: {mongo_model.count_documents(db)}")
    print(f"  Cassandra: {cassandra_model.count_rows(session)}")
    print(f"  Dgraph: {dgraph_model.count_nodes(client)}")


def borrar(db, session, client):
    # MongoDB: drop() elimina las colecciones con sus documentos y sus índices
    mongo_model.delete_all(db)
    # Cassandra: TRUNCATE vacía las 7 tablas, pero las tablas se quedan
    cassandra_model.delete_all(session)
    # Dgraph: drop_all elimina los datos y también el esquema
    dgraph_model.delete_all(client)
    print("Se borraron los datos de MongoDB, Cassandra y Dgraph")


def poblar(db, session, client):
    # MongoDB: proyectos (con su plantilla embebida) y tareas; las colecciones se crean solas al insertar.
    # Después se crean los 6 índices, porque borrar los eliminó con las colecciones.
    mongo_model.bulk_insert(db)
    mongo_model.create_indexes(db)
    # Cassandra: las 7 tablas, con sentencias preparadas y batch
    cassandra_model.bulk_insert(session)
    # Dgraph: se vuelve a aplicar el esquema (atributos, relaciones, índices, @reverse y tipos), porque borrar
    # lo eliminó, y después una mutación RDF con todos los nodos, relaciones y facets
    dgraph_model.create_schema(client)
    dgraph_model.load_data(client)


def main():
    parser = argparse.ArgumentParser(description="Pobla las tres bases del proyecto")
    parser.add_argument('accion', choices=['poblar', 'borrar', 'contar'], help="qué hacer con las bases")
    args = parser.parse_args()

    db = connect.connect_mongo()
    session = connect.connect_cassandra()
    # Cassandra: crea las 7 tablas si no existen (IF NOT EXISTS). Va antes de todo porque contar y borrar
    # necesitan las tablas; borrar solo las vacía, así que se crean una vez y se quedan.
    cassandra_model.create_schema(session)
    client = connect.connect_dgraph()

    if args.accion == 'contar':
        contar(db, session, client)
    elif args.accion == 'borrar':
        borrar(db, session, client)
        contar(db, session, client)
    else:
        borrar(db, session, client)
        poblar(db, session, client)
        contar(db, session, client)


if __name__ == '__main__':
    main()
