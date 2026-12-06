#!/usr/bin/env python3
# Front del proyecto: un servidor chico que corre las MISMAS 24 consultas del menú de main.py y se las da a la
# página de web/. No cambia nada de los model.py: a cada función le pasa la conexión real "envuelta", que anota
# qué consulta se mandó y qué regresó la base, y guarda lo que la función imprime (lo mismo que sale en la
# terminal con main.py).
#
# Uso:  python api.py      y abrir  http://localhost:8077
#
# No visto en clase: http.server (viene con Python, no se instala nada) es un servidor web sencillo;
# cada vez que la página pide /api/opcion/9 se corre la opción 9 y se contesta en JSON.
import contextlib
import csv
import datetime
import inspect
import io
import json
import os
import re
import threading
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

AQUI = os.path.dirname(os.path.abspath(__file__))
os.chdir(AQUI)  # así el log cae en gestion_proyectos.log igual que con main.py

import connect  # noqa: E402
import main  # noqa: E402  (solo para usar sus valores de ejemplo: PROYECTO, CLIENTE, FOLIO, CORREO, OFICINA)
from Cassandra import model as cassandra_model  # noqa: E402
from Dgraph import model as dgraph_model  # noqa: E402
from Mongo import model as mongo_model  # noqa: E402

PUERTO = int(os.getenv('PUERTO', '8077'))
WEB = os.path.join(AQUI, 'web')
HOY = datetime.date.today()

# ---------------------------------------------------------------------------------------------------------
# Las 24 opciones: qué función de qué model.py corre cada una y qué datos pide (con los mismos ejemplos que
# main.py pone entre corchetes). "llamar" hace exactamente lo que hace main.py con esos datos.
# ---------------------------------------------------------------------------------------------------------
fecha = datetime.date.fromisoformat

