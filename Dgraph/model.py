#!/usr/bin/env python3
# Modelo de Dgraph: esquema, carga de datos en RDF y los requerimientos 1 a 8.
import csv
import json
import logging
import os

import pydgraph

# Set logger
log = logging.getLogger()

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')

SCHEMA = """
folio: string @index(hash) .
correo: string @index(hash) .
nombre: string @index(term) .
ubicacion: geo @index(geo) .
estado: string @index(hash) .
fecha_limite: datetime @index(day) .

puesto: string .
fecha_ingreso: datetime .
area: string .
titulo: string .
prioridad: int .
horas_estimadas: float .
codigo: string .
fecha_inicio: datetime .
industria: string .
categoria: string .

REPORTA_A: uid .
MIEMBRO_DE: uid @reverse .
ASIGNADO_A: [uid] @reverse .
DEPENDE_DE: [uid] @reverse .
PERTENECE_A: uid @reverse .
RESPONSABLE_DE: [uid] .
TRABAJA_EN: [uid] .
TIENE_HABILIDAD: [uid] @reverse .
REQUIERE: [uid] .
PARA_CLIENTE: uid @reverse .

type Empleado {
  nombre
  correo
  puesto
  fecha_ingreso
  REPORTA_A
  MIEMBRO_DE
  ASIGNADO_A
  RESPONSABLE_DE
  TIENE_HABILIDAD
}

type Equipo {
  nombre
  area
  TRABAJA_EN
}

type Tarea {
  folio
  titulo
  estado
  prioridad
  fecha_limite
  horas_estimadas
  DEPENDE_DE
  PERTENECE_A
  REQUIERE
}

type Proyecto {
  codigo
  nombre
  estado
  fecha_inicio
  PARA_CLIENTE
}

type Cliente {
  nombre
  industria
  ubicacion
}

type Habilidad {
  nombre
  categoria
}
"""


def create_schema(client):
    log.info("Applying Dgraph schema")
    client.alter(pydgraph.Operation(schema=SCHEMA))


def delete_all(client):
    log.info("Dropping all Dgraph data")
    client.alter(pydgraph.Operation(drop_all=True))


def count_nodes(client):
    query = """{
        empleados(func: type(Empleado)) { total: count(uid) }
        tareas(func: type(Tarea)) { total: count(uid) }
        proyectos(func: type(Proyecto)) { total: count(uid) }
        clientes(func: type(Cliente)) { total: count(uid) }
    }"""
    res = client.txn(read_only=True).query(query)
    data = json.loads(res.json)
    return {tipo: data[tipo][0]["total"] for tipo in data}


def read_csv(nombre):
    with open(os.path.join(DATA_DIR, nombre), encoding='utf-8') as f:
        return list(csv.DictReader(f))


def nodo(identificador):
    """Nombre del blank node, por ejemplo EMP-003 -> _:emp003"""
    return "_:" + identificador.lower().replace("-", "")


def texto(valor):
    return json.dumps(valor, ensure_ascii=False)

