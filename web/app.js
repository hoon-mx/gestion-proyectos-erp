// Front del proyecto: pide cada opción a api.py (/api/opcion/N) y la pinta en su tarjeta.
// El número de cada tarjeta es el de su opción en el menú de main.py; al picarle abre el requerimiento.

// ---------------------------------------------------------------------------------------------------
// Lo que dice cada requerimiento: el elemento del front, lo que se ve y cómo lo resuelve la base.
// ---------------------------------------------------------------------------------------------------
const REQ = {
  1: { elemento: 'Historial de la tarea',
    ves: 'Cada punto es una fila de la partición del folio, del cambio más nuevo al más viejo.',
    como: 'La tabla <code>cambios_by_tarea</code> tiene como <span class="k">llave de partición</span> el <b>folio</b>: todos los cambios de una tarea viven juntos. El <span class="k">clustering</span> <b>fecha_cambio DESC</b> los guarda del más nuevo al más viejo, así que el <code>SELECT … WHERE folio = ?</code> los lee ya ordenados, sin <code>ORDER BY</code>. <b>cambio_id</b> (TIMEUUID) evita que dos cambios del mismo instante se pisen.' },
  2: { elemento: 'Horas del empleado',
    ves: 'Cada barra es un día de la quincena; el número grande es el total que imprime la función.',
    como: 'Tabla <code>horas_by_empleado</code>: partición <b>correo_empleado</b>, clustering <b>fecha DESC, registro_id</b>. El <code>WHERE correo_empleado = ? AND fecha &gt;= ? AND fecha &lt;= ?</code> es un <span class="k">rango sobre la primera clustering key</span>: Cassandra corta un pedazo continuo de la partición. <code>ORDER BY fecha ASC</code> la lee al revés de como está guardada (DESC), y eso sí se permite.' },
  3: { elemento: 'Horas para facturar',
    ves: 'El total es horas × tarifa de las filas facturables; lo gris no se le cobra al cliente.',
    como: 'Tabla <code>horas_by_proyecto_mes</code> con <span class="k">partición compuesta</span> <b>(nombre_proyecto, mes)</b>: cada mes de cada proyecto es su propia partición, así ninguna crece sin límite y la consulta del mes lee solo una. Clustering <b>fecha ASC</b>: los registros salen del día 1 al 30. La función suma <b>horas × tarifa_hora</b> solo de las filas <b>facturables</b>.' },
  4: { elemento: 'Actividad reciente',
    ves: 'El feed lee la partición del proyecto desde arriba y se detiene en el evento 30.',
    como: 'Tabla <code>actividad_by_proyecto</code>: partición <b>nombre_proyecto</b>, clustering <b>fecha DESC, hora DESC, folio</b>. Como los eventos ya están guardados del más nuevo al más viejo, <span class="k">LIMIT 30</span> se queda justo con los 30 más recientes sin ordenar nada.' },
  5: { elemento: 'Actividad del día',
    ves: 'El día de la mañana a la tarde; las flechas son los cambios de etapa del tablero.',
    como: 'Misma tabla que la opción 4: una tabla sirve a dos consultas porque las dos leen la partición del proyecto. Aquí el <code>WHERE nombre_proyecto = ? AND fecha = ?</code> fija también la <span class="k">primera clustering key</span>, y <code>ORDER BY fecha ASC, hora ASC</code> invierte el orden guardado para leer el día de la mañana a la noche.' },
  6: { elemento: 'Tareas cerradas',
    ves: 'Cada fila compara las horas estimadas contra las reales de una tarea cerrada.',
    como: 'Tabla <code>tareas_cerradas_by_empleado_mes</code>: <span class="k">partición compuesta</span> <b>(correo_empleado, mes)</b>, clustering <b>fecha_cierre DESC, folio</b>. Con el correo y el mes se llega a una sola partición con las tareas que esa persona cerró, de la más reciente a la más vieja.' },
  7: { elemento: 'Reportes semanales',
    ves: 'La línea es el % de avance de cada reporte semanal; el color del punto es su estado.',
    como: 'Tabla <code>reportes_by_proyecto</code>: partición <b>nombre_proyecto</b>, clustering <b>fecha_reporte DESC</b>. El <code>WHERE … AND fecha_reporte &gt;= ? AND fecha_reporte &lt;= ?</code> es un <span class="k">rango sobre la clustering key</span>: los reportes de esas semanas están uno junto al otro en la partición.' },
  8: { elemento: 'Hitos',
    ves: 'Cada marca es un hito alcanzado, con lo que se le factura al cliente al llegar ahí.',
    como: 'Tabla <code>hitos_by_proyecto</code>: partición <b>nombre_proyecto</b>, clustering <b>fecha_alcanzado ASC, hito</b>. Los hitos salen en el orden en que se alcanzaron; <b>hito</b> en la llave evita que dos del mismo día se pisen.' },
  9: { elemento: 'Ficha del proyecto',
    ves: 'Todo sale de UN documento; los recuadros verdes son sus documentos embebidos.',
    como: '<code>db.proyectos.find_one({"nombre": …})</code> sobre la colección <b>proyectos</b>, con el <span class="k">índice único</span> en <b>nombre</b>: Mongo va directo al documento. Cliente (con su contacto), líder y configuración están <span class="k">embebidos</span>, por eso la ficha completa sale en una sola lectura. La proyección quita <b>_id</b> y <b>plantilla</b>.' },
  10: { elemento: 'Tablero por etapa',
    ves: 'Cada columna es una llamada a la opción 10 con su etapa; arriba va la prioridad más alta.',
    como: '<code>db.tareas.find({"proyecto.nombre": …, "etapa": …}).sort(prioridad -1, fecha_limite 1)</code>. El <span class="k">índice compuesto</span> pone primero los campos de igualdad (proyecto y etapa) y luego los del orden (prioridad y fecha límite): las tareas salen ya ordenadas y Mongo no ordena en memoria.' },
  11: { elemento: 'Vencidas',
    ves: 'Los días de atraso se cuentan contra la fecha de la consulta.',
    como: '<code>find({"proyecto.nombre": …, "cerrada": false, "fecha_limite": {"$lt": fecha}})</code>. El <span class="k">índice compuesto</span> (proyecto, cerrada, fecha_limite) sirve a las dos igualdades y luego al <span class="k">rango</span> <code>$lt</code>. <code>.sort("fecha_limite", 1)</code> pone primero la que venció hace más.' },
  12: { elemento: 'Buscador',
    ves: 'La barra es la relevancia (textScore) que Mongo le dio a cada tarea.',
    como: '<code>$text</code> con <code>$search</code> en español sobre el <span class="k">índice de texto</span> de título y descripción: «factura» también encuentra «facturas» y «facturación». <code>{"$meta": "textScore"}</code> trae la relevancia y el <code>.sort()</code> la usa para ordenar de la más relevante a la menos.' },
  13: { elemento: 'Avance por etapa',
    ves: 'Cada barra es un documento que dejó el $group: una etapa con su total de tareas.',
    como: 'Pipeline de agregación: <code>$match</code> con <b>proyecto.nombre</b> → <code>$group</code> con <b>_id: "$etapa"</b>, <b>total_tareas: {$sum: 1}</b> y <b>horas_estimadas: {$sum: "$horas_estimadas"}</b> → <code>$sort</code> con <b>total_tareas: -1</b>. El <span class="k">$match va primero</span> para trabajar con menos documentos, y usa el índice que empieza por <b>proyecto.nombre</b>.' },
  14: { elemento: 'Proyectos arriba del 80 %',
    ves: 'La raya punteada es el 80 %: solo pasan los proyectos que la rebasan.',
    como: '<code>$match</code> (cliente, activo y horas &gt; 0) → <code>$group</code> por <b>proyecto.nombre</b> sumando estimadas y registradas → <code>$project</code> calcula <b>porcentaje_consumido</b> = registradas ÷ estimadas × 100 → segundo <code>$match</code> con <b>&gt; 80</b> → <code>$sort</code> con <b>-1</b>. El primer $match usa el <span class="k">índice compuesto</span> (cliente, activo).' },
  15: { elemento: 'Carga por empleado',
    ves: 'El más cargado va arriba; una tarea compartida cuenta para cada persona gracias a $unwind.',
    como: '<code>$match</code> (proyecto y <b>cerrada: false</b>) → <code>$unwind</code> de <b>"$asignados"</b>: una tarea con dos personas se vuelve dos filas → <code>$group</code> por <b>_id: "$asignados.nombre"</b> contando tareas y sumando horas → <code>$sort</code> con <b>horas_pendientes: -1</b>.' },
  16: { elemento: 'Plantillas',
    ves: 'Cada proyecto del tipo de servicio con su plantilla embebida y sus tareas base.',
    como: '<code>db.proyectos.find({"tipo_servicio": …})</code> con el <span class="k">índice sencillo</span> en <b>tipo_servicio</b>. La <b>plantilla</b> (descripción, semanas y tareas base) está <span class="k">embebida</span> en cada proyecto, así que viene en el mismo documento.' },
  17: { elemento: 'Dependencias',
    ves: 'Izquierda: lo que tiene que terminarse antes. Derecha: lo que se atrasa si esta se atrasa.',
    como: '<code>eq(folio, $folio)</code> entra al grafo por el <span class="k">índice hash</span> de <b>folio</b>. <code>@recurse(depth: 5)</code> sigue <b>DEPENDE_DE</b> hacia abajo (lo que va antes) y <b>~DEPENDE_DE</b> al revés (las que se afectan), que existe gracias a <span class="k">@reverse</span>; las afectadas filtran las que no están terminadas. <b>~ASIGNADO_A</b> trae a los asignados.' },
  18: { elemento: 'Candidatos',
    ves: 'Arriba lo que pide la tarea; abajo quien cumple TODOS los niveles, el menos cargado primero.',
    como: '<code>REQUIERE @facets</code> trae cada habilidad con su <span class="k">facet</span> <b>nivel_minimo</b>, y <code>~TIENE_HABILIDAD @facets</code> a quien la tiene con su <b>nivel</b>. <code>count(ASIGNADO_A @filter(NOT eq(estado, "Terminada")))</code> cuenta sus tareas abiertas. Python se queda con quien cumple todos los niveles y ordena por menos carga.' },
  19: { elemento: 'Cadena de mando',
    ves: 'Cada escalón es un salto por la relación REPORTA_A.',
    como: '<code>eq(correo, $correo)</code> usa el <span class="k">índice hash</span> de <b>correo</b>, y <code>@recurse(depth: 10)</code> sigue <b>REPORTA_A</b> de jefe en jefe hasta el director general.' },
  20: { elemento: 'Ruta más corta',
    ves: 'Cada flecha es una relación del grafo; la etiqueta dice cuál.',
    como: '<code>shortest(from: uid(A), to: uid(B))</code> busca el camino con menos saltos entre los dos empleados usando <b>ASIGNADO_A</b>, <b>DEPENDE_DE</b>, <b>MIEMBRO_DE</b> y sus reversas. Dgraph regresa el camino en <b>_path_</b> y los nodos en el bloque <b>camino</b>.' },
  21: { elemento: 'Reemplazo',
    ves: 'Las habilidades que comparte con quien sale, con el nivel de cada una (facet).',
    como: 'Bloques <code>var</code>: <b>H</b> = sus habilidades, <b>P</b> = los proyectos de sus tareas, <b>C</b> = quienes trabajan en esos proyectos. <code>n as count(TIENE_HABILIDAD @filter(uid(H)))</code> cuenta cuántas comparte cada uno, y <code>orderdesc: val(n)</code> pone primero al que comparte más.' },
  22: { elemento: 'Impacto en cadena',
    ves: 'Todas las tareas en riesgo, de la que vence primero a la última, con su proyecto y cliente.',
    como: '<code>le(fecha_limite, $limite)</code> usa el <span class="k">índice day</span>: <b>T</b> = sus tareas abiertas que vencen antes del límite. <code>@recurse</code> sobre <b>~DEPENDE_DE</b> junta en <b>D</b> todas las que dependen de ellas en cadena, y <code>uid(T, D)</code> une los dos grupos ordenados por fecha.' },
  23: { elemento: 'Mapa de clientes',
    ves: 'El círculo son los 10 km; en gris, los clientes cercanos sin proyecto activo.',
    como: '<code>near(ubicacion, [lon, lat], 10000)</code> usa el <span class="k">índice geo</span>: clientes a menos de 10,000 m de la oficina. <code>~PARA_CLIENTE @filter(eq(estado, "Activo"))</code> trae sus proyectos activos, y Python descarta a los que no tienen ninguno.' },
  24: { elemento: 'Proyectos dependientes',
    ves: 'Cada proyecto conectado espera tareas del de origen; el número dice cuántas.',
    como: '<code>allofterms(nombre, $palabras)</code> usa el <span class="k">índice term</span> de <b>nombre</b> para hallar el proyecto. Recorre <b>~PERTENECE_A</b> (sus tareas) → <b>~DEPENDE_DE</b> (las tareas que las esperan, <b>W</b>) → <b>PERTENECE_A</b> (sus proyectos, <b>X</b>). <code>NOT uid(O)</code> quita el de origen y <code>count</code> dice cuántas tareas esperan.' },
};

