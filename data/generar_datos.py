#!/usr/bin/env python3
# Genera los datos de prueba del proyecto en data/ (CSV y JSON) para poblar las tres bases.
# Usa Faker (es_MX) para los empleados y contactos que no son fijos, y una semilla fija para que
# cada vez que se corre salgan los mismos datos.
import csv
import datetime
import json
import os
import random
import unicodedata

from faker import Faker

DIR = os.path.dirname(os.path.abspath(__file__))
fake = Faker('es_MX')
Faker.seed(740433)
random.seed(740433)

HOY = datetime.date(2026, 11, 27)
ETAPAS = ["Por hacer", "En progreso", "En revisión", "Terminada"]


def quitar_acentos(texto):
    texto = unicodedata.normalize('NFKD', texto)
    return "".join(c for c in texto if not unicodedata.combining(c))


def correo_de(nombre):
    partes = quitar_acentos(nombre).lower().split()
    return f"{partes[0]}.{partes[-1]}@consultora.mx"


def dias_habiles(inicio, fin):
    dias = []
    d = inicio
    while d <= fin:
        if d.weekday() < 5:
            dias.append(d)
        d += datetime.timedelta(days=1)
    return dias


def guardar_csv(nombre, columnas, filas):
    with open(os.path.join(DIR, nombre), 'w', newline='', encoding='utf-8') as f:
        writer = csv.writer(f)
        writer.writerow(columnas)
        writer.writerows(filas)
    print(f"{nombre}: {len(filas)} registros")


def guardar_json(nombre, datos):
    with open(os.path.join(DIR, nombre), 'w', encoding='utf-8') as f:
        json.dump(datos, f, ensure_ascii=False, indent=2)
    print(f"{nombre}: {len(datos)} documentos")


# ---------------- Habilidades ----------------
HABILIDADES = [
    ("HAB-01", "Odoo Contabilidad", "Funcional"),
    ("HAB-02", "Odoo Inventario", "Funcional"),
    ("HAB-03", "Facturación electrónica", "Funcional"),
    ("HAB-04", "Python", "Desarrollo"),
    ("HAB-05", "PostgreSQL", "Desarrollo"),
    ("HAB-06", "Desarrollo web", "Desarrollo"),
    ("HAB-07", "Pruebas de software", "Calidad"),
    ("HAB-08", "Infraestructura en la nube", "Infraestructura"),
    ("HAB-09", "Gestión de proyectos", "Gestión"),
    ("HAB-10", "Capacitación de usuarios", "Funcional"),
]
NOMBRE_HAB = {h[0]: h[1] for h in HABILIDADES}

# ---------------- Equipos ----------------
EQUIPOS = [
    ("EQ-01", "Dirección", "Dirección"),
    ("EQ-02", "Consultoría funcional", "Consultoría"),
    ("EQ-03", "Desarrollo", "Tecnología"),
    ("EQ-04", "Calidad", "Tecnología"),
    ("EQ-05", "Infraestructura", "Tecnología"),
]

# ---------------- Empleados ----------------
# Los primeros seis son fijos porque las consultas de ejemplo los usan.
empleados = [
    # empleado_id, nombre, puesto, fecha_ingreso, equipo, jefe, habilidades {hab: nivel}
    ["EMP-001", "Roberto Díaz", "Director general", "2015-02-02", "EQ-01", "", {"HAB-09": 5}],
    ["EMP-002", "Carlos Mendoza", "Gerente de proyectos", "2017-06-12", "EQ-01", "EMP-001", {"HAB-09": 5, "HAB-01": 3}],
    ["EMP-003", "Ana López", "Consultora funcional", "2019-03-04", "EQ-02", "EMP-002", {"HAB-01": 4, "HAB-03": 3, "HAB-02": 3, "HAB-10": 4}],
    ["EMP-004", "Marta Ruiz", "Consultora funcional", "2020-08-17", "EQ-02", "EMP-002", {"HAB-01": 3, "HAB-03": 2, "HAB-10": 3}],
    ["EMP-005", "Sofía Herrera", "Líder técnica", "2018-01-15", "EQ-03", "EMP-002", {"HAB-04": 5, "HAB-05": 4, "HAB-06": 4, "HAB-09": 3}],
    ["EMP-006", "Luis Ríos", "Desarrollador", "2022-05-09", "EQ-03", "EMP-005", {"HAB-04": 3, "HAB-06": 3, "HAB-03": 2}],
]
OTROS = [
    ("Consultor funcional", "EQ-02", "EMP-002", ["HAB-01", "HAB-02", "HAB-03", "HAB-10"]),
    ("Consultor funcional", "EQ-02", "EMP-002", ["HAB-01", "HAB-02", "HAB-03", "HAB-10"]),
    ("Consultor funcional", "EQ-02", "EMP-002", ["HAB-02", "HAB-03", "HAB-10"]),
    ("Consultor funcional", "EQ-02", "EMP-002", ["HAB-01", "HAB-10"]),
    ("Desarrollador", "EQ-03", "EMP-005", ["HAB-04", "HAB-05", "HAB-06"]),
    ("Desarrollador", "EQ-03", "EMP-005", ["HAB-04", "HAB-06", "HAB-03"]),
    ("Desarrollador", "EQ-03", "EMP-005", ["HAB-04", "HAB-05"]),
    ("Desarrollador", "EQ-03", "EMP-005", ["HAB-06", "HAB-05"]),
    ("Analista de calidad", "EQ-04", "EMP-005", ["HAB-07", "HAB-04"]),
    ("Analista de calidad", "EQ-04", "EMP-005", ["HAB-07", "HAB-01"]),
    ("Ingeniero de infraestructura", "EQ-05", "EMP-005", ["HAB-08", "HAB-05"]),
    ("Ingeniero de infraestructura", "EQ-05", "EMP-005", ["HAB-08", "HAB-04"]),
    ("Capacitador", "EQ-02", "EMP-002", ["HAB-10", "HAB-02"]),
    ("Líder de proyecto", "EQ-01", "EMP-002", ["HAB-09", "HAB-01", "HAB-10"]),
]
usados = {e[1] for e in empleados}
for i, (puesto, equipo, jefe, habs) in enumerate(OTROS):
    nombre = f"{fake.first_name()} {fake.last_name()}"
    while nombre in usados or correo_de(nombre) in {correo_de(n) for n in usados}:
        nombre = f"{fake.first_name()} {fake.last_name()}"
    usados.add(nombre)
    ingreso = fake.date_between(datetime.date(2016, 1, 1), datetime.date(2025, 6, 30)).isoformat()
    niveles = {h: random.randint(1, 5) for h in habs}
    empleados.append([f"EMP-{i + 7:03d}", nombre, puesto, ingreso, equipo, jefe, niveles])
