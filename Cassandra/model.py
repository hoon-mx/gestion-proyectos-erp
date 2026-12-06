#!/usr/bin/env python3
# Modelo de Cassandra: tablas, carga de datos y los requerimientos 1 a 8.
import csv
import datetime
import json
import logging
import os

import time_uuid
from cassandra.query import BatchStatement

# Set logger
log = logging.getLogger()

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')

# Tabla 1: requerimiento 1
CREATE_CAMBIOS_BY_TAREA = """
    CREATE TABLE IF NOT EXISTS cambios_by_tarea (
        folio TEXT,
        fecha_cambio TIMESTAMP,
        cambio_id TIMEUUID,
        campo_modificado TEXT,
        valor_anterior TEXT,
        valor_nuevo TEXT,
        empleado TEXT,
        PRIMARY KEY (folio, fecha_cambio, cambio_id)
    ) WITH CLUSTERING ORDER BY (fecha_cambio DESC, cambio_id ASC)
"""

# Tabla 2: requerimiento 2
# No visto en clase: BOOLEAN guarda verdadero o falso; aquí, si la hora se le cobra al cliente.
CREATE_HORAS_BY_EMPLEADO = """
    CREATE TABLE IF NOT EXISTS horas_by_empleado (
        correo_empleado TEXT,
        fecha DATE,
        registro_id TIMEUUID,
        proyecto TEXT,
        tarea TEXT,
        horas FLOAT,
        descripcion TEXT,
        facturable BOOLEAN,
        PRIMARY KEY (correo_empleado, fecha, registro_id)
    ) WITH CLUSTERING ORDER BY (fecha DESC, registro_id ASC)
"""

# Tabla 3: requerimiento 3
# No visto en clase: BOOLEAN (ver tabla 2).
CREATE_HORAS_BY_PROYECTO_MES = """
    CREATE TABLE IF NOT EXISTS horas_by_proyecto_mes (
        nombre_proyecto TEXT,
        mes TEXT,
        fecha DATE,
        registro_id TIMEUUID,
        empleado TEXT,
        tarea TEXT,
        horas FLOAT,
        facturable BOOLEAN,
        tarifa_hora FLOAT,
        PRIMARY KEY ((nombre_proyecto, mes), fecha, registro_id)
    ) WITH CLUSTERING ORDER BY (fecha ASC, registro_id ASC)
"""

# Tabla 4: requerimientos 4 y 5 (las dos consultas leen la misma partición, el proyecto)
CREATE_ACTIVIDAD_BY_PROYECTO = """
    CREATE TABLE IF NOT EXISTS actividad_by_proyecto (
        nombre_proyecto TEXT,
        fecha DATE,
        hora TIMESTAMP,
        folio TEXT,
        tipo_evento TEXT,
        tarea TEXT,
        empleado TEXT,
        etapa_anterior TEXT,
        etapa_nueva TEXT,
        detalle TEXT,
        PRIMARY KEY (nombre_proyecto, fecha, hora, folio)
    ) WITH CLUSTERING ORDER BY (fecha DESC, hora DESC, folio ASC)
"""

# Tabla 5: requerimiento 6
CREATE_TAREAS_CERRADAS = """
    CREATE TABLE IF NOT EXISTS tareas_cerradas_by_empleado_mes (
        correo_empleado TEXT,
        mes TEXT,
        fecha_cierre TIMESTAMP,
        folio TEXT,
        tarea TEXT,
        proyecto TEXT,
        horas_estimadas FLOAT,
        horas_reales FLOAT,
        PRIMARY KEY ((correo_empleado, mes), fecha_cierre, folio)
    ) WITH CLUSTERING ORDER BY (fecha_cierre DESC, folio ASC)
"""

