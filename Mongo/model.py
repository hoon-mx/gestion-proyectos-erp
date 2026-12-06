#!/usr/bin/env python3
# Modelo de MongoDB: colecciones proyectos y tareas, índices, carga de datos y los requerimientos 1 a 8.
import csv
import datetime
import json
import logging
import os

# Set logger
log = logging.getLogger()

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')


def to_date(texto):
    return datetime.datetime.fromisoformat(texto)


def create_indexes(db):
    log.info("Creating MongoDB indexes")
    # No visto en clase: create_index es el createIndex de mongosh escrito desde Python. Un índice evita revisar la colección documento por documento: Mongo va directo a los que coinciden.
    # Índice 1 · ÚNICO en proyectos.nombre · R1 (opción 9): encuentra la ficha del proyecto por su nombre sin revisar toda la colección.
    # No visto en clase: unique=True hace que Mongo rechace un segundo proyecto con el mismo nombre.
    db.proyectos.create_index("nombre", unique=True)
    # Índice 2 · COMPUESTO · R2 (opción 10): primero la igualdad (proyecto y etapa) y luego el orden del tablero (prioridad -1 = mayor primero, fecha_limite 1 = la más próxima); las tareas salen ya ordenadas y Mongo no ordena en memoria.
    db.tareas.create_index([("proyecto.nombre", 1), ("etapa", 1), ("prioridad", -1), ("fecha_limite", 1)])
    # Índice 3 · COMPUESTO · R3, R5 y R7 (opciones 11, 13 y 15): filtran por proyecto y por si la tarea está cerrada; en R3 también el rango fecha_limite menor a hoy.
    db.tareas.create_index([("proyecto.nombre", 1), ("cerrada", 1), ("fecha_limite", 1)])
    # Índice 4 · TEXTO en titulo y descripcion, en español · R4 (opción 12): sin él $text no funciona; en español "factura" también encuentra "facturas" y "facturación".
    db.tareas.create_index([("titulo", "text"), ("descripcion", "text")], default_language="spanish")
    # Índice 5 · COMPUESTO · R6 (opción 14): sirve al primer $match de la agregación, que deja solo las tareas de los proyectos activos del cliente.
    db.tareas.create_index([("proyecto.cliente", 1), ("proyecto.activo", 1)])
    # Índice 6 · SENCILLO en proyectos.tipo_servicio · R8 (opción 16): trae los proyectos de un tipo de servicio con su plantilla.
    db.proyectos.create_index("tipo_servicio")


def delete_all(db):
    log.info("Deleting MongoDB collections")
    db.proyectos.drop()
    db.tareas.drop()


def count_documents(db):
    return {"proyectos": db.proyectos.count_documents({}), "tareas": db.tareas.count_documents({})}


def bulk_insert(db):  # Lee los archivos de data/ (proyectos.json, tareas.json y empleados.csv) y los inserta en MongoDB
    with open(os.path.join(DATA_DIR, 'proyectos.json'), encoding='utf-8') as f:
        proyectos = json.load(f)
    with open(os.path.join(DATA_DIR, 'tareas.json'), encoding='utf-8') as f:
        tareas = json.load(f)
    with open(os.path.join(DATA_DIR, 'empleados.csv'), encoding='utf-8') as f:
        empleados = {}
        for e in csv.DictReader(f):
            empleados[e['empleado_id']] = e['nombre']

    # proyectos: cada uno con su plantilla embebida
    for p in proyectos:
        p["fecha_inicio"] = to_date(p["fecha_inicio"])
        p["fecha_fin"] = to_date(p["fecha_fin"])
        del p["equipo"]
    resultado = db.proyectos.insert_many(proyectos)
    print(f"MongoDB: {len(resultado.inserted_ids)} proyectos insertados")

    # tareas: cada una lleva los datos del proyecto que se usan para filtrar
    datos_proyecto = {}
    for p in db.proyectos.find({}, {"codigo": 1, "nombre": 1, "cliente.nombre": 1, "activo": 1}):
        datos_proyecto[p["codigo"]] = {"proyecto_id": p["_id"], "codigo": p["codigo"], "nombre": p["nombre"],
                                       "cliente": p["cliente"]["nombre"], "activo": p["activo"]}
    documentos = []
    for t in tareas:
        documentos.append({
            "folio": t["folio"],
            "titulo": t["titulo"],
            "descripcion": t["descripcion"],
            "proyecto": datos_proyecto[t["proyecto"]],
            "etapa": t["etapa"],
            "cerrada": t["cerrada"],
            "prioridad": t["prioridad"],
            "etiquetas": t["etiquetas"],
            "asignados": [{"empleado_id": e, "nombre": empleados[e]} for e in t["asignados"]],
            "fecha_creacion": to_date(t["fecha_creacion"]),
            "fecha_limite": to_date(t["fecha_limite"]),
            "horas_estimadas": t["horas_estimadas"],
            "horas_registradas": t["horas_registradas"],
            "subtareas": t["subtareas"],
        })
    resultado = db.tareas.insert_many(documentos)
    print(f"MongoDB: {len(resultado.inserted_ids)} tareas insertadas")