# El cuarto consultor tiene los dos niveles justo por debajo de lo que pide la tarea T-0142
empleados[9][6] = {"HAB-01": 2, "HAB-10": 3}
EMP = {e[0]: e for e in empleados}
for e in empleados:
    e.insert(2, correo_de(e[1]))

# ---------------- Clientes ----------------
# Coordenadas en la Zona Metropolitana de Guadalajara, [longitud, latitud]
CLIENTES = [
    ("CLI-01", "Grupo Ferretero Jalisco", "Ferretería", -103.4040, 20.6720),
    ("CLI-02", "Dulces Tapatíos", "Alimentos", -103.3496, 20.6767),
    ("CLI-03", "Textiles de Occidente", "Textil", -103.3110, 20.6400),
    ("CLI-04", "Clínica San Javier", "Salud", -103.3930, 20.6880),
    ("CLI-05", "Constructora Altamira", "Construcción", -103.4300, 20.6450),
    ("CLI-06", "Mariscos del Pacífico", "Restaurantes", -103.4430, 20.4740),
]
clientes = []
for cid, nombre, industria, lon, lat in CLIENTES:
    rfc = (quitar_acentos(nombre).upper().replace(" ", "")[:3] + fake.date_between(datetime.date(1995, 1, 1), datetime.date(2015, 12, 31)).strftime("%y%m%d") + fake.bothify("???").upper())
    contacto = f"{fake.first_name()} {fake.last_name()}"
    clientes.append([cid, nombre, industria, lat, lon, rfc, contacto, correo_de(contacto).replace("@consultora.mx", "@" + quitar_acentos(nombre).lower().replace(" ", "") + ".mx"), fake.numerify("33########")])
CLI = {c[0]: c for c in clientes}

# ---------------- Proyectos ----------------
PLANTILLAS = {
    "Implementación de ERP": {
        "descripcion": "Implementación de Odoo con contabilidad, inventario, ventas y facturación electrónica",
        "duracion_estimada_semanas": 20,
        "tareas_base": [
            {"titulo": "Levantamiento de procesos", "horas_sugeridas": 24.0, "habilidad_requerida": "Gestión de proyectos"},
            {"titulo": "Configuración contable", "horas_sugeridas": 40.0, "habilidad_requerida": "Odoo Contabilidad"},
            {"titulo": "Configuración de inventario", "horas_sugeridas": 32.0, "habilidad_requerida": "Odoo Inventario"},
            {"titulo": "Facturación electrónica", "horas_sugeridas": 30.0, "habilidad_requerida": "Facturación electrónica"},
            {"titulo": "Migración de datos", "horas_sugeridas": 36.0, "habilidad_requerida": "PostgreSQL"},
            {"titulo": "Capacitación de usuarios", "horas_sugeridas": 20.0, "habilidad_requerida": "Capacitación de usuarios"},
        ],
    },
    "Desarrollo de portal": {
        "descripcion": "Portal web conectado al ERP del cliente",
        "duracion_estimada_semanas": 12,
        "tareas_base": [
            {"titulo": "Diseño de pantallas", "horas_sugeridas": 20.0, "habilidad_requerida": "Desarrollo web"},
            {"titulo": "Desarrollo del portal", "horas_sugeridas": 60.0, "habilidad_requerida": "Desarrollo web"},
            {"titulo": "Conexión con el ERP", "horas_sugeridas": 30.0, "habilidad_requerida": "Python"},
            {"titulo": "Pruebas", "horas_sugeridas": 20.0, "habilidad_requerida": "Pruebas de software"},
        ],
    },
    "Migración de datos": {
        "descripcion": "Migración de la información contable del sistema anterior a Odoo",
        "duracion_estimada_semanas": 8,
        "tareas_base": [
            {"titulo": "Extracción de datos", "horas_sugeridas": 16.0, "habilidad_requerida": "PostgreSQL"},
            {"titulo": "Limpieza y validación", "horas_sugeridas": 24.0, "habilidad_requerida": "Odoo Contabilidad"},
            {"titulo": "Carga y conciliación", "horas_sugeridas": 20.0, "habilidad_requerida": "Odoo Contabilidad"},
        ],
    },
    "Soporte": {
        "descripcion": "Soporte mensual del ERP con bolsa de horas",
        "duracion_estimada_semanas": 52,
        "tareas_base": [
            {"titulo": "Atención de tickets", "horas_sugeridas": 10.0, "habilidad_requerida": "Odoo Contabilidad"},
            {"titulo": "Actualizaciones", "horas_sugeridas": 8.0, "habilidad_requerida": "Infraestructura en la nube"},
        ],
    },
}