# Lee los archivos de data/, los convierte en nodos y relaciones (RDF) y los carga en Dgraph
def load_data(client):
    log.info("Loading data into Dgraph")
    empleados = read_csv('empleados.csv')
    with open(os.path.join(DATA_DIR, 'proyectos.json'), encoding='utf-8') as f:
        proyectos = json.load(f)
    with open(os.path.join(DATA_DIR, 'tareas.json'), encoding='utf-8') as f:
        tareas = json.load(f)
    puesto_de = {e['empleado_id']: e['puesto'] for e in empleados}

    rdf = []
    for h in read_csv('habilidades.csv'):
        n = nodo(h['habilidad_id'])
        rdf += [f'{n} <dgraph.type> "Habilidad" .', f'{n} <nombre> {texto(h["nombre"])} .', f'{n} <categoria> {texto(h["categoria"])} .']

    for e in read_csv('equipos.csv'):
        n = nodo(e['equipo_id'])
        rdf += [f'{n} <dgraph.type> "Equipo" .', f'{n} <nombre> {texto(e["nombre"])} .', f'{n} <area> {texto(e["area"])} .']

    for c in read_csv('clientes.csv'):
        n = nodo(c['cliente_id'])
        punto = json.dumps({"type": "Point", "coordinates": [float(c['longitud']), float(c['latitud'])]})
        rdf += [f'{n} <dgraph.type> "Cliente" .', f'{n} <nombre> {texto(c["nombre"])} .',
                f'{n} <industria> {texto(c["industria"])} .', f'{n} <ubicacion> {texto(punto)}^^<geo:geojson> .']

    for e in empleados:
        n = nodo(e['empleado_id'])
        rol = "Líder" if any(p in e['puesto'] for p in ["Director", "Gerente", "Líder"]) else "Integrante"
        rdf += [f'{n} <dgraph.type> "Empleado" .', f'{n} <nombre> {texto(e["nombre"])} .', f'{n} <correo> {texto(e["correo"])} .',
                f'{n} <puesto> {texto(e["puesto"])} .', f'{n} <fecha_ingreso> "{e["fecha_ingreso"]}" .',
                f'{n} <MIEMBRO_DE> {nodo(e["equipo_id"])} (rol={texto(rol)}, desde="{e["fecha_ingreso"]}") .']
        if e['jefe_id']:
            rdf.append(f'{n} <REPORTA_A> {nodo(e["jefe_id"])} .')

    for r in read_csv('empleado_habilidad.csv'):
        rdf.append(f'{nodo(r["empleado_id"])} <TIENE_HABILIDAD> {nodo(r["habilidad_id"])} (nivel={r["nivel"]}) .')

    equipo_de = {e['empleado_id']: e['equipo_id'] for e in empleados}
    for p in proyectos:
        n = nodo(p['codigo'])
        estado = "Activo" if p['activo'] else "Terminado"
        rdf += [f'{n} <dgraph.type> "Proyecto" .', f'{n} <codigo> {texto(p["codigo"])} .', f'{n} <nombre> {texto(p["nombre"])} .',
                f'{n} <estado> "{estado}" .', f'{n} <fecha_inicio> "{p["fecha_inicio"]}" .',
                f'{n} <PARA_CLIENTE> {nodo(p["cliente"]["cliente_id"])} .',
                f'{nodo(p["lider"]["empleado_id"])} <RESPONSABLE_DE> {n} .']
        # Los equipos de la gente del proyecto trabajan en él
        for equipo in sorted({equipo_de[e] for e in p['equipo']}):
            rdf.append(f'{nodo(equipo)} <TRABAJA_EN> {n} (desde="{p["fecha_inicio"]}") .')

    for t in tareas:
        n = nodo(t['folio'])
        rdf += [f'{n} <dgraph.type> "Tarea" .', f'{n} <folio> {texto(t["folio"])} .', f'{n} <titulo> {texto(t["titulo"])} .',
                f'{n} <estado> {texto(t["etapa"])} .', f'{n} <prioridad> "{t["prioridad"]}" .',
                f'{n} <fecha_limite> "{t["fecha_limite"]}" .', f'{n} <horas_estimadas> "{t["horas_estimadas"]}" .',
                f'{n} <PERTENECE_A> {nodo(t["proyecto"])} .']
        for d in t['dependencias']:
            rdf.append(f'{n} <DEPENDE_DE> {nodo(d)} .')
        for h, nivel in t['habilidades'].items():
            rdf.append(f'{n} <REQUIERE> {nodo(h)} (nivel_minimo={nivel}) .')
        for e in t['asignados']:
            horas = round(t['horas_estimadas'] / len(t['asignados']), 1)
            rdf.append(f'{nodo(e)} <ASIGNADO_A> {n} (horas_asignadas={horas}) .')

    txn = client.txn()
    try:
        txn.mutate(set_nquads="\n".join(rdf))
        txn.commit()
        print(f"Dgraph: {len(rdf)} tripletas cargadas")
    finally:
        txn.discard()