OPCIONES = {
    1: dict(base='cassandra', funcion='get_cambios_by_tarea', tabla='CREATE_CAMBIOS_BY_TAREA', consulta='SELECT_CAMBIOS_BY_TAREA',
            params=[('folio', 'Folio de la tarea', main.FOLIO)],
            llamar=lambda s, p: cassandra_model.get_cambios_by_tarea(s, p['folio'])),
    2: dict(base='cassandra', funcion='get_horas_by_empleado', tabla='CREATE_HORAS_BY_EMPLEADO', consulta='SELECT_HORAS_BY_EMPLEADO',
            params=[('correo', 'Correo del empleado', main.CORREO), ('desde', 'Desde', '2026-11-01'), ('hasta', 'Hasta', '2026-11-15')],
            llamar=lambda s, p: cassandra_model.get_horas_by_empleado(s, p['correo'], fecha(p['desde']), fecha(p['hasta']))),
    3: dict(base='cassandra', funcion='get_horas_by_proyecto_mes', tabla='CREATE_HORAS_BY_PROYECTO_MES', consulta='SELECT_HORAS_BY_PROYECTO_MES',
            params=[('proyecto', 'Proyecto', main.PROYECTO), ('mes', 'Mes', '2026-11')],
            llamar=lambda s, p: cassandra_model.get_horas_by_proyecto_mes(s, p['proyecto'], p['mes'])),
    4: dict(base='cassandra', funcion='get_actividad_reciente', tabla='CREATE_ACTIVIDAD_BY_PROYECTO', consulta='SELECT_ACTIVIDAD_RECIENTE',
            params=[('proyecto', 'Proyecto', main.PROYECTO)],
            llamar=lambda s, p: cassandra_model.get_actividad_reciente(s, p['proyecto'])),
    5: dict(base='cassandra', funcion='get_actividad_del_dia', tabla='CREATE_ACTIVIDAD_BY_PROYECTO', consulta='SELECT_ACTIVIDAD_DEL_DIA',
            params=[('proyecto', 'Proyecto', main.PROYECTO), ('fecha', 'Fecha', '2026-11-12')],
            llamar=lambda s, p: cassandra_model.get_actividad_del_dia(s, p['proyecto'], fecha(p['fecha']))),
    6: dict(base='cassandra', funcion='get_tareas_cerradas', tabla='CREATE_TAREAS_CERRADAS', consulta='SELECT_TAREAS_CERRADAS',
            params=[('correo', 'Correo del empleado', main.CORREO), ('mes', 'Mes', '2026-10')],
            llamar=lambda s, p: cassandra_model.get_tareas_cerradas(s, p['correo'], p['mes'])),
    7: dict(base='cassandra', funcion='get_reportes', tabla='CREATE_REPORTES_BY_PROYECTO', consulta='SELECT_REPORTES',
            params=[('proyecto', 'Proyecto', main.PROYECTO), ('desde', 'Desde', '2026-08-27'), ('hasta', 'Hasta', '2026-11-27')],
            llamar=lambda s, p: cassandra_model.get_reportes(s, p['proyecto'], fecha(p['desde']), fecha(p['hasta']))),
    8: dict(base='cassandra', funcion='get_hitos', tabla='CREATE_HITOS_BY_PROYECTO', consulta='SELECT_HITOS',
            params=[('proyecto', 'Proyecto', main.PROYECTO)],
            llamar=lambda s, p: cassandra_model.get_hitos(s, p['proyecto'])),

    9: dict(base='mongo', funcion='get_proyecto', indice=1,
            params=[('proyecto', 'Nombre del proyecto', main.PROYECTO)],
            llamar=lambda db, p: mongo_model.get_proyecto(db, p['proyecto'])),
    10: dict(base='mongo', funcion='get_tablero', indice=2,
             params=[('proyecto', 'Proyecto', main.PROYECTO), ('etapa', 'Etapa', 'En progreso')],
             llamar=lambda db, p: mongo_model.get_tablero(db, p['proyecto'], p['etapa'])),
    11: dict(base='mongo', funcion='get_tareas_vencidas', indice=3,
             params=[('proyecto', 'Proyecto', main.PROYECTO), ('fecha', 'Fecha de la consulta', HOY.isoformat())],
             llamar=lambda db, p: mongo_model.get_tareas_vencidas(db, p['proyecto'], datetime.datetime.combine(fecha(p['fecha']), datetime.time()))),
    12: dict(base='mongo', funcion='buscar_tareas', indice=4,
             params=[('proyecto', 'Proyecto', main.PROYECTO), ('palabras', 'Palabras a buscar', 'factura timbrado')],
             llamar=lambda db, p: mongo_model.buscar_tareas(db, p['proyecto'], p['palabras'])),
    13: dict(base='mongo', funcion='get_avance_por_etapa', indice=3,
             params=[('proyecto', 'Proyecto', main.PROYECTO)],
             llamar=lambda db, p: mongo_model.get_avance_por_etapa(db, p['proyecto'])),
    14: dict(base='mongo', funcion='get_proyectos_consumidos', indice=5,
             params=[('cliente', 'Cliente', main.CLIENTE)],
             llamar=lambda db, p: mongo_model.get_proyectos_consumidos(db, p['cliente'])),
    15: dict(base='mongo', funcion='get_carga_por_empleado', indice=3,
             params=[('proyecto', 'Proyecto', main.PROYECTO)],
             llamar=lambda db, p: mongo_model.get_carga_por_empleado(db, p['proyecto'])),
    16: dict(base='mongo', funcion='get_plantillas', indice=6,
             params=[('tipo', 'Tipo de servicio', 'Implementación de ERP')],
             llamar=lambda db, p: mongo_model.get_plantillas(db, p['tipo'])),

    17: dict(base='dgraph', funcion='get_dependencias', esquema=['folio:', 'DEPENDE_DE:', 'ASIGNADO_A:'],
             params=[('folio', 'Folio de la tarea', main.FOLIO)],
             llamar=lambda c, p: dgraph_model.get_dependencias(c, p['folio'])),
    18: dict(base='dgraph', funcion='get_candidatos', esquema=['folio:', 'TIENE_HABILIDAD:', 'REQUIERE:'],
             params=[('folio', 'Folio de la tarea', main.FOLIO)],
             llamar=lambda c, p: dgraph_model.get_candidatos(c, p['folio'])),
    19: dict(base='dgraph', funcion='get_cadena_de_mando', esquema=['correo:', 'REPORTA_A:'],
             params=[('correo', 'Correo del empleado', 'luis.rios@consultora.mx')],
             llamar=lambda c, p: dgraph_model.get_cadena_de_mando(c, p['correo'])),
    20: dict(base='dgraph', funcion='get_ruta', esquema=['correo:', 'ASIGNADO_A:', 'DEPENDE_DE:', 'MIEMBRO_DE:'],
             params=[('correo', 'Correo del primer empleado', main.CORREO), ('correo_b', 'Correo del segundo empleado', 'luis.rios@consultora.mx')],
             llamar=lambda c, p: dgraph_model.get_ruta(c, p['correo'], p['correo_b'])),
    21: dict(base='dgraph', funcion='get_reemplazos', esquema=['correo:', 'TIENE_HABILIDAD:', 'ASIGNADO_A:', 'PERTENECE_A:'],
             params=[('correo', 'Correo del empleado que sale', main.CORREO)],
             llamar=lambda c, p: dgraph_model.get_reemplazos(c, p['correo'])),
    22: dict(base='dgraph', funcion='get_impacto', esquema=['correo:', 'fecha_limite:', 'estado:', 'DEPENDE_DE:'],
             params=[('correo', 'Correo del empleado que sale', main.CORREO),
                     ('limite', 'Tareas que vencen hasta', (HOY + datetime.timedelta(days=30)).isoformat())],
             llamar=lambda c, p: dgraph_model.get_impacto(c, p['correo'], p['limite'])),
    23: dict(base='dgraph', funcion='get_clientes_cercanos', esquema=['ubicacion:', 'estado:', 'PARA_CLIENTE:'],
             params=[('longitud', 'Longitud', str(main.OFICINA[0])), ('latitud', 'Latitud', str(main.OFICINA[1]))],
             llamar=lambda c, p: dgraph_model.get_clientes_cercanos(c, float(p['longitud']), float(p['latitud']), 10000)),
    24: dict(base='dgraph', funcion='get_proyectos_dependientes', esquema=['nombre:', 'estado:', 'DEPENDE_DE:', 'PERTENECE_A:'],
             params=[('palabras', 'Palabras del nombre del proyecto', 'ERP Ferretero')],
             llamar=lambda c, p: dgraph_model.get_proyectos_dependientes(c, p['palabras'])),
}