PROYECTOS = [
    # codigo, nombre, cliente, tipo, lider, inicio, fin, horas_presupuestadas, activo, tarifa, facturable, folios
    ("PRJ-2026-001", "Implementación ERP Ferretero Jalisco", "CLI-01", "Implementación de ERP", "EMP-002", "2026-08-03", "2026-12-18", 620.0, True, 950.0, True, (121, 150)),
    ("PRJ-2026-002", "Portal de Clientes Ferretero Jalisco", "CLI-01", "Desarrollo de portal", "EMP-005", "2026-10-05", "2027-01-29", 420.0, True, 900.0, True, (151, 166)),
    ("PRJ-2026-003", "Implementación ERP Textiles de Occidente", "CLI-03", "Implementación de ERP", "EMP-020", "2026-09-07", "2027-02-26", 700.0, True, 950.0, True, (167, 188)),
    ("PRJ-2026-004", "Migración Contable Dulces Tapatíos", "CLI-02", "Migración de datos", "EMP-002", "2026-10-12", "2026-12-11", 260.0, True, 850.0, True, (189, 200)),
    ("PRJ-2026-005", "Soporte Anual Clínica San Javier", "CLI-04", "Soporte", "EMP-004", "2026-01-12", "2026-12-31", 300.0, True, 800.0, True, (111, 120)),
    ("PRJ-2026-006", "Tienda en Línea Constructora Altamira", "CLI-05", "Desarrollo de portal", "EMP-005", "2026-04-06", "2026-08-28", 380.0, False, 900.0, True, (101, 110)),
]
PRY = {p[0]: p for p in PROYECTOS}

