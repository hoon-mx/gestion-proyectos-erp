# Sistema de Gestión de Proyectos Empresariales

Proyecto final de **Bases de Datos No Relacionales**, ITESO, otoño 2026.
Profesora: Anmol Khatri Pathry.

| Integrante | Expediente | Correo |
|---|---|---|
| Santiago Barragán Pinzón | 740433 | santiago.barragan@iteso.mx |

## Descripción

Un mini ERP de proyectos, al estilo del módulo de Proyectos y Hojas de horas de Odoo, para una
consultora que trabaja por proyecto con sus clientes. El sistema permite consultar:

- los proyectos, sus tareas en un tablero por etapas, sus descripciones y su configuración;
- la relación entre empleados, equipos, tareas, habilidades, proyectos y clientes, incluidas las
  dependencias entre tareas;
- el historial de cambios de cada tarea, las horas registradas y la actividad del proyecto.

Cada parte vive en la base que mejor la resuelve:

| Base | Qué guarda | Por qué |
|---|---|---|
| **MongoDB** | Proyectos (con su plantilla embebida), tareas y descripciones | Son documentos con estructura flexible (subtareas, etiquetas, asignados) que se leen completos y se agregan por etapa o por cliente. |
| **Dgraph** | Empleados, equipos, tareas, habilidades, proyectos y clientes, con sus relaciones | Las consultas recorren relaciones: cadena de dependencias, cadena de mando, candidatos por habilidad, clientes cercanos. |
| **Cassandra** | Historial de cambios, horas registradas, actividad y reportes de avance | Son series por llave y tiempo que crecen sin parar y se leen por rango de fechas. |

Los 24 requerimientos (8 por base), los modelos de datos y sus justificaciones están en el
documento del proyecto.

## Estructura

```
Cassandra/     schema.cql (las 7 tablas) y model.py (tablas, carga y consultas 1 a 8)
Mongo/         modelo.mongodb.js, agregaciones.mongodb.js y model.py (carga, índices y consultas 9 a 16)
Dgraph/        schema.dql, consultas.dql y model.py (esquema, carga en RDF y consultas 17 a 24)
data/          generar_datos.py y los datos de prueba en CSV y JSON
connect.py     conexión a las tres bases
populate.py    poblar, borrar o contar los datos de las tres bases
main.py        menú con las 24 consultas, agrupadas por funcionalidad (proyectos y clientes, tareas,
               horas y facturación, personas y equipo); cada una dice qué base la contesta
api.py, web/   front opcional: las mismas 24 consultas en una página (python api.py)
```

## Flujo de ejecución

1. Levantar las tres bases con Docker:

   ```bash
   docker run --name mymongodb -d -p 27017:27017 mongo
   docker run --name cassandra-proyecto -d -p 9042:9042 -e MAX_HEAP_SIZE=256M -e HEAP_NEWSIZE=64M cassandra:4.1
   docker run --name dgraph-proyecto -d -p 8080:8080 -p 9080:9080 -e DGRAPH_ALPHA_CACHE="size-mb=256" dgraph/standalone:latest
   ```

   Cassandra y Dgraph van con poca memoria porque Docker Desktop trae 2 GB por defecto.

2. Crear el entorno virtual dentro del repositorio e instalar las dependencias:

   ```bash
   python3 -m venv venv
   source venv/bin/activate
   pip install -r requirements.txt
   ```

3. Probar la conexión: `python connect.py`.
4. Ver que las bases están vacías: `python populate.py contar`.
5. Poblar las tres bases con los datos de `data/`: `python populate.py poblar`.
6. Correr el menú y elegir una consulta: `python main.py`. Cada consulta pide sus datos y con Enter usa el
   ejemplo que aparece entre corchetes (0 para salir).
7. Para volver a empezar sin datos: `python populate.py borrar`.

Los datos se pueden volver a generar con `python data/generar_datos.py` (siempre salen los mismos).

### Front (opcional)

Con las bases pobladas, `python api.py` y abrir http://localhost:8077. Muestra las 24 consultas con los
mismos números y grupos del menú; cada tarjeta trae la consulta con los valores que pide y su resultado.
`api.py` corre las mismas funciones de cada `model.py` (no las cambia) con `http.server` de Python, sin
instalar nada más.

## Origen de los datos

Los datos de prueba se generan con **Faker** (`es_MX`) y se guardan en `data/` como CSV (empleados,
clientes, habilidades, horas y cambios) y JSON (proyectos y tareas, que llevan arreglos y
subdocumentos). Así las tres bases se pueblan con los mismos empleados, proyectos y tareas, y las
consultas de una base se pueden cruzar con las de otra.