MODULOS = {'cassandra': ('Cassandra/model.py', cassandra_model), 'mongo': ('Mongo/model.py', mongo_model),
           'dgraph': ('Dgraph/model.py', dgraph_model)}


# ---------------------------------------------------------------------------------------------------------
# Las conexiones "envueltas": se comportan igual que la real (la función del model.py no nota la diferencia),
# pero anotan cada consulta y lo que regresó.
# ---------------------------------------------------------------------------------------------------------
class SesionQueAnota:  # Cassandra: la función hace session.prepare(CQL) y luego session.execute(stmt, valores)
    def __init__(self, real, registro):
        self.real, self.registro = real, registro

    def prepare(self, cql):
        self.registro.append({'tipo': 'cql', 'texto': limpiar(cql)})
        return self.real.prepare(cql)

    def execute(self, stmt, valores=None):
        filas = list(self.real.execute(stmt, valores))
        self.registro[-1]['valores'] = [str(v) for v in (valores or [])]
        self.registro[-1]['filas'] = [f._asdict() for f in filas]
        return filas


class BaseQueAnota:  # MongoDB: la función usa db.proyectos o db.tareas
    def __init__(self, real, registro):
        self.real, self.registro = real, registro

    def __getattr__(self, nombre):
        return ColeccionQueAnota(self.real[nombre], self.registro)