# ---------------- Tareas ----------------
TITULOS = {
    "Implementación de ERP": [
        ("Levantamiento de procesos de ventas", "Entrevistas con el área de ventas para documentar cómo cotizan y facturan", ["levantamiento"], ["HAB-09"]),
        ("Levantamiento de procesos de almacén", "Documentar entradas, salidas y traspasos entre sucursales", ["levantamiento"], ["HAB-02"]),
        ("Configurar plan de cuentas", "Cargar el catálogo de cuentas contables del cliente en Odoo", ["contabilidad"], ["HAB-01"]),
        ("Configurar impuestos", "Configurar IVA, retenciones e IEPS según el régimen del cliente", ["contabilidad"], ["HAB-01"]),
        ("Configurar diarios contables", "Diarios de ventas, compras, bancos y caja", ["contabilidad"], ["HAB-01"]),
        ("Configurar almacenes y ubicaciones", "Dar de alta las sucursales como almacenes con sus ubicaciones", ["inventario"], ["HAB-02"]),
        ("Migrar catálogo de productos", "Importar productos, unidades de medida y códigos de barras", ["migración", "inventario"], ["HAB-02", "HAB-05"]),
        ("Migrar clientes y proveedores", "Importar el padrón de clientes y proveedores con su RFC", ["migración"], ["HAB-05"]),
        ("Migrar saldos iniciales", "Cargar los saldos contables al cierre del mes anterior", ["migración", "contabilidad"], ["HAB-01", "HAB-05"]),
        ("Configurar listas de precios", "Precios de mayoreo, menudeo y por sucursal", ["ventas"], ["HAB-02"]),
        ("Configurar facturación electrónica", "Cargar el certificado de sello digital y configurar el timbrado de facturas CFDI 4.0", ["facturación"], ["HAB-01", "HAB-03"]),
        ("Pruebas de timbrado de facturas", "Timbrar facturas de prueba con el proveedor de certificación y revisar el XML", ["facturación", "pruebas"], ["HAB-03", "HAB-07"]),
        ("Complemento de pago", "Configurar el complemento de recepción de pagos para facturas a crédito", ["facturación"], ["HAB-03"]),
        ("Notas de crédito", "Configurar la emisión de notas de crédito relacionadas a una factura", ["facturación"], ["HAB-03"]),
        ("Cancelación de facturas", "Probar la cancelación de facturas con motivo y folio de sustitución", ["facturación", "pruebas"], ["HAB-03"]),
        ("Reporte de ventas por sucursal", "Reporte de ventas diarias por sucursal y vendedor", ["reportes"], ["HAB-04"]),
        ("Integración con terminal bancaria", "Conectar los cobros con tarjeta al punto de venta", ["desarrollo"], ["HAB-04", "HAB-06"]),
        ("Configurar punto de venta", "Cajas, métodos de pago y tickets del punto de venta", ["ventas"], ["HAB-02"]),
        ("Conciliación bancaria", "Importar estados de cuenta y conciliar contra los pagos", ["contabilidad"], ["HAB-01"]),
        ("Pruebas integrales", "Probar el flujo completo de compra, venta, inventario y factura", ["pruebas"], ["HAB-07"]),
        ("Capacitación usuarios de ventas", "Sesiones de capacitación para vendedores y cajeros", ["capacitación"], ["HAB-10"]),
        ("Capacitación usuarios de contabilidad", "Capacitación del cierre mensual y la contabilidad electrónica", ["capacitación"], ["HAB-10", "HAB-01"]),
        ("Servidor de producción", "Preparar el servidor de producción y los respaldos", ["infraestructura"], ["HAB-08"]),
        ("Arranque en producción", "Puesta en marcha con acompañamiento en sitio", ["arranque"], ["HAB-09"]),
    ],
    "Desarrollo de portal": [
        ("Diseño de pantallas del portal", "Pantallas de inicio, pedidos, facturas y estado de cuenta", ["diseño"], ["HAB-06"]),
        ("Inicio de sesión de clientes", "Acceso de clientes con su correo y contraseña", ["desarrollo"], ["HAB-06", "HAB-04"]),
        ("Consulta de pedidos", "El cliente ve sus pedidos y en qué etapa van", ["desarrollo"], ["HAB-06"]),
        ("Descarga de facturas", "Descargar el PDF y el XML de cada factura timbrada", ["desarrollo", "facturación"], ["HAB-06", "HAB-03"]),
        ("Estado de cuenta", "Saldo pendiente y facturas vencidas del cliente", ["desarrollo"], ["HAB-04"]),
        ("Conexión con el ERP", "Leer pedidos y facturas desde Odoo por API", ["integración"], ["HAB-04", "HAB-05"]),
        ("Pruebas del portal", "Pruebas en celular y computadora", ["pruebas"], ["HAB-07"]),
        ("Publicación del portal", "Dominio, certificado y servidor", ["infraestructura"], ["HAB-08"]),
    ],
    "Migración de datos": [
        ("Extracción del sistema anterior", "Respaldar y extraer pólizas y catálogos del sistema anterior", ["migración"], ["HAB-05"]),
        ("Mapeo de cuentas contables", "Relacionar las cuentas anteriores con el nuevo plan de cuentas", ["contabilidad"], ["HAB-01"]),
        ("Limpieza de clientes duplicados", "Unir clientes repetidos y corregir RFC", ["migración"], ["HAB-05"]),
        ("Carga de pólizas históricas", "Cargar las pólizas de los últimos dos años", ["migración", "contabilidad"], ["HAB-01", "HAB-05"]),
        ("Conciliación de saldos", "Comparar balanzas del sistema anterior contra Odoo", ["contabilidad"], ["HAB-01"]),
        ("Validación con el contador", "Revisión de los saldos con el contador del cliente", ["contabilidad"], ["HAB-01"]),
    ],
    "Soporte": [
        ("Ticket de error en factura", "El cliente reporta una factura que no timbra", ["soporte", "facturación"], ["HAB-03"]),
        ("Actualización de versión", "Actualizar Odoo a la versión más reciente", ["infraestructura"], ["HAB-08"]),
        ("Ajuste a reporte de cobranza", "Agregar columnas al reporte de cobranza", ["soporte"], ["HAB-04"]),
        ("Alta de usuarios nuevos", "Dar de alta usuarios y permisos de recepción", ["soporte"], ["HAB-01"]),
        ("Revisión de respaldos", "Comprobar que los respaldos diarios se puedan restaurar", ["infraestructura"], ["HAB-08"]),
    ],
}

EQUIPO_PROYECTO = {
    "PRJ-2026-001": ["EMP-003", "EMP-004", "EMP-006", "EMP-007", "EMP-011", "EMP-015", "EMP-017"],
    "PRJ-2026-002": ["EMP-005", "EMP-006", "EMP-012", "EMP-013", "EMP-016"],
    "PRJ-2026-003": ["EMP-003", "EMP-008", "EMP-009", "EMP-014", "EMP-018", "EMP-019"],
    "PRJ-2026-004": ["EMP-004", "EMP-010", "EMP-013"],
    "PRJ-2026-005": ["EMP-004", "EMP-009", "EMP-017", "EMP-012"],
    "PRJ-2026-006": ["EMP-005", "EMP-011", "EMP-014", "EMP-016"],
}


