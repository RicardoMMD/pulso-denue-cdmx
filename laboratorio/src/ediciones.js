// Laboratorio de ediciones (H07): dos ediciones del DENUE lado a lado, con la misma cámara, para ver si el cambio es
// plausible. Las altas (ids que no estaban en la edición anterior) y las bajas (ids que ya no están en la nueva) se
// resaltan: el resto se atenúa con el mismo factor de los tokens que usa el filtro por macrosector. Colores y luz
// salen de diseno/generado/tokens.js. Datos: exportar_paquete.py <edición> <carpeta> <edición para comparar>.
import * as THREE from "three";
import { MapControls } from "three/examples/jsm/controls/MapControls.js";
import { EffectComposer, RenderPass, EffectPass, BloomEffect, ToneMappingEffect, ToneMappingMode, KernelSize } from "postprocessing";
import "../../diseno/generado/tokens.css";
import * as T from "../../diseno/generado/tokens.js";

const $ = (id) => document.getElementById(id);
const EDICIONES = [
  { carpeta: "datos-2026-05", titulo: "05/2026", resaltado: "bajas" },
  { carpeta: "datos-2026-11", titulo: "11/2026", resaltado: "altas" },
];
const MAPEOS = { ninguno: ToneMappingMode.LINEAR, reinhard: ToneMappingMode.REINHARD2, aces: ToneMappingMode.ACES_FILMIC, agx: ToneMappingMode.AGX, neutral: ToneMappingMode.NEUTRAL };

const cargar = async (e) => {
  const [meta, fondo, buf, solo] = await Promise.all([
    fetch(`${e.carpeta}/meta.json`).then((r) => r.json()),
    fetch(`${e.carpeta}/fondo.json`).then((r) => r.json()),
    fetch(`${e.carpeta}/puntos.bin`).then((r) => r.arrayBuffer()),
    fetch(`${e.carpeta}/solo.bin`).then((r) => r.arrayBuffer()),
  ]);
  const n = meta.n;
  return { ...e, meta, fondo, n, xs: new Uint16Array(buf, 0, n), ys: new Uint16Array(buf, n * 2, n),
           macro: new Uint8Array(buf, n * 4, n), alc: new Uint8Array(buf, n * 6, n), solo: new Uint8Array(solo) };
};
const eds = await Promise.all(EDICIONES.map(cargar));

// Cada paquete tiene su propio origen (minx, miny): todo se lleva al de la primera edición.
const base = eds[0].meta;
const cx = base.w / 2, cy = base.h / 2;
const dpr = Math.min(devicePixelRatio, 2);
const paleta = T.paletas[T.paletaActiva].macrosectores.map((m) => { const c = new THREE.Color(m.oscuro.hex); return new THREE.Vector3(c.r, c.g, c.b); });
const estado = { resaltar: true };

const vertex = /* glsl */ `
  attribute vec2 q; attribute float m;
  uniform vec2 uCentro; uniform vec3 uPal[7];
  uniform float uPx, uAlfa, uResY, uTam;
  varying vec3 vC; varying float vA;
  void main(){
    vec2 p = q - uCentro;
    vec4 mv = modelViewMatrix * vec4(p.x, 0.0, -p.y, 1.0);
    gl_Position = projectionMatrix * mv;
    int k = int(m + 0.5) - 1;
    vec3 c = vec3(1.0);
    for (int i = 0; i < 7; i++) if (i == k) c = uPal[i];
    vC = c; vA = uAlfa;
    float escala = uResY / (2.0 * tan(0.3490659) * -mv.z);
    gl_PointSize = clamp(uPx * 0.5 + escala * 7.0, uPx, uPx * 6.0) * uTam;
  }`;
const fragment = /* glsl */ `
  varying vec3 vC; varying float vA;
  void main(){
    vec2 d = gl_PointCoord - 0.5; float r = dot(d, d) * 4.0;
    if (r >= 1.0) discard;
    gl_FragColor = vec4(vC * (1.0 - r) * vA, 1.0);
  }`;