# Tabla 6: requerimiento 7
CREATE_REPORTES_BY_PROYECTO = """
    CREATE TABLE IF NOT EXISTS reportes_by_proyecto (
        nombre_proyecto TEXT,
        fecha_reporte DATE,
        estado TEXT,
        porcentaje_avance INT,
        comentario TEXT,
        autor TEXT,
        PRIMARY KEY (nombre_proyecto, fecha_reporte)
    ) WITH CLUSTERING ORDER BY (fecha_reporte DESC)
"""

# Tabla 7: requerimiento 8
CREATE_HITOS_BY_PROYECTO = """
    CREATE TABLE IF NOT EXISTS hitos_by_proyecto (
        nombre_proyecto TEXT,
        fecha_alcanzado DATE,
        hito TEXT,
        fecha_planeada DATE,
        monto_a_facturar FLOAT,
        PRIMARY KEY (nombre_proyecto, fecha_alcanzado, hito)
    ) WITH CLUSTERING ORDER BY (fecha_alcanzado ASC, hito ASC)
"""

TABLAS = ["cambios_by_tarea", "horas_by_empleado", "horas_by_proyecto_mes", "actividad_by_proyecto",
          "tareas_cerradas_by_empleado_mes", "reportes_by_proyecto", "hitos_by_proyecto"]

# Query statements
# R1
SELECT_CAMBIOS_BY_TAREA = """
    SELECT fecha_cambio, campo_modificado, valor_anterior, valor_nuevo, empleado
    FROM cambios_by_tarea
    WHERE folio = ?
"""

# R2
SELECT_HORAS_BY_EMPLEADO = """
    SELECT fecha, proyecto, tarea, horas, descripcion, facturable
    FROM horas_by_empleado
    WHERE correo_empleado = ? AND fecha >= ? AND fecha <= ?
    ORDER BY fecha ASC
"""

# R3
SELECT_HORAS_BY_PROYECTO_MES = """
    SELECT fecha, empleado, tarea, horas, facturable, tarifa_hora
    FROM horas_by_proyecto_mes
    WHERE nombre_proyecto = ? AND mes = ?
"""

# R4
# No visto en clase: LIMIT corta el resultado a las primeras 30 filas de la partición.
SELECT_ACTIVIDAD_RECIENTE = """
    SELECT fecha, hora, tipo_evento, tarea, empleado, detalle
    FROM actividad_by_proyecto
    WHERE nombre_proyecto = ?
    LIMIT 30
"""

# R5
SELECT_ACTIVIDAD_DEL_DIA = """
    SELECT hora, folio, tipo_evento, tarea, etapa_anterior, etapa_nueva, empleado
    FROM actividad_by_proyecto
    WHERE nombre_proyecto = ? AND fecha = ?
    ORDER BY fecha ASC, hora ASC
"""

# R6
SELECT_TAREAS_CERRADAS = """
    SELECT fecha_cierre, folio, tarea, proyecto, horas_estimadas, horas_reales
    FROM tareas_cerradas_by_empleado_mes
    WHERE correo_empleado = ? AND mes = ?
"""

# R7
SELECT_REPORTES = """
    SELECT fecha_reporte, estado, porcentaje_avance, comentario, autor
    FROM reportes_by_proyecto
    WHERE nombre_proyecto = ? AND fecha_reporte >= ? AND fecha_reporte <= ?
"""

# R8
SELECT_HITOS = """
    SELECT fecha_alcanzado, hito, fecha_planeada, monto_a_facturar
    FROM hitos_by_proyecto
    WHERE nombre_proyecto = ?
"""


def create_schema(session):
    log.info("Creating gestion_proyectos schema")
    session.execute(CREATE_CAMBIOS_BY_TAREA)
    session.execute(CREATE_HORAS_BY_EMPLEADO)
    session.execute(CREATE_HORAS_BY_PROYECTO_MES)
    session.execute(CREATE_ACTIVIDAD_BY_PROYECTO)
    session.execute(CREATE_TAREAS_CERRADAS)
    session.execute(CREATE_REPORTES_BY_PROYECTO)
    session.execute(CREATE_HITOS_BY_PROYECTO)