def nombres(asignados):
    return ", ".join(a["nombre"] for a in asignados)


# R1: Ficha completa de un proyecto por su nombre
def get_proyecto(db, nombre):
    log.info(f"Retrieving project: {nombre}")
    p = db.proyectos.find_one({"nombre": nombre}, {"_id": 0, "plantilla": 0})

    print(f"\n=== Ficha del proyecto {nombre} ===")
    if not p:
        print("No existe un proyecto con ese nombre")
        return
    cliente = p["cliente"]
    print(f"Código: {p['codigo']}  ({p['tipo_servicio']})")
    print(f"Cliente: {cliente['nombre']}  RFC {cliente['rfc']}")
    print(f"Contacto: {cliente['contacto']['nombre']}, {cliente['contacto']['correo']}, {cliente['contacto']['telefono']}")
    print(f"Líder: {p['lider']['nombre']}")
    print(f"Fechas: del {p['fecha_inicio'].date()} al {p['fecha_fin'].date()}")
    print(f"Horas presupuestadas: {p['horas_presupuestadas']:.0f}")
    print(f"Etapas: {', '.join(p['etapas'])}")
    config = p["configuracion"]
    print(f"Configuración: facturable {config['facturable']}, ${config['tarifa_hora']:,.2f} la hora, privacidad {config['privacidad']}")


# R2: Tablero de un proyecto por etapa
def get_tablero(db, nombre, etapa):
    log.info(f"Retrieving board for project: {nombre}, stage: {etapa}")
    query = {"proyecto.nombre": nombre, "etapa": etapa}
    projection = {"folio": 1, "titulo": 1, "asignados": 1, "prioridad": 1, "fecha_limite": 1, "horas_estimadas": 1, "etiquetas": 1, "_id": 0}
    # No visto en clase: .sort() del cursor. En clase el orden se vio con $sort dentro de aggregate;
    # .sort() hace lo mismo sobre el resultado del find (1 ascendente, -1 descendente).
    tareas = db.tareas.find(query, projection).sort([("prioridad", -1), ("fecha_limite", 1)])

    print(f"\n=== Tablero de {nombre}: {etapa} ===")
    for t in tareas:
        print(f"{t['folio']}  prioridad {t['prioridad']}  vence {t['fecha_limite'].date()}  {t['titulo']}")
        print(f"    asignados: {nombres(t['asignados'])}  ·  {t['horas_estimadas']:.0f} h  ·  etiquetas: {', '.join(t['etiquetas'])}")


# R3: Tareas vencidas de un proyecto
def get_tareas_vencidas(db, nombre, fecha):
    log.info(f"Retrieving overdue tasks for project: {nombre}")
    query = {"proyecto.nombre": nombre, "cerrada": False, "fecha_limite": {"$lt": fecha}}
    projection = {"folio": 1, "titulo": 1, "asignados": 1, "etapa": 1, "fecha_limite": 1, "_id": 0}
    # No visto en clase: .sort() del cursor (ver R2).
    tareas = db.tareas.find(query, projection).sort("fecha_limite", 1)

    print(f"\n=== Tareas vencidas de {nombre} al {fecha.date()} ===")
    for t in tareas:
        print(f"{t['folio']}  venció {t['fecha_limite'].date()}  {t['etapa']}  {t['titulo']}  ({nombres(t['asignados'])})")


# R4: Búsqueda de tareas por palabras
def buscar_tareas(db, nombre, palabras):
    log.info(f"Searching tasks in project: {nombre} with: {palabras}")
    query = {"proyecto.nombre": nombre, "$text": {"$search": palabras, "$language": "spanish"}}
    # No visto en clase: {"$meta": "textScore"} trae la calificación de relevancia que $text le da a cada
    # tarea, y el .sort() (ver R2) la usa para ordenar de la más relevante a la menos.
    projection = {"folio": 1, "titulo": 1, "etapa": 1, "asignados": 1, "score": {"$meta": "textScore"}, "_id": 0}
    tareas = db.tareas.find(query, projection).sort([("score", {"$meta": "textScore"})])

    print(f"\n=== Tareas de {nombre} que contienen: {palabras} ===")
    for t in tareas:
        print(f"{t['folio']}  {t['titulo']}  ({t['etapa']}, {nombres(t['asignados'])})  relevancia {t['score']:.2f}")


