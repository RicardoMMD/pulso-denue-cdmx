// Repaso del Analista (H11 + H19a): los experimentos grabados en backend/evaluacion/respuestas/, caso por caso.
// Lee los informes (los escribe evaluacion/informe.py) y, al abrir un caso, su respuesta grabada. Sin base ni llaves.
// Acierto y fallo se marcan con ✓/✗ y peso, no con color; los colores salen de los tokens.
import "../../diseno/generado/tokens.css";
import BANCO_YML from "../../backend/evaluacion/banco/ajuste.yml?raw";

const INFORMES = import.meta.glob("../../backend/evaluacion/respuestas/*/informe.json", { eager: true, import: "default" });
const CONFIGS = import.meta.glob("../../backend/evaluacion/respuestas/*/config.json", { eager: true, import: "default" });
const RESPUESTAS = import.meta.glob("../../backend/evaluacion/respuestas/*/*/*.json", { import: "default" });

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
const TIPOS = ["cuantitativa", "metodologica", "mixta", "fuera_de_cobertura", "aclaracion", "adversaria"];
const NOMBRE_TIPO = { cuantitativa: "cuantitativa", metodologica: "metodológica", mixta: "mixta",
  fuera_de_cobertura: "fuera de cobertura", aclaracion: "aclaración", adversaria: "adversaria" };