class ColeccionQueAnota:
    def __init__(self, real, registro):
        self.real, self.registro = real, registro

    def find_one(self, filtro, proyeccion=None):
        doc = self.real.find_one(filtro, proyeccion)
        self.registro.append({'tipo': 'find_one', 'coleccion': self.real.name, 'filtro': filtro, 'proyeccion': proyeccion,
                              'docs': [doc] if doc else []})
        return doc

    def find(self, filtro, proyeccion=None):
        anotado = {'tipo': 'find', 'coleccion': self.real.name, 'filtro': filtro, 'proyeccion': proyeccion}
        self.registro.append(anotado)
        return CursorQueAnota(self.real.find(filtro, proyeccion), anotado)

    def aggregate(self, pipeline):
        docs = list(self.real.aggregate(pipeline))
        self.registro.append({'tipo': 'aggregate', 'coleccion': self.real.name, 'pipeline': pipeline, 'docs': docs})
        return docs


class CursorQueAnota:
    def __init__(self, real, anotado):
        self.real, self.anotado = real, anotado

    def sort(self, *args):
        # .sort("fecha_limite", 1) o .sort([("prioridad", -1), ("fecha_limite", 1)]): se guarda como lista de pares
        self.anotado['sort'] = list(args[0]) if len(args) == 1 else [args]
        self.real = self.real.sort(*args)
        return self

    def __iter__(self):
        docs = list(self.real)
        self.anotado['docs'] = docs
        return iter(docs)


class ClienteQueAnota:  # Dgraph: run_query hace client.txn(read_only=True) y txn.query(DQL, variables=...)
    def __init__(self, real, registro):
        self.real, self.registro = real, registro

    def txn(self, read_only=False):
        return TxnQueAnota(self.real.txn(read_only=read_only), self.registro)


class TxnQueAnota:
    def __init__(self, real, registro):
        self.real, self.registro = real, registro

    def query(self, dql, variables=None):
        res = self.real.query(dql, variables=variables)
        self.registro.append({'tipo': 'dql', 'texto': limpiar(dql), 'variables': variables or {}, 'respuesta': json.loads(res.json)})
        return res

    def discard(self):
        self.real.discard()


ENVOLTURA = {'cassandra': SesionQueAnota, 'mongo': BaseQueAnota, 'dgraph': ClienteQueAnota}
CONECTAR = {'cassandra': connect.connect_cassandra, 'mongo': connect.connect_mongo, 'dgraph': connect.connect_dgraph}


def limpiar(texto):
    lineas = texto.strip('\n').split('\n')
    sangria = min((len(l) - len(l.lstrip()) for l in lineas[1:] if l.strip()), default=0)
    return '\n'.join([lineas[0].strip()] + [l[sangria:] for l in lineas[1:]]).strip()


# ---------------------------------------------------------------------------------------------------------
# Mongo: qué índice usó de verdad (explain). Es lo que Mongo contesta si le preguntas "¿cómo la resolviste?".
# ---------------------------------------------------------------------------------------------------------
def indices_del_plan(plan):
    usados, coll_scan = [], False

    def recorrer(nodo, dentro):
        nonlocal coll_scan
        if isinstance(nodo, dict):
            for clave, valor in nodo.items():
                if clave in ('rejectedPlans',):
                    continue
                entra = dentro or clave in ('winningPlan', 'queryPlan')
                if entra and clave == 'indexName' and valor not in usados:
                    usados.append(valor)
                if entra and clave == 'stage' and valor == 'COLLSCAN':
                    coll_scan = True
                recorrer(valor, entra)
        elif isinstance(nodo, list):
            for x in nodo:
                recorrer(x, dentro)

    recorrer(plan, False)
    return {'indices': usados, 'coleccion_completa': coll_scan}


def explicar_mongo(db, anotado):
    coleccion = db[anotado['coleccion']]
    if anotado['tipo'] == 'aggregate':
        plan = db.command('aggregate', anotado['coleccion'], pipeline=anotado['pipeline'], explain=True)
    else:
        cursor = coleccion.find(anotado['filtro'], anotado.get('proyeccion'))
        if anotado.get('sort'):
            cursor = cursor.sort([tuple(par) for par in anotado['sort']])
        if anotado['tipo'] == 'find_one':
            cursor = cursor.limit(1)
        plan = cursor.explain()
    return indices_del_plan(plan)