def candidatos(codigo, habs):
    """Empleados del proyecto que tienen alguna de las habilidades de la tarea."""
    gente = [e for e in EQUIPO_PROYECTO[codigo] if set(EMP[e][7]) & set(habs)]
    return gente or EQUIPO_PROYECTO[codigo]


tareas = []
for codigo, nombre_p, cli, tipo, lider, inicio, fin, horas_p, activo, tarifa, fact, (f1, f2) in PROYECTOS:
    plantilla = TITULOS[tipo]
    inicio_d = datetime.date.fromisoformat(inicio)
    fin_d = datetime.date.fromisoformat(fin)
    total = f2 - f1 + 1
    for n in range(total):
        folio = f"T-{f1 + n:04d}"
        titulo, descripcion, etiquetas, habs = plantilla[n % len(plantilla)]
        if n >= len(plantilla):
            titulo = f"{titulo} (segunda fase)"
        avance = n / total
        creacion = inicio_d + datetime.timedelta(days=int(avance * (fin_d - inicio_d).days * 0.7))
        limite = creacion + datetime.timedelta(days=random.randint(10, 35))
        if not activo:
            etapa = "Terminada"
        elif limite < HOY - datetime.timedelta(days=12):
            etapa = random.choices(ETAPAS, [1, 2, 2, 14])[0]
        elif limite < HOY + datetime.timedelta(days=10):
            etapa = random.choices(ETAPAS, [2, 5, 3, 3])[0]
        else:
            etapa = random.choices(ETAPAS, [6, 3, 1, 0])[0]
        if creacion > HOY:
            creacion = HOY - datetime.timedelta(days=random.randint(1, 10))
            etapa = "Por hacer"
        gente = candidatos(codigo, habs)
        asignados = random.sample(gente, min(len(gente), random.choice([1, 1, 2])))
        estimadas = float(random.choice([6, 8, 10, 12, 16, 20, 24, 30]))
        tareas.append({
            "folio": folio,
            "titulo": titulo,
            "descripcion": descripcion,
            "proyecto": codigo,
            "etapa": etapa,
            "prioridad": random.choice([1, 2, 2, 3]),
            "etiquetas": list(etiquetas),
            "asignados": asignados,
            "habilidades": {h: random.randint(1, 3) for h in habs},
            "fecha_creacion": creacion.isoformat(),
            "fecha_limite": limite.isoformat(),
            "horas_estimadas": estimadas,
            "dependencias": [],
            "subtareas": [],
        })
TAREA = {t["folio"]: t for t in tareas}


def ajustar(folio, **campos):
    TAREA[folio].update(campos)


# Tareas fijas que usan las consultas de ejemplo (T-0142 y su cadena de dependencias)
ajustar("T-0125", etapa="Terminada", fecha_limite="2026-09-18")
ajustar("T-0131", etapa="Terminada", fecha_limite="2026-10-09", dependencias=["T-0125"])
ajustar("T-0138", titulo="Configurar complemento de pago", etapa="Terminada", fecha_limite="2026-10-30", dependencias=["T-0131"],
        descripcion="Configurar el complemento de recepción de pagos para las facturas a crédito", etiquetas=["facturación"])
ajustar("T-0139", titulo="Cargar certificado de sello digital", etapa="En revisión", fecha_limite="2026-11-13", dependencias=["T-0131"],
        asignados=["EMP-004"], descripcion="Cargar el certificado de sello digital del cliente y probar la conexión con el proveedor de certificación",
        etiquetas=["facturación"])
ajustar("T-0142", titulo="Pruebas de timbrado de facturas a crédito", etapa="En progreso", prioridad=3,
        fecha_creacion="2026-10-26", fecha_limite="2026-12-04", horas_estimadas=24.0,
        descripcion="Timbrar facturas a crédito con complemento de pago y revisar el XML que regresa el proveedor de certificación",
        etiquetas=["facturación", "pruebas"], dependencias=["T-0138", "T-0139"], asignados=["EMP-003"],
        habilidades={"HAB-01": 3, "HAB-03": 2})
ajustar("T-0145", titulo="Reporte de cobranza de facturas a crédito", etapa="Por hacer", fecha_limite="2026-12-11", dependencias=["T-0142"],
        asignados=["EMP-006", "EMP-003"], descripcion="Reporte de facturas a crédito pendientes de pago por cliente y por sucursal",
        etiquetas=["reportes", "facturación"])
ajustar("T-0147", titulo="Capacitación de facturación a crédito", etapa="Por hacer", fecha_limite="2026-12-15", dependencias=["T-0142"],
        asignados=["EMP-015"], descripcion="Capacitar a cajeros y cobranza en la emisión de facturas a crédito", etiquetas=["capacitación"])