function geometria(ed, filtro) {
  const dx = ed.meta.minx - base.minx, dy = ed.meta.miny - base.miny;
  const idx = []; for (let i = 0; i < ed.n; i++) if (filtro(i)) idx.push(i);
  const q = new Float32Array(idx.length * 2), m = new Uint8Array(idx.length);
  idx.forEach((i, j) => { q[2 * j] = ed.xs[i] + dx; q[2 * j + 1] = ed.ys[i] + dy; m[j] = ed.macro[i]; });
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.BufferAttribute(new Float32Array(idx.length * 3), 3));
  g.setAttribute("q", new THREE.BufferAttribute(q, 2));
  g.setAttribute("m", new THREE.Uint8BufferAttribute(m, 1));
  return g;
}
const material = (alfa, tam) => new THREE.ShaderMaterial({
  transparent: true, depthWrite: false, depthTest: false, blending: THREE.AdditiveBlending, vertexShader: vertex, fragmentShader: fragment,
  uniforms: { uCentro: { value: new THREE.Vector2(cx, cy) }, uPal: { value: paleta }, uPx: { value: T.luz.punto_px * dpr },
              uAlfa: { value: alfa }, uResY: { value: 600 * dpr }, uTam: { value: tam } },
});

// ── Cámara compartida ──────────────────────────────────────────
const contenedor = $("paneles");
const camera = new THREE.PerspectiveCamera(40, 1, 50, 400000);
const ALTO = Math.max(base.w, base.h) * 1.25;
const controls = new MapControls(camera, contenedor);
controls.enableDamping = true; controls.dampingFactor = 0.08; controls.screenSpacePanning = false;
controls.minDistance = 300; controls.maxDistance = ALTO * 1.4; controls.maxPolarAngle = Math.PI * 0.46;

const lmat = new THREE.LineBasicMaterial({ color: new THREE.Color(T.oscuro.alcaldia_trazo), transparent: true, opacity: 0.9 });
const fmat = new THREE.MeshBasicMaterial({ color: new THREE.Color(T.oscuro.alcaldia_relleno), transparent: true, opacity: 0.95, depthWrite: false });

const paneles = eds.map((ed) => {
  const caja = document.createElement("div"); caja.className = "panel";
  const renderer = new THREE.WebGLRenderer({ antialias: false, powerPreference: "high-performance", alpha: false });
  renderer.setPixelRatio(dpr); renderer.setClearColor(new THREE.Color(T.oscuro.fondo), 1);
  caja.appendChild(renderer.domElement);
  const resaltados = ed.solo.reduce((a, b) => a + b, 0);
  const rotulo = document.createElement("div"); rotulo.className = "rotulo";
  rotulo.innerHTML = `<b>DENUE ${ed.titulo} · ${ed.n.toLocaleString("es-MX")} establecimientos</b>` +
    `<span>Corte ${ed.meta.fecha_corte} · ${ed.resaltado} frente a ${ed.meta.comparada_con}: ${resaltados.toLocaleString("es-MX")}</span>`;
  caja.appendChild(rotulo);
  contenedor.appendChild(caja);

  const scene = new THREE.Scene();
  const dxf = ed.meta.minx - base.minx, dyf = ed.meta.miny - base.miny;
  for (const a of ed.fondo) for (const ring of a.anillos) {
    scene.add(new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(ring.map(([x, y]) => new THREE.Vector3(x + dxf - cx, -1, -(y + dyf - cy)))), lmat));
    const malla = new THREE.Mesh(new THREE.ShapeGeometry(new THREE.Shape(ring.map(([x, y]) => new THREE.Vector2(x + dxf - cx, y + dyf - cy)))), fmat);
    malla.rotation.set(-Math.PI / 2, 0, 0); malla.position.y = -3; scene.add(malla);
  }
  const todos = material(T.luz.alfa, 1), destacados = material(1, 4);
  const p1 = new THREE.Points(geometria(ed, () => true), todos); p1.frustumCulled = false; scene.add(p1);
  const p2 = new THREE.Points(geometria(ed, (i) => ed.solo[i] === 1), destacados); p2.frustumCulled = false; scene.add(p2);

  const composer = new EffectComposer(renderer, { frameBufferType: THREE.HalfFloatType });
  composer.addPass(new RenderPass(scene, camera));
  const bloom = new BloomEffect({ intensity: T.luz.brillo.intensidad, luminanceThreshold: T.luz.brillo.umbral, luminanceSmoothing: T.luz.brillo.suavizado, kernelSize: KernelSize.MEDIUM, mipmapBlur: true });
  composer.addPass(new EffectPass(camera, bloom, new ToneMappingEffect({ mode: MAPEOS[T.luz.mapeo_tonos] })));
  return { caja, renderer, composer, todos, destacados };
});