def delete_all(session):
    log.info("Truncating gestion_proyectos tables")
    for tabla in TABLAS:
        session.execute(f"TRUNCATE {tabla}")


def count_rows(session):
    conteo = {}
    for tabla in TABLAS:
        conteo[tabla] = len(list(session.execute(f"SELECT * FROM {tabla}")))
    return conteo


def read_csv(nombre):
    with open(os.path.join(DATA_DIR, nombre), encoding='utf-8') as f:
        return list(csv.DictReader(f))


def new_timeuuid(fecha):
    return time_uuid.TimeUUID.with_timestamp(time_uuid.mkutime(fecha))


def execute_batch(session, stmt, data):
    batch_size = 10
    for i in range(0, len(data), batch_size):
        batch = BatchStatement()
        for item in data[i : i+batch_size]:
            batch.add(stmt, item)
        session.execute(batch)

# Lee los archivos de data/ y los inserta en las 7 tablas de Cassandra
def bulk_insert(session):
    # Prepare statements
    cambios_stmt = session.prepare("INSERT INTO cambios_by_tarea (folio, fecha_cambio, cambio_id, campo_modificado, valor_anterior, valor_nuevo, empleado) VALUES (?, ?, ?, ?, ?, ?, ?)")
    horas_emp_stmt = session.prepare("INSERT INTO horas_by_empleado (correo_empleado, fecha, registro_id, proyecto, tarea, horas, descripcion, facturable) VALUES (?, ?, ?, ?, ?, ?, ?, ?)")
    horas_pry_stmt = session.prepare("INSERT INTO horas_by_proyecto_mes (nombre_proyecto, mes, fecha, registro_id, empleado, tarea, horas, facturable, tarifa_hora) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)")
    actividad_stmt = session.prepare("INSERT INTO actividad_by_proyecto (nombre_proyecto, fecha, hora, folio, tipo_evento, tarea, empleado, etapa_anterior, etapa_nueva, detalle) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)")
    cerradas_stmt = session.prepare("INSERT INTO tareas_cerradas_by_empleado_mes (correo_empleado, mes, fecha_cierre, folio, tarea, proyecto, horas_estimadas, horas_reales) VALUES (?, ?, ?, ?, ?, ?, ?, ?)")
    reportes_stmt = session.prepare("INSERT INTO reportes_by_proyecto (nombre_proyecto, fecha_reporte, estado, porcentaje_avance, comentario, autor) VALUES (?, ?, ?, ?, ?, ?)")
    hitos_stmt = session.prepare("INSERT INTO hitos_by_proyecto (nombre_proyecto, fecha_alcanzado, hito, fecha_planeada, monto_a_facturar) VALUES (?, ?, ?, ?, ?)")

    cambios_data = []
    for c in read_csv('cambios.csv'):
        fecha = datetime.datetime.fromisoformat(c['fecha_cambio'])
        cambios_data.append((c['folio'], fecha, new_timeuuid(fecha), c['campo_modificado'], c['valor_anterior'], c['valor_nuevo'], c['empleado']))

    # Cada registro de horas se escribe dos veces: por empleado y por proyecto y mes
    horas_emp_data = []
    horas_pry_data = []
    for i, h in enumerate(read_csv('horas.csv')):
        fecha = datetime.date.fromisoformat(h['fecha'])
        # el segundo es el número de registro para que dos registros del mismo día no tengan el mismo id
        registro_id = new_timeuuid(datetime.datetime.combine(fecha, datetime.time(12)) + datetime.timedelta(seconds=i))
        facturable = h['facturable'] == 'True'
        horas_emp_data.append((h['correo_empleado'], fecha, registro_id, h['proyecto'], h['tarea'], float(h['horas']), h['descripcion'], facturable))
        horas_pry_data.append((h['proyecto'], h['fecha'][:7], fecha, registro_id, h['empleado'], h['tarea'], float(h['horas']), facturable, float(h['tarifa_hora'])))

    actividad_data = []
    for a in read_csv('actividad.csv'):
        hora = datetime.datetime.fromisoformat(a['fecha_hora'])
        actividad_data.append((a['proyecto'], hora.date(), hora, a['folio'], a['tipo_evento'], a['tarea'], a['empleado'], a['etapa_anterior'], a['etapa_nueva'], a['detalle']))

    # Tareas cerradas: salen de tareas.json, el que la cierra es el primer asignado
    empleados = {e['empleado_id']: e for e in read_csv('empleados.csv')}
    with open(os.path.join(DATA_DIR, 'proyectos.json'), encoding='utf-8') as f:
        proyectos = {p['codigo']: p['nombre'] for p in json.load(f)}
    with open(os.path.join(DATA_DIR, 'tareas.json'), encoding='utf-8') as f:
        tareas = json.load(f)
    cerradas_data = []
    for t in tareas:
        if t['cerrada']:
            cierre = datetime.datetime.fromisoformat(t['fecha_cierre']).replace(hour=18)
            correo = empleados[t['asignados'][0]]['correo']
            cerradas_data.append((correo, t['fecha_cierre'][:7], cierre, t['folio'], t['titulo'], proyectos[t['proyecto']], t['horas_estimadas'], t['horas_registradas']))

    reportes_data = []
    for r in read_csv('reportes.csv'):
        reportes_data.append((r['proyecto'], datetime.date.fromisoformat(r['fecha_reporte']), r['estado'], int(r['porcentaje_avance']), r['comentario'], r['autor']))

    hitos_data = []
    for h in read_csv('hitos.csv'):
        hitos_data.append((h['proyecto'], datetime.date.fromisoformat(h['fecha_alcanzado']), h['hito'], datetime.date.fromisoformat(h['fecha_planeada']), float(h['monto_a_facturar'])))

    # Execute batch inserts
    execute_batch(session, cambios_stmt, cambios_data)
    execute_batch(session, horas_emp_stmt, horas_emp_data)
    execute_batch(session, horas_pry_stmt, horas_pry_data)
    execute_batch(session, actividad_stmt, actividad_data)
    execute_batch(session, cerradas_stmt, cerradas_data)
    execute_batch(session, reportes_stmt, reportes_data)
    execute_batch(session, hitos_stmt, hitos_data)
    print(f"Cassandra: {len(cambios_data)} cambios, {len(horas_emp_data)} registros de horas (en 2 tablas), "
          f"{len(actividad_data)} eventos, {len(cerradas_data)} tareas cerradas, {len(reportes_data)} reportes y {len(hitos_data)} hitos")