ajustar("T-0150", titulo="Arranque de facturación a crédito en sucursales", etapa="Por hacer", fecha_limite="2026-12-18",
        dependencias=["T-0145"], asignados=["EMP-007"], descripcion="Activar la facturación a crédito en las sucursales con acompañamiento",
        etiquetas=["arranque"])
# El portal del mismo cliente espera tareas del ERP (requerimiento 8 de Dgraph)
ajustar("T-0154", etapa="Por hacer", fecha_limite="2026-12-14", dependencias=["T-0145"])
ajustar("T-0156", etapa="Por hacer", fecha_limite="2026-12-18", dependencias=["T-0142"])
# Ana tiene otra tarea que vence pronto en otro proyecto (requerimiento 6 de Dgraph)
ajustar("T-0170", etapa="En progreso", fecha_limite="2026-12-15", asignados=["EMP-003"])
# Más tareas en progreso en el ERP Ferretero para que el tablero tenga varias
ajustar("T-0136", etapa="En progreso", fecha_limite="2026-11-25", asignados=["EMP-006"])
ajustar("T-0144", etapa="En progreso", fecha_limite="2026-12-09")
ajustar("T-0149", etapa="En progreso", fecha_limite="2026-12-16")

# Dependencias dentro de cada proyecto: algunas tareas esperan a la anterior
for t in tareas:
    numero = int(t["folio"][2:])
    if not t["dependencias"] and random.random() < 0.3 and f"T-{numero - 1:04d}" in TAREA and TAREA[f"T-{numero - 1:04d}"]["proyecto"] == t["proyecto"]:
        t["dependencias"] = [f"T-{numero - 1:04d}"]
    t["cerrada"] = t["etapa"] == "Terminada"
    t["subtareas"] = [{"titulo": s, "completada": t["cerrada"] or random.random() < 0.4}
                      for s in random.sample(["Revisar con el cliente", "Documentar", "Probar", "Ajustar", "Validar con el líder"], random.randint(0, 3))]

# ---------------- Horas registradas ----------------
DESCRIPCIONES = ["Configuración en Odoo", "Reunión con el cliente", "Pruebas", "Documentación", "Corrección de errores",
                 "Revisión con el equipo", "Capacitación", "Desarrollo", "Análisis"]
FRACCION = {"Terminada": (0.85, 1.25), "En revisión": (0.75, 1.0), "En progreso": (0.3, 0.75), "Por hacer": (0.0, 0.0)}
horas = []
for t in tareas:
    codigo = t["proyecto"]
    p = PRY[codigo]
    baja, alta = FRACCION[t["etapa"]]
    if codigo == "PRJ-2026-001" and t["etapa"] != "Por hacer":
        baja, alta = baja + 0.05, alta + 0.1
    objetivo = round(t["horas_estimadas"] * random.uniform(baja, alta))
    inicio_t = datetime.date.fromisoformat(t["fecha_creacion"])
    fin_t = min(datetime.date.fromisoformat(t["fecha_limite"]), HOY)
    dias = dias_habiles(inicio_t, max(fin_t, inicio_t + datetime.timedelta(days=3)))
    dias = [d for d in dias if d <= HOY] or [inicio_t]
    registradas = 0
    while registradas < objetivo:
        h = float(min(random.choice([1, 2, 2, 3, 4]), objetivo - registradas))
        dia = random.choice(dias)
        emp = random.choice(t["asignados"])
        facturable = p[10] and random.random() < 0.9
        horas.append([EMP[emp][2], EMP[emp][1], dia.isoformat(), codigo, p[1], t["folio"], t["titulo"], h,
                      random.choice(DESCRIPCIONES), facturable, p[9]])
        registradas += h
    t["horas_registradas"] = float(registradas)
    if t["cerrada"]:
        t["fecha_cierre"] = (max(dias) if dias else inicio_t).isoformat()

# ---------------- Cambios de las tareas ----------------
cambios = []
for t in tareas:
    creacion = datetime.datetime.fromisoformat(t["fecha_creacion"]) + datetime.timedelta(hours=9)
    ultimo = datetime.datetime.combine(min(datetime.date.fromisoformat(t.get("fecha_cierre", HOY.isoformat())), HOY), datetime.time(18))
    recorrido = ETAPAS[:ETAPAS.index(t["etapa"]) + 1]
    momentos = sorted(creacion + (ultimo - creacion) * random.random() for _ in range(len(recorrido) - 1))
    for (antes, despues), cuando in zip(zip(recorrido, recorrido[1:]), momentos):
        cuando = cuando.replace(hour=random.randint(9, 18), minute=random.choice([0, 10, 25, 40, 55]), second=0, microsecond=0)
        cambios.append([t["folio"], t["proyecto"], PRY[t["proyecto"]][1], cuando.isoformat(), "etapa", antes, despues,
                        EMP[random.choice(t["asignados"])][1]])
    if random.random() < 0.4:
        cuando = creacion + (ultimo - creacion) * random.random()
        nueva = (datetime.date.fromisoformat(t["fecha_limite"]) - datetime.timedelta(days=random.choice([5, 7, 10]))).isoformat()
        cambios.append([t["folio"], t["proyecto"], PRY[t["proyecto"]][1], cuando.isoformat(timespec="minutes"), "fecha_limite", nueva, t["fecha_limite"],
                        EMP[PRY[t["proyecto"]][4]][1]])
    if random.random() < 0.3:
        cuando = creacion + (ultimo - creacion) * random.random()
        cambios.append([t["folio"], t["proyecto"], PRY[t["proyecto"]][1], cuando.isoformat(timespec="minutes"), "prioridad", "2", str(t["prioridad"]),
                        EMP[PRY[t["proyecto"]][4]][1]])