# R5 (opción 13): Avance del proyecto por etapa. AGREGACIÓN = pipeline de etapas; cada etapa recibe lo que dejó la anterior
def get_avance_por_etapa(db, nombre):
    log.info(f"Aggregating progress by stage for project: {nombre}")
    pipeline = [
        {"$match": {"proyecto.nombre": nombre}},  # $match = FILTRO: deja solo las tareas cuyo proyecto.nombre es el proyecto pedido
        {"$group": {"_id": "$etapa", "total_tareas": {"$sum": 1}, "horas_estimadas": {"$sum": "$horas_estimadas"}}},  # $group = AGRUPA por etapa (_id): total_tareas cuenta (+1 por tarea) y horas_estimadas suma
        {"$sort": {"total_tareas": -1}},  # $sort = ORDENA por total_tareas, -1 = de más tareas a menos
    ]
    resultados = db.tareas.aggregate(pipeline)  # aggregate corre el pipeline sobre la colección tareas

    print(f"\n=== Avance por etapa de {nombre} ===")
    for r in resultados:
        print(f"{r['_id']}: {r['total_tareas']} tareas, {r['horas_estimadas']:.0f} horas estimadas")


# R6 (opción 14): Proyectos activos de un cliente que consumieron más del 80% de sus horas (agregación; usa el índice 4, cliente + activo)
def get_proyectos_consumidos(db, cliente):
    log.info(f"Aggregating hours used for client: {cliente}")
    pipeline = [
        {"$match": {"proyecto.cliente": cliente, "proyecto.activo": True, "horas_estimadas": {"$gt": 0}}},  # $match = FILTRO: tareas del cliente, de proyectos activos y con horas estimadas > 0 (evita dividir entre 0)
        {"$group": {"_id": "$proyecto.nombre", "horas_estimadas": {"$sum": "$horas_estimadas"}, "horas_registradas": {"$sum": "$horas_registradas"}}},  # $group = AGRUPA por proyecto (_id) y suma horas estimadas y registradas
        # $project = DA FORMA a la salida: renombra _id a proyecto y calcula porcentaje_consumido = registradas ÷ estimadas × 100
        # ($divide no visto en clase: divide registradas entre estimadas; $multiply, visto en clase, lo multiplica por 100).
        {"$project": {"_id": 0, "proyecto": "$_id", "horas_estimadas": 1, "horas_registradas": 1,
                      "porcentaje_consumido": {"$multiply": [{"$divide": ["$horas_registradas", "$horas_estimadas"]}, 100]}}},
        {"$match": {"porcentaje_consumido": {"$gt": 80}}},  # segundo $match = FILTRO sobre lo calculado: solo los que pasan del 80 %
        {"$sort": {"porcentaje_consumido": -1}},  # $sort = ORDENA por porcentaje, -1 = el más consumido primero
    ]
    resultados = db.tareas.aggregate(pipeline)

    print(f"\n=== Proyectos activos de {cliente} con más del 80% de sus horas consumidas ===")
    for r in resultados:
        print(f"{r['proyecto']}: {r['horas_registradas']:.0f} de {r['horas_estimadas']:.0f} horas ({r['porcentaje_consumido']:.1f}%)")


# R7 (opción 15): Carga pendiente por empleado en un proyecto (agregación)
def get_carga_por_empleado(db, nombre):
    log.info(f"Aggregating pending work by employee for project: {nombre}")
    pipeline = [
        {"$match": {"proyecto.nombre": nombre, "cerrada": False}},  # $match = FILTRO: tareas del proyecto que siguen abiertas (cerrada: false)
        {"$unwind": "$asignados"},  # $unwind = ABRE el arreglo asignados: una tarea con 2 personas se vuelve 2 filas, una por persona
        {"$group": {"_id": "$asignados.nombre", "tareas_abiertas": {"$sum": 1}, "horas_pendientes": {"$sum": "$horas_estimadas"}}},  # $group = AGRUPA por persona (_id): cuenta tareas abiertas y suma horas pendientes
        {"$sort": {"horas_pendientes": -1}},  # $sort = ORDENA por horas_pendientes, -1 = el más cargado primero
    ]
    resultados = db.tareas.aggregate(pipeline)

    print(f"\n=== Carga pendiente por empleado en {nombre} ===")
    for r in resultados:
        print(f"{r['_id']}: {r['tareas_abiertas']} tareas abiertas, {r['horas_pendientes']:.0f} horas pendientes")


# R8: Proyectos de un tipo de servicio con su plantilla
def get_plantillas(db, tipo_servicio):
    log.info(f"Retrieving projects of service type: {tipo_servicio}")
    proyectos = db.proyectos.find({"tipo_servicio": tipo_servicio}, {"nombre": 1, "etapas": 1, "plantilla": 1, "_id": 0})

    print(f"\n=== Proyectos de {tipo_servicio} con su plantilla ===")
    for p in proyectos:
        plantilla = p["plantilla"]
        print(f"{p['nombre']}")
        print(f"  Etapas: {', '.join(p['etapas'])}")
        print(f"  Plantilla: {plantilla['descripcion']} ({plantilla['duracion_estimada_semanas']} semanas)")
        for tarea in plantilla["tareas_base"]:
            print(f"    - {tarea['titulo']}: {tarea['horas_sugeridas']:.0f} h, {tarea['habilidad_requerida']}")
