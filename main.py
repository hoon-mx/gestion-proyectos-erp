#!/usr/bin/env python3
import datetime

import connect
from Cassandra import model as cassandra_model
from Dgraph import model as dgraph_model
from Mongo import model as mongo_model

# Valores de ejemplo: si el usuario solo da Enter se usa el que está entre corchetes
PROYECTO = "Implementación ERP Ferretero Jalisco"
CLIENTE = "Grupo Ferretero Jalisco"
FOLIO = "T-0142"
CORREO = "ana.lopez@consultora.mx"
OFICINA = (-103.4175, 20.6080)


def print_menu():
    # El menú va por funcionalidad, no por base: cada grupo junta las consultas de las tres bases sobre lo mismo.
    # Cada opción conserva su número y entre corchetes dice qué base la contesta.
    mm_options = {
        "Proyectos y clientes": {
            4: "Últimos 30 eventos de actividad de un proyecto [Cassandra]",
            5: "Actividad de un proyecto en un día [Cassandra]",
            7: "Reportes semanales de estado de un proyecto [Cassandra]",
            9: "Ficha completa de un proyecto por nombre [MongoDB]",
            13: "Avance por etapa (agregación) [MongoDB]",
            16: "Proyectos de un tipo de servicio con su plantilla [MongoDB]",
            23: "Clientes a menos de 10 km con proyectos activos [Dgraph]",
            24: "Proyectos que dependen de otro proyecto [Dgraph]",
        },
        "Tareas": {
            1: "Historial de cambios de una tarea [Cassandra]",
            6: "Tareas cerradas por un empleado en un mes [Cassandra]",
            10: "Tablero de un proyecto por etapa [MongoDB]",
            11: "Tareas vencidas de un proyecto [MongoDB]",
            12: "Búsqueda de tareas por palabras [MongoDB]",
            17: "Dependencias de una tarea (antes y afectadas) [Dgraph]",
            18: "Candidatos para una tarea por habilidad y nivel [Dgraph]",
        },
        "Horas y facturación": {
            2: "Horas de un empleado en una quincena [Cassandra]",
            3: "Horas de un proyecto en un mes para facturar [Cassandra]",
            8: "Hitos alcanzados de un proyecto [Cassandra]",
            14: "Proyectos de un cliente que pasan el 80% de sus horas (agregación) [MongoDB]",
        },
        "Personas y equipo": {
            15: "Carga pendiente por empleado (agregación) [MongoDB]",
            19: "Cadena de mando de un empleado [Dgraph]",
            20: "Ruta más corta entre dos empleados [Dgraph]",
            21: "Reemplazo de un empleado [Dgraph]",
            22: "Impacto en cadena si un empleado sale [Dgraph]",
        },
    }
    print("\n" + "=" * 60)
    print("Sistema de Gestión de Proyectos Empresariales")
    print("=" * 60)
    for grupo, options in mm_options.items():
        print(f"\n--- {grupo} ---")
        for key, value in options.items():
            print(key, '--', value)
    print("\n0 -- Salir")


def pedir(texto, ejemplo):
    valor = input(f"{texto} [{ejemplo}]: ").strip()
    return valor or ejemplo


def pedir_fecha(texto, ejemplo):
    return datetime.date.fromisoformat(pedir(texto, ejemplo))


def consulta_cassandra(session, option):
    if option == 1:
        cassandra_model.get_cambios_by_tarea(session, pedir("Folio de la tarea", FOLIO))
    elif option == 2:
        correo = pedir("Correo del empleado", CORREO)
        inicio = pedir_fecha("Desde (AAAA-MM-DD)", "2026-11-01")
        fin = pedir_fecha("Hasta (AAAA-MM-DD)", "2026-11-15")
        cassandra_model.get_horas_by_empleado(session, correo, inicio, fin)
    elif option == 3:
        cassandra_model.get_horas_by_proyecto_mes(session, pedir("Proyecto", PROYECTO), pedir("Mes (AAAA-MM)", "2026-11"))
    elif option == 4:
        cassandra_model.get_actividad_reciente(session, pedir("Proyecto", PROYECTO))
    elif option == 5:
        cassandra_model.get_actividad_del_dia(session, pedir("Proyecto", PROYECTO), pedir_fecha("Fecha (AAAA-MM-DD)", "2026-11-12"))
    elif option == 6:
        cassandra_model.get_tareas_cerradas(session, pedir("Correo del empleado", CORREO), pedir("Mes (AAAA-MM)", "2026-10"))
    elif option == 7:
        proyecto = pedir("Proyecto", PROYECTO)
        inicio = pedir_fecha("Desde (AAAA-MM-DD)", "2026-08-27")
        fin = pedir_fecha("Hasta (AAAA-MM-DD)", "2026-11-27")
        cassandra_model.get_reportes(session, proyecto, inicio, fin)
    elif option == 8:
        cassandra_model.get_hitos(session, pedir("Proyecto", PROYECTO))