# La tarea T-0142 tiene su historia completa para el requerimiento 1 de Cassandra
cambios = [c for c in cambios if c[0] != "T-0142"]
cambios += [
    ["T-0142", "PRJ-2026-001", "Implementación ERP Ferretero Jalisco", "2026-10-26T10:15", "responsable", "Sin asignar", "Marta Ruiz", "Carlos Mendoza"],
    ["T-0142", "PRJ-2026-001", "Implementación ERP Ferretero Jalisco", "2026-10-29T16:40", "responsable", "Marta Ruiz", "Ana López", "Carlos Mendoza"],
    ["T-0142", "PRJ-2026-001", "Implementación ERP Ferretero Jalisco", "2026-11-03T09:05", "etapa", "Por hacer", "En progreso", "Ana López"],
    ["T-0142", "PRJ-2026-001", "Implementación ERP Ferretero Jalisco", "2026-11-12T12:30", "prioridad", "2", "3", "Carlos Mendoza"],
    ["T-0142", "PRJ-2026-001", "Implementación ERP Ferretero Jalisco", "2026-11-12T12:35", "fecha_limite", "2026-11-27", "2026-12-04", "Carlos Mendoza"],
]
# T-0139 y T-0144 cambiaron de etapa el 12 de noviembre (día de ejemplo del requerimiento 5 de Cassandra)
for folio, hora in [("T-0139", "2026-11-12T09:20"), ("T-0144", "2026-11-12T16:45")]:
    ultimo_cambio = [c for c in cambios if c[0] == folio and c[4] == "etapa"][-1]
    ultimo_cambio[3] = hora

# ---------------- Actividad de los proyectos ----------------
COMENTARIOS = ["El cliente pidió revisar el formato", "Quedó lista para revisión", "Se agendó sesión con el cliente",
               "Falta información del cliente", "Se corrigió el error reportado", "Se subió la evidencia de pruebas"]
actividad = []
for t in tareas:
    hora = datetime.datetime.fromisoformat(t["fecha_creacion"]).replace(hour=random.randint(8, 11), minute=random.randint(0, 59))
    actividad.append([PRY[t["proyecto"]][1], hora.isoformat(), t["folio"], "Tarea creada", t["titulo"],
                      EMP[PRY[t["proyecto"]][4]][1], "", "Por hacer", "Se creó la tarea"])
for c in cambios:
    if c[4] == "etapa":
        tipo = "Entrega" if c[6] == "Terminada" else "Cambio de etapa"
        actividad.append([c[2], c[3], c[0], tipo, TAREA[c[0]]["titulo"], c[7], c[5], c[6], f"Pasó de {c[5]} a {c[6]}"])
for t in tareas:
    for _ in range(random.randint(0, 2)):
        dia = datetime.date.fromisoformat(t["fecha_creacion"]) + datetime.timedelta(days=random.randint(0, 20))
        if dia > HOY:
            continue
        hora = datetime.datetime.combine(dia, datetime.time(random.randint(9, 18), random.randint(0, 59)))
        actividad.append([PRY[t["proyecto"]][1], hora.isoformat(), t["folio"], "Comentario", t["titulo"],
                          EMP[random.choice(t["asignados"])][1], "", "", random.choice(COMENTARIOS)])
# Un día con varios movimientos en el ERP Ferretero, para la consulta de actividad de un día
for folio, hora, tipo, antes, despues, quien, detalle in [
    ("T-0142", "10:05", "Comentario", "", "", "Ana López", "El proveedor de certificación regresó error en el complemento de pago"),
    ("T-0142", "12:30", "Cambio de prioridad", "", "", "Carlos Mendoza", "Prioridad de 2 a 3"),
    ("T-0136", "13:15", "Comentario", "", "", "Luis Ríos", "Se subió la evidencia de pruebas"),
]:
    actividad.append(["Implementación ERP Ferretero Jalisco", f"2026-11-12T{hora}", folio, tipo, TAREA[folio]["titulo"], quien, antes, despues, detalle])

# Un evento por proyecto, momento y tarea (es la llave de la tabla de actividad en Cassandra)
vistos = set()
sin_repetir = []
for a in actividad:
    if (a[0], a[1], a[2]) not in vistos:
        vistos.add((a[0], a[1], a[2]))
        sin_repetir.append(a)