def run_query(client, query, variables=None):
    txn = client.txn(read_only=True)
    try:
        res = txn.query(query, variables=variables)
        return json.loads(res.json)
    finally:
        txn.discard()


def nombres(personas):
    return ", ".join(p["nombre"] for p in personas) if personas else "sin asignar"


def print_arbol(tareas, relacion, nivel=1):
    for t in tareas:
        print(f"{'   ' * nivel}{t['folio']}  {t['titulo']}  ({t['estado']}, vence {t['fecha_limite'][:10]})  asignados: {nombres(t.get('~ASIGNADO_A'))}")
        print_arbol(t.get(relacion, []), relacion, nivel + 1)


# R1: Dependencias de una tarea en los dos sentidos
def get_dependencias(client, folio):
    query = """query r1($folio: string) {
        antes(func: eq(folio, $folio)) @recurse(depth: 5) {
            folio
            titulo
            estado
            fecha_limite
            DEPENDE_DE
            ~ASIGNADO_A
            nombre
        }
        afectadas(func: eq(folio, $folio)) @recurse(depth: 5) {
            folio
            titulo
            estado
            fecha_limite
            ~DEPENDE_DE @filter(NOT eq(estado, "Terminada"))
            ~ASIGNADO_A
            nombre
        }
    }"""
    data = run_query(client, query, {"$folio": folio})

    print(f"\n=== Dependencias de la tarea {folio} ===")
    if not data["antes"]:
        print("No existe esa tarea")
        return
    print("Tiene que terminarse antes:")
    print_arbol(data["antes"][0].get("DEPENDE_DE", []), "DEPENDE_DE")
    print("Tareas que se afectan si se retrasa:")
    print_arbol(data["afectadas"][0].get("~DEPENDE_DE", []), "~DEPENDE_DE")


# R2: Candidatos para una tarea según sus habilidades
def get_candidatos(client, folio):
    query = """query r2($folio: string) {
        tarea(func: eq(folio, $folio)) {
            folio
            titulo
            REQUIERE @facets {
                nombre
                ~TIENE_HABILIDAD @facets {
                    nombre
                    puesto
                    tareas_abiertas: count(ASIGNADO_A @filter(NOT eq(estado, "Terminada")))
                }
            }
        }
    }"""
    data = run_query(client, query, {"$folio": folio})

    print(f"\n=== Candidatos para la tarea {folio} ===")
    if not data["tarea"]:
        print("No existe esa tarea")
        return
    habilidades = data["tarea"][0]["REQUIERE"]
    # Se queda cada empleado que tiene la habilidad con un nivel igual o mayor al mínimo, en todas las habilidades
    candidatos = None
    niveles = {}
    for h in habilidades:
        print(f"Requiere {h['nombre']} nivel {h['REQUIERE|nivel_minimo']} o más")
        cumplen = {}
        for e in h.get("~TIENE_HABILIDAD", []):
            if e["~TIENE_HABILIDAD|nivel"] >= h["REQUIERE|nivel_minimo"]:
                cumplen[e["nombre"]] = e
                niveles.setdefault(e["nombre"], []).append(f"{h['nombre']} {e['~TIENE_HABILIDAD|nivel']}")
        if candidatos is None:
            candidatos = cumplen
        else:
            candidatos = {n: e for n, e in candidatos.items() if n in cumplen}
    for e in sorted(candidatos.values(), key=lambda e: e["tareas_abiertas"]):
        print(f"{e['nombre']} ({e['puesto']})  {', '.join(niveles[e['nombre']])}  ·  {e['tareas_abiertas']} tareas abiertas")