# ---------------------------------------------------------------------------------------------------------
# Correr una opción
# ---------------------------------------------------------------------------------------------------------
CONEXIONES = {}
CANDADO = threading.Lock()  # una consulta a la vez: redirect_stdout cambia la salida de todo el programa


def conexion(base):
    if base not in CONEXIONES:
        CONEXIONES[base] = CONECTAR[base]()
    return CONEXIONES[base]


def correr(n, recibidos):
    op = OPCIONES[n]
    valores = {nombre: (recibidos.get(nombre) or defecto) for nombre, _, defecto in op['params']}
    registro, salida = [], io.StringIO()
    with CANDADO:
        real = conexion(op['base'])
        inicio = time.perf_counter()
        try:
            with contextlib.redirect_stdout(salida):
                op['llamar'](ENVOLTURA[op['base']](real, registro), valores)
        except Exception:
            CONEXIONES.pop(op['base'], None)  # la siguiente vez se vuelve a conectar
            raise
        ms = (time.perf_counter() - inicio) * 1000
        if op['base'] == 'mongo':
            for anotado in registro:
                try:
                    anotado['plan'] = explicar_mongo(real, anotado)
                except Exception as e:  # el explain es un extra: si falla, la consulta sigue valiendo
                    anotado['plan'] = {'error': str(e)}
    return {'opcion': n, 'base': op['base'], 'valores': valores, 'consultas': registro, 'salida': salida.getvalue().strip('\n'),
            'ms': round(ms, 1)}


# ---------------------------------------------------------------------------------------------------------
# Catálogo: menú, datos que pide cada opción y en qué línea de cada archivo vive (se calcula al arrancar, así
# los números siempre coinciden con el archivo de verdad).
# ---------------------------------------------------------------------------------------------------------
def leer_lineas(ruta):
    with open(os.path.join(AQUI, ruta), encoding='utf-8') as f:
        return f.read().split('\n')


def linea_que(lineas, patron):
    for i, linea in enumerate(lineas, 1):
        if re.search(patron, linea):
            return i
    return None


def con_comentarios(lineas, i):
    """Índice (base 0) desde donde empieza un bloque, subiendo por los comentarios que lo explican."""
    while i > 0 and lineas[i - 1].strip().startswith('#'):
        i -= 1
    return i


def bloque(archivo, lineas, desde, hasta, que):
    """Un pedazo del archivo TAL CUAL: líneas de la desde a la hasta (base 1), con sus comentarios."""
    return {'archivo': archivo, 'desde': desde, 'hasta': hasta, 'que': que, 'lineas': lineas[desde - 1:hasta]}


def bloque_constante(archivo, lineas, nombre):  # una constante con triple comilla: NOMBRE = """ ... """
    i = linea_que(lineas, rf'^{nombre} = ') - 1
    fin = i + 1
    while '"""' not in lineas[fin]:
        fin += 1
    return bloque(archivo, lineas, con_comentarios(lineas, i) + 1, fin + 1, nombre)


def bloque_funcion(archivo, lineas, modulo, nombre):  # la función entera, con el comentario que va arriba del def
    fuente, inicio = inspect.getsourcelines(getattr(modulo, nombre))
    return bloque(archivo, lineas, con_comentarios(lineas, inicio - 1) + 1, inicio + len(fuente) - 1, f'def {nombre}')


def menu_de_main():
    texto = io.StringIO()
    with contextlib.redirect_stdout(texto):
        main.print_menu()
    # cada renglón es "10 -- Tablero de un proyecto por etapa [MongoDB]": el número, el nombre y la base entre corchetes;
    # los grupos del menú ("--- Tareas ---") son la funcionalidad, y el front agrupa sus tarjetas igual
    menu, grupos, grupo = {}, [], None
    for linea in texto.getvalue().split('\n'):
        g = re.match(r'^--- (.*) ---$', linea)
        if g:
            grupo = {'nombre': g.group(1), 'opciones': []}
            grupos.append(grupo)
            continue
        m = re.match(r'^([1-9]\d*) -- (.*?)(?: \[(?:Cassandra|MongoDB|Dgraph)\])?$', linea)  # el 0 es Salir
        if m:
            menu[int(m.group(1))] = m.group(2)
            if grupo is not None:
                grupo['opciones'].append(int(m.group(1)))
    return menu, grupos