const BASES = {
  cassandra: { corta: 'cas', nombre: 'Cassandra', rango: '1 a 8',
    texto: 'Registros con fecha que se escriben todo el día. <span class="k">Una tabla por consulta</span>: la llave de partición junta lo que se lee junto y el clustering lo deja ordenado.' },
  mongo: { corta: 'mon', nombre: 'MongoDB', rango: '9 a 16',
    texto: 'Proyectos y tareas como documentos, con <span class="k">documentos embebidos</span>, seis índices y tres agregaciones.' },
  dgraph: { corta: 'dg', nombre: 'Dgraph', rango: '17 a 24',
    texto: 'Las relaciones como <span class="k">grafo</span>: quién reporta a quién, qué depende de qué y quién sabe qué.' },
};
// Lo que dice cada grupo del menú: qué consulta y qué base contesta cada parte
const GRUPOS = {
  'Proyectos y clientes': 'La ficha y el avance salen de <span class="k">MongoDB</span>, la actividad y los reportes de <span class="k">Cassandra</span>, y los clientes cercanos y los proyectos conectados de <span class="k">Dgraph</span>.',
  'Tareas': 'El tablero, las vencidas y el buscador en <span class="k">MongoDB</span>; el historial y las cerradas en <span class="k">Cassandra</span>; las dependencias y los candidatos en <span class="k">Dgraph</span>.',
  'Horas y facturación': 'Las horas por empleado y por mes y los hitos en <span class="k">Cassandra</span>; las horas consumidas contra las estimadas en <span class="k">MongoDB</span>.',
  'Personas y equipo': 'La carga pendiente en <span class="k">MongoDB</span>; la cadena de mando, la ruta, el reemplazo y el impacto en <span class="k">Dgraph</span>.',
};
const GLOBALES = ['proyecto', 'correo', 'folio', 'cliente'];
const ANCHAS = [10, 17];