function aplicarResaltado() {
  for (const p of paneles) {
    p.todos.uniforms.uAlfa.value = T.luz.alfa * (estado.resaltar ? T.luz.atenuado : 1);
    p.destacados.uniforms.uAlfa.value = estado.resaltar ? 1 : 0;
  }
}
function ajustarTamano() {
  const w = paneles[0].caja.clientWidth, h = paneles[0].caja.clientHeight;
  if (!w || !h) return;
  camera.aspect = w / h; camera.updateProjectionMatrix();
  for (const p of paneles) { p.renderer.setSize(w, h); p.composer.setSize(w, h); p.todos.uniforms.uResY.value = p.destacados.uniforms.uResY.value = h * dpr; }
}
new ResizeObserver(ajustarTamano).observe(contenedor);

// ── Tomas: Centro denso y ciudad completa (como index.html) ──
const CELDA = 400, a = eds[0];
const cols = Math.ceil(a.meta.w / CELDA) + 1, filas = Math.ceil(a.meta.h / CELDA) + 1;
const cuenta = new Uint32Array(cols * filas);
for (let i = 0; i < a.n; i++) cuenta[Math.floor(a.ys[i] / CELDA) * cols + Math.floor(a.xs[i] / CELDA)]++;
let densa = 0; for (let i = 1; i < cuenta.length; i++) if (cuenta[i] > cuenta[densa]) densa = i;
const dx = (densa % cols + 0.5) * CELDA - cx, dy = (Math.floor(densa / cols) + 0.5) * CELDA - cy;
const TOMAS = { centro: { objetivo: [dx, 0, -dy], posicion: [dx, 1700, -dy + 2300] }, ciudad: { objetivo: [0, 0, 0], posicion: [0, ALTO, 1] } };
function irA(nombre) { const t = TOMAS[nombre]; controls.target.set(...t.objetivo); camera.position.set(...t.posicion); camera.lookAt(controls.target); controls.update(); }

const barra = $("controles");
const boton = (texto, alClic) => { const b = document.createElement("button"); b.textContent = texto; b.onclick = alClic; barra.appendChild(b); return b; };
const conmutador = boton("", () => { estado.resaltar = !estado.resaltar; rotular(); aplicarResaltado(); });
const rotular = () => { conmutador.textContent = estado.resaltar ? "Resaltar altas y bajas: sí" : "Resaltar altas y bajas: no"; conmutador.setAttribute("aria-pressed", String(estado.resaltar)); };
boton("Ciudad completa", () => irA("ciudad"));
boton("Centro denso", () => irA("centro"));
rotular();

// ── Tabla por alcaldía ─────────────────────────────────────────
const porAlcaldia = (ed) => { const c = new Map(); for (let i = 0; i < ed.n; i++) c.set(ed.alc[i], (c.get(ed.alc[i]) ?? 0) + 1); return c; };
const [ca, cb] = eds.map(porAlcaldia);
const fmt = (v) => v.toLocaleString("es-MX");
const pct = (x, y) => `${y >= x ? "+" : "−"}${(Math.abs(y - x) / x * 100).toFixed(1)} %`;
const filasT = base.alcaldias.map((al) => ({ nombre: al.nombre, x: ca.get(al.id) ?? 0, y: cb.get(al.id) ?? 0 })).sort((p, q) => q.y - p.y);
$("tabla").innerHTML = `<thead><tr><th>Alcaldía</th><th>${eds[0].titulo}</th><th>${eds[1].titulo}</th><th>Cambio</th></tr></thead><tbody>` +
  filasT.map((f) => `<tr><td>${f.nombre}</td><td>${fmt(f.x)}</td><td>${fmt(f.y)}</td><td>${pct(f.x, f.y)}</td></tr>`).join("") +
  `</tbody><tfoot><tr><td>Ciudad</td><td>${fmt(eds[0].n)}</td><td>${fmt(eds[1].n)}</td><td>${pct(eds[0].n, eds[1].n)}</td></tr></tfoot>`;
$("resumen").textContent = `${eds[1].titulo}: ${fmt(eds[1].solo.reduce((s, v) => s + v, 0))} altas y ${fmt(eds[0].solo.reduce((s, v) => s + v, 0))} bajas frente a ${eds[0].titulo}`;

function bucle() { controls.update(); for (const p of paneles) p.composer.render(); requestAnimationFrame(bucle); }
ajustarTamano(); aplicarResaltado(); irA("ciudad");
requestAnimationFrame(bucle);
window.__lab = { estado, irA, camera, controls };