def referencias():
    lineas_main = leer_lineas('main.py')
    archivos = {base: leer_lineas(ruta) for base, (ruta, _) in MODULOS.items()}
    refs = {}
    for n, op in OPCIONES.items():
        ruta, modulo = MODULOS[op['base']]
        lineas = archivos[op['base']]
        lista = [{'archivo': 'main.py', 'linea': linea_que(lineas_main, rf'if option == {n}:'), 'que': f'opción {n} en el menú'}]
        extra = {}
        if op['base'] == 'cassandra':
            for clave in ('tabla', 'consulta'):
                nombre = op[clave]
                lista.append({'archivo': ruta, 'linea': linea_que(lineas, rf'^{nombre} = '), 'que': nombre})
            crear = getattr(modulo, op['tabla'])
            extra['tabla'] = re.search(r'EXISTS (\w+)', crear).group(1)
            extra['llave'] = re.search(r'PRIMARY KEY \((.*)\)\s*\n', crear).group(1)
            orden = re.search(r'CLUSTERING ORDER BY \((.*)\)', crear)
            extra['orden'] = orden.group(1) if orden else ''
            extra['cql_tabla'] = limpiar(crear)
        elif op['base'] == 'mongo':
            i = linea_que(lineas, rf'# Índice {op["indice"]} ·')
            extra['indice'] = op['indice']
            extra['indice_comentario'] = lineas[i - 1].strip().lstrip('# ').strip()
            extra['indice_codigo'] = lineas[i].strip() if 'create_index' in lineas[i] else lineas[i + 1].strip()
            lista.append({'archivo': ruta, 'linea': i, 'que': f'Índice {op["indice"]} en create_indexes'})
        else:
            extra['esquema'] = []
            for pred in op['esquema']:
                i = linea_que(lineas, rf'^{re.escape(pred)} ')
                if i:
                    extra['esquema'].append({'linea': i, 'texto': lineas[i - 1].strip()})
            lista.append({'archivo': ruta, 'linea': extra['esquema'][0]['linea'] if extra['esquema'] else None, 'que': 'SCHEMA'})
        funcion = getattr(modulo, op['funcion'])
        lista.append({'archivo': ruta, 'linea': inspect.getsourcelines(funcion)[1], 'que': f"def {op['funcion']}"})
        # El código exacto que resuelve la opción, copiado del archivo con sus números de línea y sus comentarios
        codigo = []
        if op['base'] == 'cassandra':
            codigo += [bloque_constante(ruta, lineas, op['tabla']), bloque_constante(ruta, lineas, op['consulta'])]
        elif op['base'] == 'mongo':
            i = linea_que(lineas, rf'# Índice {op["indice"]} ·')
            fin = i
            while 'create_index' not in lineas[fin - 1]:
                fin += 1
            codigo.append(bloque(ruta, lineas, i, fin, f'Índice {op["indice"]} en create_indexes'))
        else:
            for linea in extra['esquema']:
                codigo.append(bloque(ruta, lineas, linea['linea'], linea['linea'], 'SCHEMA'))
        codigo.append(bloque_funcion(ruta, lineas, modulo, op['funcion']))
        refs[n] = {'refs': lista, 'codigo': codigo, **extra}
    return refs