# R1: Historial de cambios de una tarea
def get_cambios_by_tarea(session, folio):
    log.info(f"Retrieving changes for task: {folio}")
    stmt = session.prepare(SELECT_CAMBIOS_BY_TAREA)
    rows = session.execute(stmt, [folio])

    print(f"\n=== Historial de cambios de la tarea {folio} ===")
    for row in rows:
        print(f"{row.fecha_cambio}  {row.campo_modificado}: {row.valor_anterior} -> {row.valor_nuevo}  (por {row.empleado})")


# R2: Horas registradas por un empleado entre dos fechas
def get_horas_by_empleado(session, correo, fecha_inicio, fecha_fin):
    log.info(f"Retrieving hours for employee: {correo}")
    stmt = session.prepare(SELECT_HORAS_BY_EMPLEADO)
    rows = session.execute(stmt, [correo, fecha_inicio, fecha_fin])

    print(f"\n=== Horas de {correo} del {fecha_inicio} al {fecha_fin} ===")
    total = 0
    for row in rows:
        total += row.horas
        facturable = "facturable" if row.facturable else "no facturable"
        print(f"{row.fecha}  {row.horas:.1f} h  {row.proyecto} / {row.tarea}  ({row.descripcion}, {facturable})")
    print(f"Total: {total:.1f} horas")