// ---------------------------------------------------------------------------------------------------
// Utilidades
// ---------------------------------------------------------------------------------------------------
const $ = (s, r = document) => r.querySelector(s);
const e = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const MESES = ['ene', 'feb', 'mar', 'abr', 'may', 'jun', 'jul', 'ago', 'sep', 'oct', 'nov', 'dic'];
const dia = (iso) => { const [a, m, d] = String(iso).slice(0, 10).split('-'); return `${+d} ${MESES[+m - 1]} ${a}`; };
const diaCorto = (iso) => { const [, m, d] = String(iso).slice(0, 10).split('-'); return `${+d} ${MESES[+m - 1]}`; };
const hora = (iso) => String(iso).slice(11, 16);
const pesos = (n) => '$' + Number(n).toLocaleString('es-MX', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const num = (n, d = 0) => Number(n).toLocaleString('es-MX', { maximumFractionDigits: d });
const vacio = (t) => `<p class="vacio">${e(t)}</p>`;
const nivel = (n) => `<span class="nivel" title="nivel ${n}">${[1, 2, 3, 4, 5].map((i) => `<i class="${i <= n ? 'si' : ''}"></i>`).join('')}</span>`;
const filas = (r) => r.consultas[0]?.filas || [];
const docs = (r) => r.consultas[0]?.docs || [];
const resp = (r) => r.consultas[0]?.respuesta || {};
const etqEstado = (s) => {
  const t = String(s || '').toLowerCase();
  const c = t.includes('termin') || t.includes('tiempo') ? 'mon' : t.includes('riesgo') || t.includes('revis') ? 'ambar' : t.includes('atras') ? 'rojo' : '';
  return `<span class="etq ${c}">${e(s)}</span>`;
};

// ---------------------------------------------------------------------------------------------------
// Cómo se pinta cada opción
// ---------------------------------------------------------------------------------------------------
const PINTA = {
  1: (r) => {
    const f = filas(r);
    if (!f.length) return vacio('Esa tarea no tiene cambios registrados.');
    return `<ol class="linea">${f.map((x, j) => `<li style="--j:${j}"><time>${dia(x.fecha_cambio)} · ${hora(x.fecha_cambio)}</time>
      <div class="fila"><span class="etq cas">${e(x.campo_modificado)}</span><span>${e(x.valor_anterior)}</span><span class="flecha">→</span><b>${e(x.valor_nuevo)}</b></div>
      <small class="sub">por ${e(x.empleado)}</small></li>`).join('')}</ol>`;
  },
  2: (r) => {
    const f = filas(r);
    if (!f.length) return vacio('Sin horas en esas fechas.');
    const total = f.reduce((s, x) => s + x.horas, 0);
    return `<div class="grande">${num(total, 1)} h<small>${f.length} registros</small></div>${columnasPorDia(f, (x) => x.facturable)}
      <div class="leyenda"><span><i></i>facturable</span><span><i class="gris"></i>no facturable</span></div>`;
  },
  3: (r) => {
    const f = filas(r);
    if (!f.length) return vacio('Sin horas de ese proyecto en ese mes.');
    const total = f.filter((x) => x.facturable).reduce((s, x) => s + x.horas * x.tarifa_hora, 0);
    const hf = f.filter((x) => x.facturable).reduce((s, x) => s + x.horas, 0);
    return `<div class="grande">${pesos(total)}<small>a facturar</small></div>
      <div class="sub">${num(hf, 1)} h facturables · ${num(f.reduce((s, x) => s + x.horas, 0) - hf, 1)} h no facturables · ${f.length} registros</div>
      ${columnasPorDia(f, (x) => x.facturable)}<div class="leyenda"><span><i></i>facturable</span><span><i class="gris"></i>no facturable</span></div>`;
  },
  4: (r) => {
    const f = filas(r);
    if (!f.length) return vacio('Ese proyecto no tiene actividad.');
    return `<div class="sub" style="margin-bottom:6px">${f.length} eventos, del más reciente al más viejo</div><ul class="lista">${f.map((x) => `<li>
      <div class="fila"><span class="mono">${diaCorto(x.fecha)} · ${hora(x.hora)}</span><span class="etq cas">${e(x.tipo_evento)}</span></div>
      <div><b>${e(x.tarea)}</b> <span class="sub">· ${e(x.empleado)}</span></div>${x.detalle ? `<small class="sub">${e(x.detalle)}</small>` : ''}</li>`).join('')}</ul>`;
  },
  5: (r) => {
    const f = filas(r);
    if (!f.length) return vacio('No hubo actividad ese día.');
    return `<ol class="linea">${f.map((x, j) => `<li style="--j:${j}"><time>${hora(x.hora)} · ${e(x.folio)}</time>
      <div class="fila"><span class="etq cas">${e(x.tipo_evento)}</span><b>${e(x.tarea)}</b></div>
      ${x.etapa_nueva ? `<div class="fila"><span class="etq">${e(x.etapa_anterior)}</span><span class="flecha">→</span><span class="etq mon">${e(x.etapa_nueva)}</span></div>` : ''}
      <small class="sub">${e(x.empleado)}</small></li>`).join('')}</ol>`;
  },
  6: (r) => {
    const f = filas(r);
    if (!f.length) return vacio('No cerró tareas ese mes.');
    const max = Math.max(...f.map((x) => Math.max(x.horas_estimadas, x.horas_reales)));
    return `<div class="grande">${f.length}<small>tareas cerradas</small></div><ul class="lista" style="margin-top:8px">${f.map((x, j) => `<li>
      <div class="fila"><span class="mono">${diaCorto(x.fecha_cierre)} · ${e(x.folio)}</span><b>${e(x.tarea)}</b></div><small class="sub">${e(x.proyecto)}</small>
      ${barra('estimadas', x.horas_estimadas, max, `${num(x.horas_estimadas)} h`, 'claro', j)}${barra('reales', x.horas_reales, max, `${num(x.horas_reales)} h`, 'cas', j)}</li>`).join('')}</ul>`;
  },
  7: (r) => {
    const f = [...filas(r)].reverse();
    if (!f.length) return vacio('Sin reportes en esas fechas.');
    const W = 360, H = 150, px = (i) => 18 + (i * (W - 36)) / Math.max(1, f.length - 1), py = (p) => H - 18 - (p * (H - 36)) / 100;
    const color = (s) => (/tiempo/i.test(s) ? 'var(--mon)' : /riesgo/i.test(s) ? '#d99a06' : /atras/i.test(s) ? '#b42318' : 'var(--cas)');
    const linea = f.map((x, i) => `${i ? 'L' : 'M'}${px(i).toFixed(1)} ${py(x.porcentaje_avance).toFixed(1)}`).join(' ');
    const ultimo = f[f.length - 1];
    return `<div class="grande">${ultimo.porcentaje_avance} %<small>último reporte · ${dia(ultimo.fecha_reporte)}</small></div>
      <svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;margin-top:8px" role="img" aria-label="Avance por semana">
        ${[0, 50, 100].map((p) => `<line x1="18" x2="${W - 18}" y1="${py(p)}" y2="${py(p)}" stroke="#eef1f5"/><text x="0" y="${py(p) + 4}" font-size="10" fill="#6a7282" font-family="Plex Mono">${p}</text>`).join('')}
        <path d="${linea}" fill="none" stroke="var(--cas)" stroke-width="2.5" pathLength="1" stroke-dasharray="1" stroke-dashoffset="1" style="animation:dibuja 1.2s ease forwards"/>
        ${f.map((x, i) => `<circle cx="${px(i)}" cy="${py(x.porcentaje_avance)}" r="4.5" fill="${color(x.estado)}" stroke="#fff" stroke-width="1.5"><title>${dia(x.fecha_reporte)} · ${x.porcentaje_avance}% · ${e(x.estado)}</title></circle>`).join('')}
      </svg><div class="fila" style="margin-top:4px">${etqEstado(ultimo.estado)}<span class="sub">${e(ultimo.comentario)} · ${e(ultimo.autor)}</span></div>`;
  },
  8: (r) => {
    const f = filas(r);
    if (!f.length) return vacio('Ese proyecto no ha alcanzado hitos.');
    const total = f.reduce((s, x) => s + x.monto_a_facturar, 0);
    return `<div class="grande">${pesos(total)}<small>${f.length} hitos facturables</small></div><ol class="linea" style="margin-top:12px">${f.map((x, j) => {
      const dif = Math.round((new Date(x.fecha_alcanzado) - new Date(x.fecha_planeada)) / 864e5);
      return `<li style="--j:${j}"><time>${dia(x.fecha_alcanzado)}</time><div class="fila"><b>${e(x.hito)}</b><span>${pesos(x.monto_a_facturar)}</span></div>
        <small class="sub">planeado para ${dia(x.fecha_planeada)} · ${dif === 0 ? 'a tiempo' : dif > 0 ? `${dif} días tarde` : `${-dif} días antes`}</small></li>`;
    }).join('')}</ol>`;
  },
  9: (r) => {
    const p = docs(r)[0];
    if (!p) return vacio('No existe un proyecto con ese nombre.');
    const c = p.cliente, cfg = p.configuracion;
    return `<div class="ficha"><div class="ficha-cabeza"><div><div class="mono">${e(p.codigo)}</div><b style="font-size:17px">${e(p.nombre)}</b></div>${etqEstado(p.activo ? 'Activo' : 'Terminado')}</div>
      <div class="fila"><span class="etq mon">${e(p.tipo_servicio)}</span><span class="sub">${dia(p.fecha_inicio)} → ${dia(p.fecha_fin)} · ${num(p.horas_presupuestadas)} h presupuestadas</span></div>
      <div class="embebidos">
        <div class="embebido"><span class="mono">cliente {…}</span><b>${e(c.nombre)}</b><br><span class="sub">RFC ${e(c.rfc)}</span></div>
        <div class="embebido"><span class="mono">cliente.contacto {…}</span>${e(c.contacto.nombre)}<br><span class="sub">${e(c.contacto.correo)}<br>${e(c.contacto.telefono)}</span></div>
        <div class="embebido"><span class="mono">lider {…}</span><b>${e(p.lider.nombre)}</b><br><span class="sub">${e(p.lider.empleado_id)}</span></div>
        <div class="embebido"><span class="mono">configuracion {…}</span>${cfg.facturable ? 'Facturable' : 'No facturable'} · ${pesos(cfg.tarifa_hora)}/h<br><span class="sub">${e(cfg.privacidad)}</span></div>
      </div><div><span class="mono">etapas [ ]</span><div class="chips" style="margin-top:4px">${p.etapas.map((x) => `<span class="etq">${e(x)}</span>`).join('')}</div></div></div>`;
  },
  11: (r) => {
    const d = docs(r), ref = new Date(r.valores.fecha);
    if (!d.length) return vacio('No hay tareas vencidas a esa fecha.');
    return `<div class="grande">${d.length}<small>tareas vencidas al ${dia(r.valores.fecha)}</small></div><ul class="lista" style="margin-top:6px">${d.map((t) => {
      const atraso = Math.round((ref - new Date(t.fecha_limite)) / 864e5);
      return `<li><div class="fila"><span class="mono">${e(t.folio)}</span><b>${e(t.titulo)}</b></div>
        <div class="fila"><span class="etq rojo">${atraso} días de atraso</span><span class="etq">${e(t.etapa)}</span><span class="sub">venció ${dia(t.fecha_limite)} · ${e(t.asignados.map((a) => a.nombre).join(', '))}</span></div></li>`;
    }).join('')}</ul>`;
  },
  12: (r) => {
    const d = docs(r);
    if (!d.length) return vacio('Ninguna tarea contiene esas palabras.');
    const max = Math.max(...d.map((t) => t.score));
    return `<div class="sub" style="margin-bottom:8px">${d.length} tareas, de la más relevante a la menos</div><ul class="lista">${d.map((t, j) => `<li>
      <div class="fila"><span class="mono">${e(t.folio)}</span><b>${e(t.titulo)}</b></div>
      <div class="fila"><span class="etq">${e(t.etapa)}</span><span class="sub">${e(t.asignados.map((a) => a.nombre).join(', '))}</span></div>
      ${barra('relevancia', t.score, max, num(t.score, 2), '', j)}</li>`).join('')}</ul>`;
  },
  13: (r) => {
    const d = docs(r);
    if (!d.length) return vacio('Ese proyecto no tiene tareas.');
    const max = Math.max(...d.map((x) => x.total_tareas));
    const total = d.reduce((s, x) => s + x.total_tareas, 0);
    return `<div class="grande">${total}<small>tareas en ${d.length} etapas</small></div><div class="barras" style="margin-top:12px">${d.map((x, j) =>
      barra(x._id, x.total_tareas, max, `${x.total_tareas} tareas · ${num(x.horas_estimadas)} h`, '', j)).join('')}</div>`;
  },
  14: (r) => {
    const d = docs(r);
    if (!d.length) return vacio('Ningún proyecto activo de ese cliente pasa del 80 %.');
    return `<div class="barras" style="margin-top:14px">${d.map((x, j) => {
      const tope = Math.max(110, x.porcentaje_consumido + 5);
      return `<div class="barra con-marca"><div class="barra-texto"><span><b>${e(x.proyecto)}</b></span><span>${num(x.porcentaje_consumido, 1)} %</span></div>
        <div class="pista"><div class="relleno" style="width:${(x.porcentaje_consumido / tope) * 100}%;--j:${j}"></div>
        <div class="marca" style="left:${(80 / tope) * 100}%"><small>80 %</small></div></div>
        <small class="sub">${num(x.horas_registradas)} de ${num(x.horas_estimadas)} horas registradas</small></div>`;
    }).join('')}</div>`;
  },
  15: (r) => {
    const d = docs(r);
    if (!d.length) return vacio('No hay tareas abiertas.');
    const max = Math.max(...d.map((x) => x.horas_pendientes));
    return `<div class="barras">${d.map((x, j) => barra(x._id, x.horas_pendientes, max, `${num(x.horas_pendientes)} h · ${x.tareas_abiertas} tareas`, '', j)).join('')}</div>`;
  },
  16: (r) => {
    const d = docs(r);
    if (!d.length) return vacio('No hay proyectos de ese tipo de servicio.');
    return d.map((p) => {
      const pl = p.plantilla, max = Math.max(...pl.tareas_base.map((t) => t.horas_sugeridas));
      return `<div style="margin-bottom:14px"><b>${e(p.nombre)}</b><div class="sub">${e(pl.descripcion)} · ${pl.duracion_estimada_semanas} semanas</div>
        <div class="barras" style="margin-top:8px;gap:8px">${pl.tareas_base.map((t, j) => barra(`${t.titulo} · ${t.habilidad_requerida}`, t.horas_sugeridas, max, `${num(t.horas_sugeridas)} h`, 'claro', j)).join('')}</div></div>`;
    }).join('');
  },
  17: (r) => {
    const d = resp(r);
    if (!d.antes?.length) return vacio('No existe esa tarea.');
    const raiz = d.antes[0];
    const arbol = (lista, rel) => (lista?.length ? `<ul>${lista.map((t) => `<li><span class="nodo"><span class="mono">${e(t.folio)}</span><b>${e(t.titulo)}</b>${etqEstado(t.estado)}
      <span class="sub">vence ${diaCorto(t.fecha_limite)} · ${e((t['~ASIGNADO_A'] || []).map((a) => a.nombre).join(', ') || 'sin asignar')}</span></span>${arbol(t[rel], rel)}</li>`).join('')}</ul>` : '');
    const antes = arbol(raiz.DEPENDE_DE, 'DEPENDE_DE'), despues = arbol(d.afectadas?.[0]?.['~DEPENDE_DE'], '~DEPENDE_DE');
    return `<div class="fila" style="margin-bottom:10px"><span class="etq dg">${e(raiz.folio)}</span><b>${e(raiz.titulo)}</b>${etqEstado(raiz.estado)}</div>
      <div class="dos"><div><h4>Tiene que terminarse antes · DEPENDE_DE</h4><div class="arbol">${antes || vacio('No depende de nada.')}</div></div>
      <div><h4>Se afectan si se retrasa · ~DEPENDE_DE</h4><div class="arbol">${despues || vacio('Ninguna tarea abierta depende de ella.')}</div></div></div>`;
  },
  18: (r) => {
    const t = resp(r).tarea?.[0];
    if (!t) return vacio('No existe esa tarea.');
    let candidatos = null; const niveles = {};
    for (const h of t.REQUIERE || []) {
      const cumplen = {};
      for (const p of h['~TIENE_HABILIDAD'] || []) {
        if (p['~TIENE_HABILIDAD|nivel'] >= h['REQUIERE|nivel_minimo']) { cumplen[p.nombre] = p; (niveles[p.nombre] ||= []).push([h.nombre, p['~TIENE_HABILIDAD|nivel']]); }
      }
      candidatos = candidatos === null ? cumplen : Object.fromEntries(Object.entries(candidatos).filter(([n]) => n in cumplen));
    }
    const lista = Object.values(candidatos || {}).sort((a, b) => a.tareas_abiertas - b.tareas_abiertas);
    return `<div class="chips" style="margin-bottom:10px">${(t.REQUIERE || []).map((h) => `<span class="etq dg">${e(h.nombre)} ≥ ${h['REQUIERE|nivel_minimo']}</span>`).join('')}</div>
      ${lista.length ? `<ul class="lista">${lista.map((p) => `<li><div class="fila"><b>${e(p.nombre)}</b><span class="sub">${e(p.puesto)}</span></div>
        <div class="fila">${niveles[p.nombre].map(([h, n]) => `<span class="sub">${e(h)} ${nivel(n)}</span>`).join('')}<span class="etq">${p.tareas_abiertas} tareas abiertas</span></div></li>`).join('')}</ul>` : vacio('Nadie cumple todos los niveles.')}`;
  },
  19: (r) => {
    let p = resp(r).cadena_de_mando?.[0];
    if (!p) return vacio('No existe ese empleado.');
    const pasos = [];
    while (p) { pasos.push(p); p = p.REPORTA_A; }
    return `<ul class="escalera">${pasos.map((x, j) => `<li style="--j:${j};margin-left:${j * 22}px">${j ? '<span class="mono">↳ REPORTA_A</span>' : ''}
      <span class="caja-persona"><b>${e(x.nombre)}</b> <span class="sub">${e(x.puesto)}</span></span></li>`).join('')}</ul>`;
  },
  20: (r) => {
    const d = resp(r);
    if (!d._path_?.length) return vacio('No hay un camino entre los dos.');
    const detalle = Object.fromEntries(d.camino.map((n) => [n.uid, n]));
    let paso = d._path_[0], rel = null; const salida = [];
    for (;;) {
      const n = detalle[paso.uid];
      if (rel) salida.push(`<span class="salto"><span>${e(rel)}</span><span>→</span></span>`);
      salida.push(n.folio ? `<span class="paso tarea-paso" style="--j:${salida.length}"><span class="mono">${e(n.folio)}</span> ${e(n.titulo)}</span>` : `<span class="paso" style="--j:${salida.length}"><b>${e(n.nombre)}</b></span>`);
      const sig = Object.keys(paso).filter((k) => k !== 'uid' && k !== '_weight_');
      if (!sig.length) break;
      rel = sig[0]; paso = paso[rel];
    }
    return `<div class="grande">${d._path_[0]._weight_}<small>saltos</small></div><div class="ruta" style="margin-top:12px">${salida.join('')}</div>`;
  },
  21: (r) => {
    const d = resp(r).reemplazos || [];
    if (!d.length) return vacio('Nadie comparte habilidades con esa persona.');
    return `<ul class="lista">${d.map((p) => `<li><div class="fila"><b>${e(p.nombre)}</b><span class="sub">${e(p.puesto)}</span><span class="etq dg">${p.habilidades_en_comun} en común</span></div>
      <div class="fila">${p.TIENE_HABILIDAD.map((h) => `<span class="sub">${e(h.nombre)} ${nivel(h['TIENE_HABILIDAD|nivel'])}</span>`).join('')}</div></li>`).join('')}</ul>`;
  },
  22: (r) => {
    const d = resp(r).en_riesgo || [];
    if (!d.length) return vacio('No deja tareas en riesgo.');
    return `<div class="grande">${d.length}<small>tareas en riesgo</small></div><ul class="lista" style="margin-top:6px">${d.map((t) => `<li>
      <div class="fila"><span class="mono">${diaCorto(t.fecha_limite)} · ${e(t.folio)}</span><b>${e(t.titulo)}</b>${etqEstado(t.estado)}</div>
      <small class="sub">${e(t.PERTENECE_A.nombre)} · ${e(t.PERTENECE_A.PARA_CLIENTE.nombre)}</small></li>`).join('')}</ul>`;
  },
  23: (r) => {
    const d = resp(r).cercanos || [];
    const lon0 = +r.valores.longitud, lat0 = +r.valores.latitud, R = 120, C = 150;
    const kmLat = 111.32, kmLon = 111.32 * Math.cos((lat0 * Math.PI) / 180);
    const pt = (lon, lat) => [C + (((lon - lon0) * kmLon) / 10) * R, C - (((lat - lat0) * kmLat) / 10) * R];
    const activos = d.filter((c) => c['~PARA_CLIENTE']);
    return `<svg class="mapa" viewBox="0 0 300 300" role="img" aria-label="Clientes a menos de 10 km de la oficina">
      <circle cx="${C}" cy="${C}" r="${R}" fill="var(--dg-s)" stroke="var(--dg)" stroke-width="1.5"/>
      <circle cx="${C}" cy="${C}" r="${R / 2}" fill="none" stroke="var(--dg)" stroke-dasharray="3 4" opacity=".5"/>
      <text x="${C + 4}" y="${C - R - 5}">10 km</text><text x="${C + 4}" y="${C - R / 2 - 4}">5 km</text>
      <rect x="${C - 6}" y="${C - 6}" width="12" height="12" rx="2" fill="var(--ink)"/><text x="${C + 10}" y="${C + 16}">oficina</text>
      ${d.map((c, j) => { const [x, y] = pt(...c.ubicacion.coordinates); const a = !!c['~PARA_CLIENTE'];
        return `<g style="animation:entra .4s both;animation-delay:${j * 120}ms"><circle cx="${x}" cy="${y}" r="7" fill="${a ? 'var(--dg)' : '#b9c0cc'}" stroke="#fff" stroke-width="2"/><text x="${x + 10}" y="${y + 4}">${e(c.nombre)}</text></g>`; }).join('')}
    </svg><ul class="lista" style="margin-top:6px">${activos.map((c) => `<li><div class="fila"><b>${e(c.nombre)}</b><span class="sub">${e(c.industria)}</span></div>
      <div class="chips">${c['~PARA_CLIENTE'].map((p) => `<span class="etq dg">${e(p.codigo)} · ${e(p.nombre)}</span>`).join('')}</div></li>`).join('') || vacio('Ningún cliente cercano tiene proyectos activos.')}</ul>`;
  },
  24: (r) => {
    const d = resp(r);
    const origen = (d.origen || []).map((p) => p.nombre).join(', ');
    if (!origen) return vacio('No hay un proyecto con esas palabras.');
    const c = d.conectados || [];
    return `<div class="fila"><span class="mono">origen</span><b>${e(origen)}</b></div>
      ${c.length ? `<ul class="lista" style="margin-top:8px">${c.map((p) => `<li><div class="fila"><span class="mono">${e(p.codigo)}</span><b>${e(p.nombre)}</b></div>
        <div class="fila"><span class="etq dg">${p.tareas_que_esperan} tareas esperan</span><span class="sub">${e(p.PARA_CLIENTE.nombre)}</span></div></li>`).join('')}</ul>` : vacio('Ningún otro proyecto depende de este.')}`;
  },
};

function barra(texto, valor, max, etiqueta, clase, j) {
  return `<div class="barra"><div class="barra-texto"><span>${e(texto)}</span><span>${e(etiqueta)}</span></div>
    <div class="pista"><div class="relleno ${clase}" style="width:${max ? (valor / max) * 100 : 0}%;--j:${j || 0}"></div></div></div>`;
}

function columnasPorDia(f, esFacturable) {
  const dias = {};
  for (const x of f) {
    const d = String(x.fecha).slice(0, 10);
    dias[d] ||= { si: 0, no: 0 };
    dias[d][esFacturable(x) ? 'si' : 'no'] += x.horas;
  }
  const lista = Object.entries(dias).sort(([a], [b]) => a.localeCompare(b));
  const max = Math.max(...lista.map(([, v]) => v.si + v.no));
  return `<div class="columnas">${lista.map(([d, v], j) => {
    const alto = ((v.si + v.no) / max) * 100;
    return `<div class="col" title="${dia(d)}: ${num(v.si + v.no, 1)} h"><small>${+d.slice(8)}</small>
      <em style="bottom:calc(${alto}% + 2px)">${num(v.si + v.no, 1)}</em>
      ${v.si ? `<div class="seg" style="height:${(v.si / max) * 100}%;--j:${j}"></div>` : ''}${v.no ? `<div class="seg gris" style="height:${(v.no / max) * 100}%;--j:${j}"></div>` : ''}</div>`;
  }).join('')}</div>`;
}

// ---------------------------------------------------------------------------------------------------
// La consulta, legible y dentro de cada tarjeta: lo mismo que hace el model.py, con los valores que pide resaltados.
// {nombre} se cambia por el valor que tiene la tarjeta en ese momento.
// ---------------------------------------------------------------------------------------------------
const CONSULTA = {
  1: "SELECT fecha_cambio, campo_modificado, valor_anterior, valor_nuevo, empleado\nFROM cambios_by_tarea\nWHERE folio = '{folio}'",
  2: "SELECT fecha, proyecto, tarea, horas, descripcion, facturable\nFROM horas_by_empleado\nWHERE correo_empleado = '{correo}' AND fecha >= '{desde}' AND fecha <= '{hasta}'\nORDER BY fecha ASC",
  3: "SELECT fecha, empleado, tarea, horas, facturable, tarifa_hora\nFROM horas_by_proyecto_mes\nWHERE nombre_proyecto = '{proyecto}' AND mes = '{mes}'",
  4: "SELECT fecha, hora, tipo_evento, tarea, empleado, detalle\nFROM actividad_by_proyecto\nWHERE nombre_proyecto = '{proyecto}'\nLIMIT 30",
  5: "SELECT hora, folio, tipo_evento, tarea, etapa_anterior, etapa_nueva, empleado\nFROM actividad_by_proyecto\nWHERE nombre_proyecto = '{proyecto}' AND fecha = '{fecha}'\nORDER BY fecha ASC, hora ASC",
  6: "SELECT fecha_cierre, folio, tarea, proyecto, horas_estimadas, horas_reales\nFROM tareas_cerradas_by_empleado_mes\nWHERE correo_empleado = '{correo}' AND mes = '{mes}'",
  7: "SELECT fecha_reporte, estado, porcentaje_avance, comentario, autor\nFROM reportes_by_proyecto\nWHERE nombre_proyecto = '{proyecto}' AND fecha_reporte >= '{desde}' AND fecha_reporte <= '{hasta}'",
  8: "SELECT fecha_alcanzado, hito, fecha_planeada, monto_a_facturar\nFROM hitos_by_proyecto\nWHERE nombre_proyecto = '{proyecto}'",
  9: 'db.proyectos.find_one(\n  {"nombre": "{proyecto}"},\n  {"_id": 0, "plantilla": 0})',
  10: 'db.tareas.find({"proyecto.nombre": "{proyecto}", "etapa": "{etapa}"})\n  .sort([("prioridad", -1), ("fecha_limite", 1)])',
  11: 'db.tareas.find({"proyecto.nombre": "{proyecto}", "cerrada": False,\n               "fecha_limite": {"$lt": {fecha}}})\n  .sort("fecha_limite", 1)',
  12: 'db.tareas.find({"proyecto.nombre": "{proyecto}",\n               "$text": {"$search": "{palabras}", "$language": "spanish"}})\n  .sort([("score", {"$meta": "textScore"})])',
  13: 'db.tareas.aggregate([\n  {"$match": {"proyecto.nombre": "{proyecto}"}},\n  {"$group": {"_id": "$etapa", "total_tareas": {"$sum": 1}, "horas_estimadas": {"$sum": "$horas_estimadas"}}},\n  {"$sort": {"total_tareas": -1}}])',
  14: 'db.tareas.aggregate([\n  {"$match": {"proyecto.cliente": "{cliente}", "proyecto.activo": True, "horas_estimadas": {"$gt": 0}}},\n  {"$group": {"_id": "$proyecto.nombre", ...sumas de horas}},\n  {"$project": {"porcentaje_consumido": registradas ÷ estimadas × 100}},\n  {"$match": {"porcentaje_consumido": {"$gt": 80}}},\n  {"$sort": {"porcentaje_consumido": -1}}])',
  15: 'db.tareas.aggregate([\n  {"$match": {"proyecto.nombre": "{proyecto}", "cerrada": False}},\n  {"$unwind": "$asignados"},\n  {"$group": {"_id": "$asignados.nombre", "tareas_abiertas": {"$sum": 1}, "horas_pendientes": {"$sum": "$horas_estimadas"}}},\n  {"$sort": {"horas_pendientes": -1}}])',
  16: 'db.proyectos.find(\n  {"tipo_servicio": "{tipo}"},\n  {"nombre": 1, "etapas": 1, "plantilla": 1, "_id": 0})',
  17: 'antes(func: eq(folio, "{folio}")) @recurse(depth: 5) { … DEPENDE_DE }\nafectadas(func: eq(folio, "{folio}")) @recurse(depth: 5) {\n  … ~DEPENDE_DE @filter(NOT eq(estado, "Terminada")) }',
  18: 'tarea(func: eq(folio, "{folio}")) {\n  REQUIERE @facets { nombre\n    ~TIENE_HABILIDAD @facets { nombre puesto\n      tareas_abiertas: count(ASIGNADO_A @filter(NOT eq(estado, "Terminada"))) } } }',
  19: 'cadena_de_mando(func: eq(correo, "{correo}")) @recurse(depth: 10) {\n  nombre puesto REPORTA_A }',
  20: 'A as var(func: eq(correo, "{correo}"))\nB as var(func: eq(correo, "{correo_b}"))\nruta as shortest(from: uid(A), to: uid(B)) {\n  ASIGNADO_A ~ASIGNADO_A DEPENDE_DE ~DEPENDE_DE MIEMBRO_DE ~MIEMBRO_DE }',
  21: 'var(func: eq(correo, "{correo}")) { H as TIENE_HABILIDAD  ASIGNADO_A { P as PERTENECE_A } }\nvar(func: uid(P)) { ~PERTENECE_A { C as ~ASIGNADO_A } }\nvar(func: uid(C)) { n as count(TIENE_HABILIDAD @filter(uid(H))) }\nreemplazos(func: uid(C), orderdesc: val(n)) @filter(gt(val(n), 0)) { … }',
  22: 'var(func: eq(correo, "{correo}")) {\n  T as ASIGNADO_A @filter(NOT eq(estado, "Terminada") AND le(fecha_limite, "{limite}")) }\nvar(func: uid(T)) @recurse(depth: 5) { D as ~DEPENDE_DE @filter(NOT eq(estado, "Terminada")) }\nen_riesgo(func: uid(T, D), orderasc: fecha_limite) { … }',
  23: 'cercanos(func: near(ubicacion, [{longitud}, {latitud}], 10000)) @filter(type(Cliente)) {\n  nombre industria ubicacion\n  ~PARA_CLIENTE @filter(eq(estado, "Activo")) { codigo nombre } }',
  24: 'O as var(func: allofterms(nombre, "{palabras}")) @filter(type(Proyecto)) {\n  ~PERTENECE_A { W as ~DEPENDE_DE @filter(NOT eq(estado, "Terminada")) { X as PERTENECE_A } } }\nconectados(func: uid(X)) @filter(NOT uid(O)) {\n  codigo nombre tareas_que_esperan: count(~PERTENECE_A @filter(uid(W))) }',
};

function valoresDe(n) {
  const op = CAT.opciones[n], v = {};
  for (const p of op.params) v[p.nombre] = (GLOBALES.includes(p.nombre) ? valorGlobal(p.nombre) : $(`#p-${n}-${p.nombre}`)?.value) || p.defecto;
  if (n === 10) v.etapa = 'cada columna';
  return v;
}

function loQueUsa(op) {
  if (op.base === 'cassandra') {
    const particion = op.llave.startsWith('(') ? op.llave.slice(0, op.llave.indexOf(')') + 1) : op.llave.split(',')[0];
    return `<span class="usa">Partición <b>${e(particion)}</b></span><span class="usa">Clustering <b>${e(op.orden || op.llave.split(',').slice(1).join(','))}</b></span>`;
  }
  if (op.base === 'mongo') {
    const partes = op.indice_comentario.split('·').map((x) => x.trim());
    return `<span class="usa">${e(partes[0])} · <b>${e((partes[1] || '').toLowerCase())}</b></span>`;
  }
  return op.esquema.map((x) => { const [atr, resto] = x.texto.split(':'); const m = resto.match(/@index\((\w+)\)|@reverse/);
    return `<span class="usa">${e(atr)} <b>${e(m ? (m[1] || '@reverse') : 'relación')}</b></span>`; }).join('');
}

function tiraConsulta(n) {
  const v = valoresDe(n);
  const html = e(CONSULTA[n]).replace(/\{(\w+)\}/g, (_, k) => `<mark>${e(v[k] ?? k)}</mark>`);
  return `<div class="tira-titulo">La consulta</div><pre class="tira">${html}</pre><div class="usa-fila">${loQueUsa(CAT.opciones[n])}</div>`;
}

// ---------------------------------------------------------------------------------------------------
// Tarjetas, parámetros y llamadas
// ---------------------------------------------------------------------------------------------------
let CAT = null;
const RESULTADOS = {};

function valorGlobal(nombre) { return $(`#f-${nombre}`)?.value; }

function campoLocal(n, p) {
  const id = `p-${n}-${p.nombre}`;
  let control;
  if (['desde', 'hasta', 'fecha', 'limite'].includes(p.nombre)) control = `<input type="date" id="${id}" value="${e(p.defecto)}">`;
  else if (p.nombre === 'mes') control = `<input type="month" id="${id}" value="${e(p.defecto)}">`;
  else if (p.nombre === 'tipo') control = `<select id="${id}">${CAT.listas.tipos.map((t) => `<option ${t === p.defecto ? 'selected' : ''}>${e(t)}</option>`).join('')}</select>`;
  else if (p.nombre === 'correo_b') control = `<select id="${id}">${CAT.listas.empleados.map((x) => `<option value="${e(x.correo)}" ${x.correo === p.defecto ? 'selected' : ''}>${e(x.nombre)}</option>`).join('')}</select>`;
  else if (p.nombre === 'longitud' || p.nombre === 'latitud') control = `<input type="number" step="any" id="${id}" value="${e(p.defecto)}">`;
  else control = `<input type="text" id="${id}" value="${e(p.defecto)}">`;
  return `<label class="param"><span>${e(p.etiqueta)}</span>${control}</label>`;
}

function tarjeta(n, i) {
  const op = CAT.opciones[n], b = BASES[op.base], req = REQ[n];
  const locales = n === 10 ? [] : op.params.filter((p) => !GLOBALES.includes(p.nombre));
  return `<article class="card ${b.corta} tarjeta ${ANCHAS.includes(n) ? 'ancha' : ''}" id="op-${n}" style="--i:${i}">
    <div class="tarjeta-cabeza"><button class="num ${b.corta}" data-req="${n}" aria-label="Opción ${n}: ver el requerimiento">${n}</button>
      <div><h3>${e(req.elemento)}</h3><div class="menu">${e(op.menu)}</div></div></div>
    ${locales.length ? `<div class="params">${locales.map((p) => campoLocal(n, p)).join('')}</div>` : ''}
    <div class="consulta-tarjeta" id="tira-${n}">${tiraConsulta(n)}</div>
    <div class="vista" id="vista-${n}"><div class="cargando"><i></i><i></i><i></i></div></div>
    <div class="ves"><span>${e(req.ves)}</span><button class="ver" data-req="${n}">código completo</button></div>
  </article>`;
}

function valores(n) {
  const op = CAT.opciones[n], q = new URLSearchParams();
  for (const p of op.params) {
    const v = GLOBALES.includes(p.nombre) ? valorGlobal(p.nombre) : $(`#p-${n}-${p.nombre}`)?.value;
    if (v) q.set(p.nombre, v);
  }
  return q;
}

async function pedir(n, q) {
  const res = await fetch(`/api/opcion/${n}?${q}`);
  const datos = await res.json();
  if (!res.ok) throw new Error(datos.error || `Error ${res.status}`);
  return datos;
}

async function correr(n) {
  const vista = $(`#vista-${n}`);
  vista.innerHTML = '<div class="cargando"><i></i><i></i><i></i></div>';
  $(`#tira-${n}`).innerHTML = tiraConsulta(n);
  try {
    if (n === 10) return await correrTablero();
    const r = await pedir(n, valores(n));
    RESULTADOS[n] = [r];
    vista.innerHTML = PINTA[n](r);
  } catch (err) {
    const apagada = /connect|refused|Unable|timed out|ServerSelection/i.test(err.message);
    vista.innerHTML = apagada ? `<p class="vacio">La base está apagada o vacía. Prende las bases y corre <code>populate.py poblar</code>; luego recarga.</p>` : `<p class="error">${e(err.message)}</p>`;
  }
}

async function correrTablero() {
  const etapas = CAT.listas.etapas;
  const res = await Promise.all(etapas.map((etapa) => pedir(10, new URLSearchParams({ proyecto: valorGlobal('proyecto'), etapa }))));
  RESULTADOS[10] = res;
  $('#vista-10').innerHTML = `<div class="tablero">${res.map((r, k) => {
    const d = docs(r);
    return `<div class="columna-tablero"><h4>${e(etapas[k])}<span>${d.length}</span></h4><div class="lista-tareas">${d.map((t, j) => `<div class="tarea" style="--j:${j}">
      <div class="fila" style="justify-content:space-between"><span class="mono">${e(t.folio)}</span><span class="prio" title="prioridad ${t.prioridad}">${[1, 2, 3].map((i) => `<i class="${i <= t.prioridad ? 'si' : ''}"></i>`).join('')}</span></div>
      <b>${e(t.titulo)}</b><span class="sub">vence ${diaCorto(t.fecha_limite)} · ${num(t.horas_estimadas)} h</span>
      <span class="sub">${e(t.asignados.map((a) => a.nombre).join(', '))}</span></div>`).join('') || '<p class="vacio">Sin tareas</p>'}</div></div>`;
  }).join('')}</div>`;
}

// ---------------------------------------------------------------------------------------------------
// El modal del requerimiento
// ---------------------------------------------------------------------------------------------------
// El código tal cual está en el model.py: cada renglón con su número, y los comentarios (lo que explica qué es cada cosa) en otro color
function renglon(num, texto) {
  const t = String(texto);
  let html;
  if (t.trim().startsWith('#')) html = `<span class="cm">${e(t)}</span>`;
  else {
    const k = t.indexOf('  # ');
    html = k >= 0 ? `${e(t.slice(0, k))}<span class="cm">${e(t.slice(k))}</span>` : e(t);
  }
  return `<span class="r"><span class="ln">${num}</span><span class="tx">${html || ' '}</span></span>`;
}

function bloquesDeCodigo(op) {
  const esquema = op.codigo.filter((b) => b.que === 'SCHEMA').sort((a, b) => a.desde - b.desde);
  const otros = op.codigo.filter((b) => b.que !== 'SCHEMA');
  const vistas = [];
  if (esquema.length) {
    vistas.push(`<div class="archivo"><div class="archivo-cabeza"><code>${e(esquema[0].archivo)}</code><span>SCHEMA · líneas ${esquema.map((b) => b.desde).join(', ')}</span></div>
      <pre class="editor">${esquema.map((b) => renglon(b.desde, b.lineas[0])).join('')}</pre></div>`);
  }
  for (const b of otros) {
    vistas.push(`<div class="archivo"><div class="archivo-cabeza"><code>${e(b.archivo)}</code><span>${e(b.que)} · líneas ${b.desde}–${b.hasta}</span></div>
      <pre class="editor">${b.lineas.map((l, k) => renglon(b.desde + k, l)).join('')}</pre></div>`);
  }
  return vistas.join('');
}

function abrirReq(n) {
  const op = CAT.opciones[n], b = BASES[op.base], req = REQ[n], rs = RESULTADOS[n] || [];
  let extra = '';
  if (op.base === 'cassandra') {
    const particion = op.llave.startsWith('(') ? op.llave.slice(0, op.llave.indexOf(')') + 1) : op.llave.split(',')[0];
    extra = `<div class="usado">Partición: <span class="k">${e(particion)}</span> · tabla <code>${e(op.tabla)}</code></div>`;
  } else if (op.base === 'mongo') {
    const usados = [...new Set(rs.flatMap((r) => r.consultas.flatMap((c) => c.plan?.indices || [])))];
    if (usados.length) extra = `<div class="usado">Mongo dice que usó (explain): ${usados.map((u) => `<code>${e(u)}</code>`).join(' ')}</div>`;
  }
  const filasTotal = rs.flatMap((r) => r.consultas).reduce((s, c) => s + (c.filas || c.docs || []).length, 0);
  const ms = rs.reduce((s, r) => s + r.ms, 0);
  const corridas = rs.map((r) => Object.entries(r.valores).map(([k, v]) => `<code>${e(k)} = ${e(v)}</code>`).join(' ')).join('<br>');
  $('#modal-caja').innerHTML = `
    <div class="modal-cabeza ${b.corta}"><span class="num ${b.corta}">${n}</span>
      <div><div class="sello">Opción ${n} · ${b.nombre}</div><h2 id="modal-titulo">${e(op.menu)}</h2></div>
      <button class="cerrar" aria-label="Cerrar" data-cerrar>×</button></div>
    <div class="modal-cuerpo">
      <div class="bloque"><h3>Cómo lo resuelve</h3><p>${req.como}</p></div>
      <div class="bloque"><h3>El código, tal cual está en el proyecto</h3>${bloquesDeCodigo(op)}${extra}</div>
      ${rs.length ? `<div class="bloque"><h3>Se corrió con ${op.base !== 'dgraph' ? `· ${filasTotal} ${op.base === 'cassandra' ? 'filas' : 'documentos'}` : ''} · ${num(ms, 1)} ms</h3><div class="donde">${corridas}</div></div>
        <div class="bloque"><h3>Lo que imprime en la terminal (igual que main.py)</h3>
        ${rs.map((r) => `<pre class="terminal"><span class="prompt">Elige una consulta: ${n}</span>\n${e(r.salida)}</pre>`).join('')}</div>` : ''}
      <div class="bloque"><h3>Elemento del front</h3><p>${e(req.elemento)}. ${e(req.ves)}</p></div>
    </div>`;
  $('#modal').showModal();
}

// ---------------------------------------------------------------------------------------------------
// Arranque
// ---------------------------------------------------------------------------------------------------
function llenarFiltros() {
  const L = CAT.listas, d = Object.fromEntries(CAT.opciones[9].params.map((p) => [p.nombre, p.defecto]));
  const defectos = { proyecto: d.proyecto, cliente: CAT.opciones[14].params[0].defecto, correo: CAT.opciones[2].params[0].defecto, folio: CAT.opciones[1].params[0].defecto };
  $('#f-proyecto').innerHTML = L.proyectos.map((p) => `<option ${p === defectos.proyecto ? 'selected' : ''}>${e(p)}</option>`).join('');
  $('#f-cliente').innerHTML = L.clientes.map((c) => `<option ${c === defectos.cliente ? 'selected' : ''}>${e(c)}</option>`).join('');
  $('#f-correo').innerHTML = L.empleados.map((x) => `<option value="${e(x.correo)}" ${x.correo === defectos.correo ? 'selected' : ''}>${e(x.nombre)} · ${e(x.puesto)}</option>`).join('');
  $('#f-folio').innerHTML = L.folios.map((t) => `<option value="${e(t.folio)}" ${t.folio === defectos.folio ? 'selected' : ''}>${e(t.folio)} · ${e(t.titulo)}</option>`).join('');
}

async function estado() {
  try {
    const s = await (await fetch('/api/estado')).json();
    for (const [base, ok] of Object.entries(s)) {
      document.querySelectorAll(`[data-base="${base}"]`).forEach((el) => { el.classList.toggle('prendido', ok); el.classList.toggle('apagado', !ok); });
    }
  } catch { /* si api.py no contesta, los focos se quedan grises */ }
}

async function arrancar() {
  CAT = await (await fetch('/api/catalogo')).json();
  llenarFiltros();
  let i = 0;
  // Igual que el menú de main.py: por funcionalidad, no por base. El color de cada tarjeta dice qué base la contesta.
  $('#secciones').innerHTML = CAT.grupos.map((g) => {
    const bases = [...new Set(g.opciones.map((n) => CAT.opciones[n].base))];
    return `<section class="seccion"><div class="seccion-cabeza"><h2>${e(g.nombre)}</h2>
      ${bases.map((b) => `<span class="pastilla ${BASES[b].corta}">${BASES[b].nombre}</span>`).join('')}
      <p>${GRUPOS[g.nombre] || ''}</p></div>
      <div class="rejilla">${g.opciones.map((n) => tarjeta(n, i++)).join('')}</div></section>`;
  }).join('');

  document.addEventListener('click', (ev) => {
    const req = ev.target.closest('[data-req]');
    if (req) return abrirReq(+req.dataset.req);
    if (ev.target.closest('[data-cerrar]') || ev.target === $('#modal')) $('#modal').close();
  });
  for (const nombre of GLOBALES) {
    $(`#f-${nombre}`).addEventListener('change', () => {
      Object.keys(CAT.opciones).map(Number).filter((n) => CAT.opciones[n].params.some((p) => p.nombre === nombre)).forEach(correr);
    });
  }
  document.addEventListener('change', (ev) => {
    const m = ev.target.id?.match(/^p-(\d+)-/);
    if (m) correr(+m[1]);
  });
  document.addEventListener('keydown', (ev) => {
    const m = ev.target.id?.match(/^p-(\d+)-/);
    if (m && ev.key === 'Enter') correr(+m[1]);
  });

  estado();
  for (const n of Object.keys(CAT.opciones).map(Number)) correr(n);
}

arrancar().catch((err) => {
  $('#secciones').innerHTML = `<p class="error" style="padding:40px 0">No contesta api.py: ${e(err.message)}. Corre <code>python api.py</code> en la carpeta del proyecto.</p>`;
});