def listas():
    with open(os.path.join(AQUI, 'data', 'proyectos.json'), encoding='utf-8') as f:
        proyectos = json.load(f)
    with open(os.path.join(AQUI, 'data', 'empleados.csv'), encoding='utf-8') as f:
        empleados = list(csv.DictReader(f))
    with open(os.path.join(AQUI, 'data', 'tareas.json'), encoding='utf-8') as f:
        tareas = json.load(f)
    return {
        'proyectos': [p['nombre'] for p in proyectos],
        'clientes': sorted({p['cliente']['nombre'] for p in proyectos}),
        'tipos': sorted({p['tipo_servicio'] for p in proyectos}),
        'empleados': [{'correo': e['correo'], 'nombre': e['nombre'], 'puesto': e['puesto']} for e in empleados],
        'folios': [{'folio': t['folio'], 'titulo': t['titulo']} for t in sorted(tareas, key=lambda t: t['folio'])],
        'etapas': ['Por hacer', 'En progreso', 'En revisión', 'Terminada'],
    }


def catalogo():
    (menu, grupos), refs = menu_de_main(), referencias()
    return {
        'grupos': grupos,
        'opciones': {n: {'base': op['base'], 'menu': menu.get(n, ''), 'funcion': op['funcion'],
                         'params': [{'nombre': a, 'etiqueta': b, 'defecto': c} for a, b, c in op['params']], **refs[n]}
                     for n, op in OPCIONES.items()},
        'listas': listas(),
        'oficina': list(main.OFICINA),
    }


def estado():
    resultado = {}
    for base in ('mongo', 'cassandra', 'dgraph'):
        try:
            with CANDADO:
                conexion(base)
            resultado[base] = True
        except Exception:
            CONEXIONES.pop(base, None)
            resultado[base] = False
    return resultado


# ---------------------------------------------------------------------------------------------------------
# El servidor
# ---------------------------------------------------------------------------------------------------------
def a_json(valor):  # fechas, ObjectId, TIMEUUID y la fecha de Cassandra pasan a texto
    if isinstance(valor, (datetime.datetime, datetime.date)):
        return valor.isoformat()
    if isinstance(valor, uuid.UUID):
        return str(valor)
    return str(valor)


TIPOS = {'.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
         '.woff2': 'font/woff2', '.svg': 'image/svg+xml', '.png': 'image/png'}


class Manejador(BaseHTTPRequestHandler):
    def contestar(self, codigo, cuerpo, tipo='application/json; charset=utf-8'):
        if isinstance(cuerpo, (dict, list)):
            cuerpo = json.dumps(cuerpo, default=a_json, ensure_ascii=False).encode('utf-8')
        self.send_response(codigo)
        self.send_header('Content-Type', tipo)
        self.send_header('Content-Length', str(len(cuerpo)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(cuerpo)

    def do_GET(self):
        url = urlparse(self.path)
        try:
            if url.path == '/api/catalogo':
                return self.contestar(200, catalogo())
            if url.path == '/api/estado':
                return self.contestar(200, estado())
            m = re.fullmatch(r'/api/opcion/(\d+)', url.path)
            if m:
                n = int(m.group(1))
                if n not in OPCIONES:
                    return self.contestar(404, {'error': 'Opción no válida, elige un número del 1 al 24.'})
                recibidos = {k: v[0] for k, v in parse_qs(url.query).items()}
                return self.contestar(200, correr(n, recibidos))
        except Exception as e:
            return self.contestar(500, {'error': f'No se pudo hacer la consulta: {e}'})
        # archivos de la página
        ruta = 'index.html' if url.path in ('/', '') else url.path.lstrip('/')
        archivo = os.path.normpath(os.path.join(WEB, ruta))
        if not archivo.startswith(WEB + os.sep) or not os.path.isfile(archivo):
            return self.contestar(404, b'No existe', 'text/plain; charset=utf-8')
        with open(archivo, 'rb') as f:
            self.contestar(200, f.read(), TIPOS.get(os.path.splitext(archivo)[1], 'application/octet-stream'))

    def log_message(self, formato, *args):  # sin ruido en la terminal: lo importante ya va al log
        pass


if __name__ == '__main__':
    servidor = ThreadingHTTPServer(('127.0.0.1', PUERTO), Manejador)
    print(f'Front del proyecto en http://localhost:{PUERTO}  (Ctrl+C para apagarlo)')
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print('\nHasta luego.')