# R3: Horas de un proyecto en un mes para facturar
def get_horas_by_proyecto_mes(session, proyecto, mes):
    log.info(f"Retrieving hours for project: {proyecto} in {mes}")
    stmt = session.prepare(SELECT_HORAS_BY_PROYECTO_MES)
    rows = session.execute(stmt, [proyecto, mes])

    print(f"\n=== Horas de {proyecto} en {mes} ===")
    total = 0
    for row in rows:
        facturable = "facturable" if row.facturable else "no facturable"
        if row.facturable:
            total += row.horas * row.tarifa_hora
        print(f"{row.fecha}  {row.horas:.1f} h  {row.empleado}  {row.tarea}  ({facturable}, ${row.tarifa_hora:,.2f} la hora)")
    print(f"Total a facturar: ${total:,.2f}")


# R4: Últimos 30 eventos de un proyecto
def get_actividad_reciente(session, proyecto):
    log.info(f"Retrieving recent activity for project: {proyecto}")
    stmt = session.prepare(SELECT_ACTIVIDAD_RECIENTE)
    rows = session.execute(stmt, [proyecto])

    print(f"\n=== Últimos 30 eventos de {proyecto} ===")
    for row in rows:
        print(f"{row.hora}  {row.tipo_evento}: {row.tarea}  ({row.empleado}) {row.detalle}")


# R5: Actividad de un proyecto en un día
def get_actividad_del_dia(session, proyecto, fecha):
    log.info(f"Retrieving activity for project: {proyecto} on {fecha}")
    stmt = session.prepare(SELECT_ACTIVIDAD_DEL_DIA)
    rows = session.execute(stmt, [proyecto, fecha])

    print(f"\n=== Actividad de {proyecto} el {fecha} ===")
    for row in rows:
        etapas = f"  {row.etapa_anterior} -> {row.etapa_nueva}" if row.etapa_nueva else ""
        print(f"{row.hora.strftime('%H:%M')}  {row.folio}  {row.tipo_evento}: {row.tarea}{etapas}  ({row.empleado})")


# R6: Tareas cerradas por un empleado en un mes
def get_tareas_cerradas(session, correo, mes):
    log.info(f"Retrieving closed tasks for employee: {correo} in {mes}")
    stmt = session.prepare(SELECT_TAREAS_CERRADAS)
    rows = session.execute(stmt, [correo, mes])

    print(f"\n=== Tareas cerradas por {correo} en {mes} ===")
    for row in rows:
        print(f"{row.fecha_cierre.date()}  {row.folio}  {row.tarea}  ({row.proyecto})  estimadas {row.horas_estimadas:.0f} h, reales {row.horas_reales:.0f} h")


# R7: Reportes semanales de un proyecto entre dos fechas
def get_reportes(session, proyecto, fecha_inicio, fecha_fin):
    log.info(f"Retrieving status reports for project: {proyecto}")
    stmt = session.prepare(SELECT_REPORTES)
    rows = session.execute(stmt, [proyecto, fecha_inicio, fecha_fin])

    print(f"\n=== Reportes de {proyecto} del {fecha_inicio} al {fecha_fin} ===")
    for row in rows:
        print(f"{row.fecha_reporte}  {row.estado}  {row.porcentaje_avance}%  {row.comentario}  ({row.autor})")


# R8: Hitos alcanzados de un proyecto
def get_hitos(session, proyecto):
    log.info(f"Retrieving milestones for project: {proyecto}")
    stmt = session.prepare(SELECT_HITOS)
    rows = session.execute(stmt, [proyecto])

    print(f"\n=== Hitos alcanzados de {proyecto} ===")
    for row in rows:
        print(f"{row.fecha_alcanzado}  {row.hito}  (planeado para {row.fecha_planeada})  ${row.monto_a_facturar:,.2f}")