actividad = sin_repetir

# ---------------- Reportes semanales ----------------
ESTADOS = ["A tiempo", "En riesgo", "Retrasado"]
reportes = []
for codigo, nombre_p, cli, tipo, lider, inicio, fin, *_ in PROYECTOS:
    viernes = datetime.date.fromisoformat(inicio)
    while viernes.weekday() != 4:
        viernes += datetime.timedelta(days=1)
    fin_d = min(datetime.date.fromisoformat(fin), HOY)
    total = max(1, (datetime.date.fromisoformat(fin) - datetime.date.fromisoformat(inicio)).days)
    avance = 0
    while viernes <= fin_d:
        avance = max(avance, min(100, int((viernes - datetime.date.fromisoformat(inicio)).days / total * 100 + random.randint(-6, 4))))
        estado = random.choices(ESTADOS, [6, 2, 1])[0]
        comentario = {"A tiempo": "Avance según el plan", "En riesgo": "El cliente no ha entregado información",
                      "Retrasado": "Se recorrieron fechas por cambios del cliente"}[estado]
        reportes.append([nombre_p, viernes.isoformat(), estado, max(avance, 0), comentario, EMP[lider][1]])
        viernes += datetime.timedelta(days=7)

# ---------------- Hitos ----------------
hitos = []
HITOS = ["Arranque del proyecto", "Diseño aprobado", "Configuración terminada", "Pruebas con el cliente", "Salida a producción"]
for codigo, nombre_p, cli, tipo, lider, inicio, fin, horas_p, activo, tarifa, *_ in PROYECTOS:
    ini = datetime.date.fromisoformat(inicio)
    dur = (datetime.date.fromisoformat(fin) - ini).days
    for i, hito in enumerate(HITOS):
        planeada = ini + datetime.timedelta(days=int(dur * i / (len(HITOS) - 1)))
        alcanzado = planeada + datetime.timedelta(days=random.randint(-3, 9))
        if alcanzado <= HOY:
            hitos.append([nombre_p, alcanzado.isoformat(), hito, planeada.isoformat(), round(horas_p * tarifa / len(HITOS), 2)])

# ---------------- Guardar ----------------
guardar_csv("habilidades.csv", ["habilidad_id", "nombre", "categoria"], HABILIDADES)
guardar_csv("equipos.csv", ["equipo_id", "nombre", "area"], EQUIPOS)
guardar_csv("empleados.csv", ["empleado_id", "nombre", "correo", "puesto", "fecha_ingreso", "equipo_id", "jefe_id"],
            [e[:7] for e in empleados])
guardar_csv("empleado_habilidad.csv", ["empleado_id", "habilidad_id", "nivel"],
            [[e[0], h, n] for e in empleados for h, n in e[7].items()])
guardar_csv("clientes.csv", ["cliente_id", "nombre", "industria", "latitud", "longitud", "rfc", "contacto", "correo_contacto", "telefono"], clientes)
guardar_csv("horas.csv", ["correo_empleado", "empleado", "fecha", "codigo_proyecto", "proyecto", "folio", "tarea", "horas",
                          "descripcion", "facturable", "tarifa_hora"], horas)
guardar_csv("cambios.csv", ["folio", "codigo_proyecto", "proyecto", "fecha_cambio", "campo_modificado", "valor_anterior", "valor_nuevo", "empleado"], cambios)
guardar_csv("actividad.csv", ["proyecto", "fecha_hora", "folio", "tipo_evento", "tarea", "empleado", "etapa_anterior", "etapa_nueva", "detalle"], actividad)
guardar_csv("reportes.csv", ["proyecto", "fecha_reporte", "estado", "porcentaje_avance", "comentario", "autor"], reportes)
guardar_csv("hitos.csv", ["proyecto", "fecha_alcanzado", "hito", "fecha_planeada", "monto_a_facturar"], hitos)

proyectos_json = []
for codigo, nombre_p, cli, tipo, lider, inicio, fin, horas_p, activo, tarifa, fact, _ in PROYECTOS:
    c = CLI[cli]
    proyectos_json.append({
        "codigo": codigo, "nombre": nombre_p, "tipo_servicio": tipo,
        "cliente": {"cliente_id": cli, "nombre": c[1], "rfc": c[5], "contacto": {"nombre": c[6], "correo": c[7], "telefono": c[8]}},
        "lider": {"empleado_id": lider, "nombre": EMP[lider][1]},
        "fecha_inicio": inicio, "fecha_fin": fin, "horas_presupuestadas": horas_p, "activo": activo,
        "etapas": ETAPAS,
        "configuracion": {"facturable": fact, "tarifa_hora": tarifa, "privacidad": "Equipo del proyecto"},
        "plantilla": PLANTILLAS[tipo],
        "equipo": EQUIPO_PROYECTO[codigo],
    })
guardar_json("proyectos.json", proyectos_json)
guardar_json("tareas.json", tareas)