# R3: Cadena de mando de un empleado
def get_cadena_de_mando(client, correo):
    query = """query r3($correo: string) {
        cadena_de_mando(func: eq(correo, $correo)) @recurse(depth: 10) {
            nombre
            puesto
            REPORTA_A
        }
    }"""
    data = run_query(client, query, {"$correo": correo})

    print(f"\n=== Cadena de mando de {correo} ===")
    if not data["cadena_de_mando"]:
        print("No existe ese empleado")
        return
    persona = data["cadena_de_mando"][0]
    print(f"{persona['nombre']} ({persona['puesto']})")
    nivel = 1
    while "REPORTA_A" in persona:
        persona = persona["REPORTA_A"]
        print(f"{'   ' * nivel}reporta a {persona['nombre']} ({persona['puesto']})")
        nivel += 1


# R4: Ruta de coordinación entre dos empleados (camino más corto)
def get_ruta(client, correo_a, correo_b):
    # No visto en clase:
    # - "A as var(...)" y "B as var(...)" guardan a los dos empleados sin mostrarlos.
    # - shortest(from: uid(A), to: uid(B)) busca el camino más corto entre ellos por las relaciones que
    #   tiene adentro, y "ruta as" guarda los nodos de ese camino; Dgraph regresa el camino en _path_.
    # - camino(func: uid(ruta)) muestra esos nodos.
    query = """query r4($a: string, $b: string) {
        A as var(func: eq(correo, $a))
        B as var(func: eq(correo, $b))
        ruta as shortest(from: uid(A), to: uid(B)) {
            ASIGNADO_A
            ~ASIGNADO_A
            DEPENDE_DE
            ~DEPENDE_DE
            MIEMBRO_DE
            ~MIEMBRO_DE
        }
        camino(func: uid(ruta)) {
            uid
            nombre
            folio
            titulo
        }
    }"""
    data = run_query(client, query, {"$a": correo_a, "$b": correo_b})

    print(f"\n=== Ruta entre {correo_a} y {correo_b} ===")
    if not data.get("_path_"):
        print("No hay un camino entre los dos")
        return
    detalle = {n["uid"]: n for n in data["camino"]}
    # _path_ trae el camino anidado: cada paso guarda la relación por la que se llega al siguiente nodo
    paso = data["_path_"][0]
    relacion = "inicio"
    while True:
        n = detalle[paso["uid"]]
        if "folio" in n:
            print(f"   [{relacion}] tarea {n['folio']} {n['titulo']}")
        else:
            print(f"   [{relacion}] {n['nombre']}")
        siguientes = [k for k in paso if k not in ("uid", "_weight_")]
        if not siguientes:
            break
        relacion = siguientes[0]
        paso = paso[relacion]


# R5: Reemplazo de un empleado
def get_reemplazos(client, correo):
    # No visto en clase:
    # - var(...) corre cada bloque sin mostrarlo; "H as", "P as" y "C as" guardan las habilidades de la
    #   empleada, los proyectos de sus tareas y los compañeros que trabajan en esos proyectos.
    # - "n as count(...)" guarda cuántas habilidades comparte cada compañero con ella, y val(n) lee ese
    #   número para ordenar (orderdesc), filtrar (gt) y mostrarlo.
    query = """query r5($correo: string) {
        var(func: eq(correo, $correo)) {
            H as TIENE_HABILIDAD
            ASIGNADO_A {
                P as PERTENECE_A
            }
        }
        var(func: uid(P)) {
            ~PERTENECE_A {
                C as ~ASIGNADO_A
            }
        }
        var(func: uid(C)) {
            n as count(TIENE_HABILIDAD @filter(uid(H)))
        }
        reemplazos(func: uid(C), orderdesc: val(n)) @filter(NOT eq(correo, $correo) AND gt(val(n), 0)) {
            nombre
            puesto
            habilidades_en_comun: val(n)
            TIENE_HABILIDAD @filter(uid(H)) @facets {
                nombre
            }
        }
    }"""
    data = run_query(client, query, {"$correo": correo})

    print(f"\n=== Quién puede reemplazar a {correo} ===")
    for e in data["reemplazos"]:
        habilidades = ", ".join(f"{h['nombre']} {h['TIENE_HABILIDAD|nivel']}" for h in e["TIENE_HABILIDAD"])
        print(f"{e['nombre']} ({e['puesto']})  {e['habilidades_en_comun']} en común: {habilidades}")