// Preguntas del banco: el YAML es regular («- id: a01» y, unas líneas abajo, «pregunta: …»).
const PREGUNTAS = {};
for (const bloque of BANCO_YML.split(/^- id: /m).slice(1)) {
  const id = bloque.split("\n")[0].trim();
  const m = bloque.match(/^\s+pregunta:\s*(.+)$/m);
  if (m) PREGUNTAS[id] = m[1].trim().replace(/^["']|["']$/g, "");
}

const exps = {};
for (const [ruta, inf] of Object.entries(INFORMES)) {
  const nombre = ruta.split("/").at(-2);
  if (inf.banco !== "ajuste") continue;          // el ciego no se mira aquí (se corre una vez)
  exps[nombre] = { ...inf, config: CONFIGS[ruta.replace("informe.json", "config.json")] ?? {} };
}
const nombres = Object.keys(exps).sort();

// Por caso: aciertos por corrida, en orden de corrida.
function porCaso(inf) {
  const salida = {};
  for (const n of Object.keys(inf.casos).sort()) for (const c of inf.casos[n]) (salida[c.caso] ??= []).push({ ...c, corrida: n });
  return salida;
}

// La regla D8 (con roto débil), igual que evaluacion/informe.py.
function cambio(base, nuevo) {
  if (!base || !nuevo) return "";
  const eb = base.every((c) => c.acierto) ? "acierto" : base.every((c) => !c.acierto) ? "fallo" : "inestable";
  const en = nuevo.every((c) => c.acierto) ? "acierto" : nuevo.every((c) => !c.acierto) ? "fallo" : "inestable";
  if (eb === "inestable") return "no cuenta";
  if (eb === "fallo" && en === "acierto") return "arreglado";
  if (eb === "acierto" && en !== "acierto") {
    const fallas = nuevo.filter((c) => !c.acierto).length;
    return nuevo.length >= 3 && fallas < nuevo.length / 2 ? "roto débil" : "roto";
  }
  return "";
}

const marcas = (lista) => (lista ?? []).map((c) => (c.acierto ? "✓" : "✗")).join(" ");

function llenarSelectores() {
  const opciones = nombres.map((n) => `<option value="${n}">${n}${exps[n].config.herramientas ? " · " + exps[n].config.herramientas.join(", ") : ""}${exps[n].config.revisar_cifras ? " · revisa cifras" : ""}</option>`).join("");
  $("exp").innerHTML = opciones;
  $("contra").innerHTML = `<option value="">(ninguno)</option>` + opciones;
  $("exp").value = nombres.at(-1);
  $("contra").value = nombres.at(-2) ?? "";
}

function pintarResumen(a, b) {
  const filas = (inf) => Object.keys(inf.corridas).sort().map((n) => inf.corridas[n]);
  const ca = filas(a), cb = b ? filas(b) : [];
  const celda = (lista, t) => lista.map((c) => { const pt = t ? c.por_tipo[t] : c; return pt ? `${pt.aciertos}/${pt.casos}` : "—"; }).join(" · ");
  $("resumen").innerHTML = `<thead><tr><th>Tipo</th><th class="n">${a.experimento} (por corrida)</th>${b ? `<th class="n">${b.experimento}</th>` : ""}</tr></thead><tbody>` +
    TIPOS.map((t) => `<tr><td>${NOMBRE_TIPO[t]}</td><td class="n">${celda(ca, t)}</td>${b ? `<td class="n">${celda(cb, t)}</td>` : ""}</tr>`).join("") +
    `<tr><td><b>total</b></td><td class="n"><b>${celda(ca)}</b></td>${b ? `<td class="n"><b>${celda(cb)}</b></td>` : ""}</tr></tbody>`;
  const costo = (inf) => `US$${inf.costo.dolares_por_corrida.toFixed(2)} por corrida`;
  $("nota").textContent = `${a.experimento}: edición ${a.edicion}, ${costo(a)}` + (b ? ` · ${b.experimento}: edición ${b.edicion}, ${costo(b)}` : "") +
    (b && a.edicion !== b.edicion ? ". Las dos se calificaron con ediciones distintas: los cambios mezclan datos y Analista." : ".");
}

function pintarCasos() {
  const a = exps[$("exp").value], b = exps[$("contra").value];
  pintarResumen(a, b);
  const pa = porCaso(a), pb = b ? porCaso(b) : {};
  const q = $("buscar").value.trim().toLowerCase();
  const ids = Object.keys(pa).sort().filter((id) => {
    const fallos = pa[id].some((c) => !c.acierto);
    const cb = cambio(pb[id], pa[id]);
    return (!$("fallos").checked || fallos) && (!$("cambios").checked || (cb && cb !== "no cuenta"))
      && (!q || id.includes(q) || (PREGUNTAS[id] ?? "").toLowerCase().includes(q));
  });
  $("cuenta").textContent = `· ${ids.length} de ${Object.keys(pa).length}`;
  $("casos").innerHTML = `<thead><tr><th>Caso</th><th>Pregunta</th><th>${a.experimento}</th>${b ? `<th>${b.experimento}</th><th>Cambio</th>` : ""}<th>Qué falla</th></tr></thead><tbody>` +
    ids.map((id) => {
      const fallan = [...new Set(pa[id].flatMap((c) => Object.entries(c.criterios).filter(([, v]) => v === false).map(([k]) => k)))];
      const sueltos = [...new Set(pa[id].flatMap((c) => c.huerfanos ?? []))];
      return `<tr class="fila" data-id="${id}"><td>${id}<div class="tenue">${NOMBRE_TIPO[pa[id][0].tipo]}</div></td>
        <td>${esc(PREGUNTAS[id] ?? "")}</td><td class="marca">${marcas(pa[id])}</td>
        ${b ? `<td class="marca">${marcas(pb[id])}</td><td class="cambio">${cambio(pb[id], pa[id])}</td>` : ""}
        <td class="tenue">${fallan.join(", ")}${sueltos.length ? `<br>números sin consulta: ${esc(sueltos.join(", "))}` : ""}</td></tr>`;
    }).join("") + "</tbody>";
  for (const tr of document.querySelectorAll("tr.fila")) tr.onclick = () => abrir(tr.dataset.id);
}

async function respuesta(exp, corrida, id) {
  const carga = RESPUESTAS[`../../backend/evaluacion/respuestas/${exp}/${corrida}/${id}.json`];
  return carga ? carga() : null;
}

function pintarRespuesta(r, cal) {
  if (!r) return `<p class="tenue">Sin respuesta grabada.</p>`;
  const fallan = Object.entries(cal?.criterios ?? {}).filter(([, v]) => v === false);
  const herramientas = r.herramientas.map((l) => {
    const entrada = l.herramienta === "consultar_datos" ? l.entrada?.sql : l.herramienta === "responder" ? `(${l.entrada?.clase})`
      : l.herramienta === "construir_escena" ? "" : JSON.stringify(l.entrada);
    const salida = l.error ? `error: ${l.error}` : l.herramienta === "construir_escena" ? (l.salida?.valido ? "válido" : "no válido: " + (l.salida?.errores ?? []).map((e) => `${e.ruta} ${e.codigo}`).join("; "))
      : l.herramienta === "consultar_datos" ? `${l.salida?.filas ?? 0} filas` : l.salida?.estado ?? "";
    return `<li><b>${esc(l.herramienta)}</b> <span class="tenue">${esc(String(entrada ?? "").slice(0, 160))}</span> → ${esc(salida)}</li>`;
  }).join("");
  const consultas = r.consultas.map((c, i) => `<div class="tenue">consulta ${i + 1}${c.error ? " · error: " + esc(c.error) : ` · ${c.filas.length} filas`}</div><pre>${esc(c.sql)}\n\n${esc(c.columnas.join(" | "))}\n${esc(c.filas.slice(0, 12).map((f) => f.join(" | ")).join("\n"))}${c.filas.length > 12 ? "\n…" : ""}</pre>`).join("");
  return `<div class="tenue">clase «${esc(r.clase)}» · US$${(r.costo?.dolares ?? 0).toFixed(3)} · ${r.costo?.segundos ?? "?"} s${r.limite_alcanzado ? " · límite: " + esc(r.limite_alcanzado) : ""}</div>
    ${fallan.length ? `<p><b>Falla:</b> ${fallan.map(([k]) => `${k}${cal.detalle?.[k] ? ` (${esc(cal.detalle[k])})` : ""}`).join("; ")}</p>` : `<p><b>Acierta en todos los criterios.</b></p>`}
    <h3>Respuesta</h3><div class="texto">${esc(r.texto)}</div>
    <div class="dos"><div><h3>Herramientas, en orden</h3><ol>${herramientas}</ol><h3>Escena</h3>${r.estado ? `<pre>${esc(JSON.stringify(r.estado, null, 1))}</pre>` : `<p class="tenue">Sin escena.</p>`}</div>
    <div><h3>Consultas</h3>${consultas || `<p class="tenue">Ninguna.</p>`}</div></div>`;
}

async function abrir(id) {
  for (const tr of document.querySelectorAll("tr.fila")) tr.setAttribute("aria-selected", String(tr.dataset.id === id));
  const exp = $("exp").value, inf = exps[exp], corridas = Object.keys(inf.casos).sort();
  const det = $("detalle");
  det.innerHTML = `<div class="detalle"><h2>${id} · ${esc(PREGUNTAS[id] ?? "")}</h2><div class="filtros" id="pestanas"></div><div id="cuerpo"></div></div>`;
  const mostrar = async (n) => {
    for (const b of document.querySelectorAll("#pestanas button")) b.setAttribute("aria-pressed", String(b.dataset.n === n));
    const cal = inf.casos[n].find((c) => c.caso === id);
    $("cuerpo").innerHTML = pintarRespuesta(await respuesta(exp, n, id), cal);
  };
  $("pestanas").innerHTML = corridas.map((n) => `<button data-n="${n}">${exp} · corrida ${n} ${inf.casos[n].find((c) => c.caso === id)?.acierto ? "✓" : "✗"}</button>`).join("");
  for (const b of document.querySelectorAll("#pestanas button")) b.onclick = () => mostrar(b.dataset.n);
  await mostrar(corridas[0]);
  det.scrollIntoView({ behavior: "smooth", block: "start" });
}

llenarSelectores();
for (const id of ["exp", "contra", "fallos", "cambios", "buscar"]) $(id).addEventListener("input", pintarCasos);
pintarCasos();
window.__lab = { exps, PREGUNTAS };