def consulta_mongo(db, option):
    if option == 9:
        mongo_model.get_proyecto(db, pedir("Nombre del proyecto", PROYECTO))
    elif option == 10:
        mongo_model.get_tablero(db, pedir("Proyecto", PROYECTO), pedir("Etapa (Por hacer, En progreso, En revisión, Terminada)", "En progreso"))
    elif option == 11:
        proyecto = pedir("Proyecto", PROYECTO)
        fecha = pedir_fecha("Fecha de la consulta (AAAA-MM-DD)", datetime.date.today().isoformat())
        mongo_model.get_tareas_vencidas(db, proyecto, datetime.datetime.combine(fecha, datetime.time()))
    elif option == 12:
        mongo_model.buscar_tareas(db, pedir("Proyecto", PROYECTO), pedir("Palabras a buscar", "factura timbrado"))
    elif option == 13:
        mongo_model.get_avance_por_etapa(db, pedir("Proyecto", PROYECTO))
    elif option == 14:
        mongo_model.get_proyectos_consumidos(db, pedir("Cliente", CLIENTE))
    elif option == 15:
        mongo_model.get_carga_por_empleado(db, pedir("Proyecto", PROYECTO))
    elif option == 16:
        mongo_model.get_plantillas(db, pedir("Tipo de servicio", "Implementación de ERP"))


def consulta_dgraph(client, option):
    if option == 17:
        dgraph_model.get_dependencias(client, pedir("Folio de la tarea", FOLIO))
    elif option == 18:
        dgraph_model.get_candidatos(client, pedir("Folio de la tarea", FOLIO))
    elif option == 19:
        dgraph_model.get_cadena_de_mando(client, pedir("Correo del empleado", "luis.rios@consultora.mx"))
    elif option == 20:
        dgraph_model.get_ruta(client, pedir("Correo del primer empleado", CORREO), pedir("Correo del segundo empleado", "luis.rios@consultora.mx"))
    elif option == 21:
        dgraph_model.get_reemplazos(client, pedir("Correo del empleado que sale", CORREO))
    elif option == 22:
        correo = pedir("Correo del empleado que sale", CORREO)
        limite = datetime.date.today() + datetime.timedelta(days=30)
        dgraph_model.get_impacto(client, correo, limite.isoformat())
    elif option == 23:
        longitud = float(pedir("Longitud", str(OFICINA[0])))
        latitud = float(pedir("Latitud", str(OFICINA[1])))
        dgraph_model.get_clientes_cercanos(client, longitud, latitud, 10000)
    elif option == 24:
        dgraph_model.get_proyectos_dependientes(client, pedir("Palabras del nombre del proyecto", "ERP Ferretero"))


def main():
    # Cada base se conecta la primera vez que se usa, así el menú funciona aunque una base esté apagada
    conexiones = {}

    while True:
        print_menu()
        option = input("\nElige una consulta: ").strip()
        if option == "0":
            print("Hasta luego.")
            break
        if not option.isdigit() or not 1 <= int(option) <= 24:
            print("Opción no válida, elige un número del 0 al 24.")
            continue
        option = int(option)
        try:
            if option <= 8:
                if "cassandra" not in conexiones:
                    conexiones["cassandra"] = connect.connect_cassandra()
                consulta_cassandra(conexiones["cassandra"], option)
            elif option <= 16:
                if "mongo" not in conexiones:
                    conexiones["mongo"] = connect.connect_mongo()
                consulta_mongo(conexiones["mongo"], option)
            else:
                if "dgraph" not in conexiones:
                    conexiones["dgraph"] = connect.connect_dgraph()
                consulta_dgraph(conexiones["dgraph"], option)
        except Exception as e:
            print(f"No se pudo hacer la consulta: {e}")
        input("\nEnter para volver al menú...")


if __name__ == '__main__':
    main()
