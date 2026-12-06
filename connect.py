#!/usr/bin/env python3
import logging
import os

import pydgraph
from cassandra.cluster import Cluster
from pymongo import MongoClient

# Set logger
# Logger: todo lo que hace el programa queda escrito en gestion_proyectos.log (fecha, nivel y mensaje)
log = logging.getLogger()
log.setLevel('INFO')
handler = logging.FileHandler('gestion_proyectos.log')
handler.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(name)s: %(message)s"))
log.addHandler(handler)

# Read env vars related to each database
# Dirección de cada base: se lee de una variable de entorno y, si no existe, se usa la de Docker en localhost
MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
MONGO_DB = os.getenv('MONGO_DB', 'gestion_proyectos')

CLUSTER_IPS = os.getenv('CASSANDRA_CLUSTER_IPS', '127.0.0.1')
KEYSPACE = os.getenv('CASSANDRA_KEYSPACE', 'gestion_proyectos')
REPLICATION_FACTOR = os.getenv('CASSANDRA_REPLICATION_FACTOR', '1')

DGRAPH_URI = os.getenv('DGRAPH_URI', 'localhost:9080')

# Keyspace = el contenedor de las tablas de Cassandra (como la base en Mongo). Una sola copia, porque hay un solo nodo
CREATE_KEYSPACE = """
        CREATE KEYSPACE IF NOT EXISTS {}
        WITH replication = {{ 'class': 'SimpleStrategy', 'replication_factor': {} }}
"""


# MongoDB · MongoClient = la CONEXIÓN con el servidor de Mongo (puerto 27017)
#           db = client['gestion_proyectos'] = la BASE, de donde salen las colecciones proyectos y tareas
# Regresa: db (la base)
def connect_mongo():
    log.info(f"Connecting to MongoDB at {MONGO_URI}")
    # No visto en clase: serverSelectionTimeoutMS=5000 hace que la conexión falle a los 5 segundos si
    # Mongo no está arriba, en vez de esperar los 30 que trae por defecto.
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    # No visto en clase: el ping comprueba que Mongo contesta; sin él, MongoClient no avisa que Mongo
    # está apagado hasta la primera consulta.
    client.admin.command('ping')
    return client[MONGO_DB]


# Cassandra · Cluster = los nodos del servidor (puerto 9042); cluster.connect() abre la SESIÓN
#             la sesión crea el keyspace si no existe y se queda trabajando dentro de él
# Regresa: session (la sesión dentro del keyspace), con la que se ejecuta el CQL
def connect_cassandra():
    log.info(f"Connecting to Cassandra cluster {CLUSTER_IPS}")
    cluster = Cluster(CLUSTER_IPS.split(','))
    session = cluster.connect()
    session.execute(CREATE_KEYSPACE.format(KEYSPACE, REPLICATION_FACTOR))
    session.set_keyspace(KEYSPACE)
    return session


# Dgraph · DgraphClientStub = el canal de red al servidor (puerto 9080, gRPC)
#          DgraphClient = el CLIENTE con el que se hacen consultas, transacciones y cambios de esquema
# Regresa: client (el cliente de Dgraph)
def connect_dgraph():
    log.info(f"Connecting to Dgraph at {DGRAPH_URI}")
    client_stub = pydgraph.DgraphClientStub(DGRAPH_URI)
    client = pydgraph.DgraphClient(client_stub)
    # No visto en clase: check_version() le pide su versión a Dgraph para comprobar que contesta.
    client.check_version()
    return client


# Prueba: solo corre con «python connect.py»; si otro archivo hace import connect, esto no se ejecuta
if __name__ == '__main__':
    db = connect_mongo()
    print(f"MongoDB conectado, base: {db.name}")

    session = connect_cassandra()
    print(f"Cassandra conectado, keyspace: {session.keyspace}")

    client = connect_dgraph()
    print(f"Dgraph conectado, versión: {client.check_version()}")  # check_version(): ver connect_dgraph()