# R6: Impacto en cadena si un empleado sale
def get_impacto(client, correo, fecha_limite):
    # No visto en clase: var(...) corre cada bloque sin mostrarlo; "T as" guarda las tareas abiertas de la
    # empleada y "D as" las que dependen de ellas en cadena. uid(T, D) junta los dos grupos.
    query = """query r6($correo: string, $limite: string) {
        var(func: eq(correo, $correo)) {
            T as ASIGNADO_A @filter(NOT eq(estado, "Terminada") AND le(fecha_limite, $limite))
        }
        var(func: uid(T)) @recurse(depth: 5) {
            D as ~DEPENDE_DE @filter(NOT eq(estado, "Terminada"))
        }
        en_riesgo(func: uid(T, D), orderasc: fecha_limite) {
            folio
            titulo
            estado
            fecha_limite
            PERTENECE_A {
                nombre
                PARA_CLIENTE {
                    nombre
                }
            }
        }
    }"""
    data = run_query(client, query, {"$correo": correo, "$limite": fecha_limite})

    print(f"\n=== Tareas en riesgo si {correo} sale (sus tareas hasta el {fecha_limite} y las que dependen de ellas) ===")
    for t in data["en_riesgo"]:
        proyecto = t["PERTENECE_A"]
        print(f"{t['fecha_limite'][:10]}  {t['folio']}  {t['titulo']}  ({t['estado']})  {proyecto['nombre']} / {proyecto['PARA_CLIENTE']['nombre']}")


# R7: Clientes cercanos con proyectos activos
def get_clientes_cercanos(client, longitud, latitud, metros):
    query = f"""{{
        cercanos(func: near(ubicacion, [{longitud}, {latitud}], {metros})) @filter(type(Cliente)) {{
            nombre
            industria
            ubicacion
            ~PARA_CLIENTE @filter(eq(estado, "Activo")) {{
                codigo
                nombre
            }}
        }}
    }}"""
    data = run_query(client, query)

    print(f"\n=== Clientes a menos de {metros / 1000:.0f} km de [{longitud}, {latitud}] con proyectos activos ===")
    for c in data["cercanos"]:
        # Solo los que tienen al menos un proyecto activo
        if "~PARA_CLIENTE" not in c:
            continue
        lon, lat = c["ubicacion"]["coordinates"]
        print(f"{c['nombre']} ({c['industria']})  [{lon}, {lat}]")
        for p in c["~PARA_CLIENTE"]:
            print(f"   {p['codigo']}  {p['nombre']}")


# R8: Proyectos que dependen de otro proyecto
def get_proyectos_dependientes(client, palabras):
    # No visto en clase: "O as var(...)" guarda el proyecto de origen sin mostrarlo; "W as" guarda las
    # tareas de otros proyectos que esperan a las suyas y "X as" los proyectos de esas tareas.
    # NOT uid(O) quita el proyecto de origen del resultado.
    query = """query r8($palabras: string) {
        O as var(func: allofterms(nombre, $palabras)) @filter(type(Proyecto)) {
            ~PERTENECE_A {
                W as ~DEPENDE_DE @filter(NOT eq(estado, "Terminada")) {
                    X as PERTENECE_A
                }
            }
        }
        origen(func: uid(O)) {
            nombre
        }
        conectados(func: uid(X)) @filter(NOT uid(O)) {
            codigo
            nombre
            PARA_CLIENTE {
                nombre
            }
            tareas_que_esperan: count(~PERTENECE_A @filter(uid(W)))
        }
    }"""
    data = run_query(client, query, {"$palabras": palabras})

    origen = ", ".join(p["nombre"] for p in data["origen"]) or palabras
    print(f"\n=== Proyectos que dependen de {origen} ===")
    for p in data["conectados"]:
        print(f"{p['codigo']}  {p['nombre']}  ({p['PARA_CLIENTE']['nombre']})  {p['tareas_que_esperan']} tareas esperan")
