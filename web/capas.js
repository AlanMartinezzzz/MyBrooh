/*
  Brooh por dentro · el inicio de la página

  Arriba se ve a Brooh despierto, como en tu pantalla. Al bajar con el scroll se ladea y se abre en
  cinco capas (cristal, ojos, herramientas, islas y cuerpo); al subir, se vuelve a armar.
  El texto de la izquierda cambia en tres capítulos.

  Ideas que usa:
  - El scroll solo dice A DÓNDE ir (la "meta", de 0 a 1). Lo que se ve camina hacia esa meta con un
    tope de velocidad, así nunca brinca de golpe aunque el scroll sí brinque.
  - Cada capa es un div plano en 3D (preserve-3d) y se separa con translateZ.
  - Los nombres de las capas "miran a la cámara": se les aplica el giro de la pila al revés.
  - Brooh tiene vida: llega dormido, despierta, parpadea a ratos, sonríe si lo tocas y, al abrirse,
    sus herramientas se encienden una por una.
*/
(function () {
  const historia = document.getElementById("inicio");
  const escena = historia && historia.querySelector(".historia-escena");
  if (!escena) return;
  const caja = escena.querySelector(".capas");
  const pila = escena.querySelector(".pila");
  const capas = Array.from(pila.querySelectorAll(".capa"));
  const luz = escena.querySelector(".capas-luz");
  const copia = document.getElementById("historia-copia");
  const $ = function (id) { return document.getElementById(id); };
  const enlaces = escena.querySelectorAll("[data-ir-capitulo]");
  const menos = window.matchMedia("(prefers-reduced-motion: reduce)");

  const CAPITULOS = [
    { ante: "Tu compañero de escritorio", l1: "Tu isla,", l2: "con vida.",
      texto: "Vive arriba de tu pantalla y guarda tus herramientas. Pasa el mouse y despierta.",
      boton: "Ver cómo es por dentro", ir: 1, nota: "Brooh despierto, arriba de tu pantalla" },
    { ante: "Por dentro: los ojos", l1: "Bajo el", l2: "cristal.",
      texto: "El cristal se levanta. Debajo están sus ojos mochi: te miran y parpadean solos.",
      boton: "Ver las cinco capas", ir: 2, nota: "Ojos mochi" },
    { ante: "Por dentro: cinco capas", l1: "Todo en", l2: "su lugar.",
      texto: "Cristal, ojos, herramientas, islas y cuerpo comparten un mismo centro. Un poco de aire deja ver cómo encajan.",
      boton: "Elegir su estilo", ir: "#apariencia", nota: "Herramientas e islas" }
  ];
  const PARADAS = [0, 0.49, 1];           // dónde queda cada capítulo en el recorrido
  // Cuánto sube cada capa (cuerpo, islas, herramientas, ojos, cristal):
  // A = al quitar el cristal (capítulo 2), B = al abrir todo (capítulo 3)
  const A = [0, 0, 4, 26, 120], B = [0, 62, 118, 156, 124];

  const limitar = function (x, a, b) { return Math.min(b, Math.max(a, x)); };
  const suave = function (a, b, x) { const t = limitar((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t); };
  const capituloDe = function (p) { return p < 0.28 ? 0 : p < 0.7 ? 1 : 2; };

  // El grosor del cuerpo: rebanadas finas una detrás de otra
  for (let i = 1; i <= 9; i++) {
    const r = document.createElement("i");
    r.className = "rebanada";
    r.style.transform = "translateZ(calc(var(--u) * " + (-i * 1.6) + "px))";
    capas[0].insertBefore(r, capas[0].firstChild);
  }

  // ---------- La meta: qué tanto has bajado dentro de la historia (0 a 1) ----------
  function recorrido() { return historia.offsetHeight - escena.offsetHeight; }
  function meta() {
    const total = recorrido();
    return total > 0 ? limitar(-historia.getBoundingClientRect().top / total, 0, 1) : 0;
  }

  // ---------- Dibujar un momento p (0 = armado, 1 = abierto) ----------
  let u = 1;
  function medir() { u = caja.offsetWidth / 470; pila.style.setProperty("--u", u.toFixed(3)); }
  function pintar(p) {
    const abre = suave(0, 1, p);
    const ax = 6 + 50 * abre, az = -7 - 19 * abre, escala = 1 - 0.14 * abre;
    const zs = capas.map(function (_, i) { return (2 * i + A[i] * suave(0.1, 0.48, p) + B[i] * suave(0.56, 0.94, p)) * u; });
    const medio = (zs[0] + zs[zs.length - 1]) / 2;      // para que la pila abierta quede centrada
    pila.style.setProperty("--ax", ax.toFixed(2) + "deg");
    pila.style.setProperty("--az", az.toFixed(2) + "deg");
    pila.style.setProperty("--dentro", suave(0.5, 0.78, p).toFixed(3));
    pila.style.setProperty("--nombres", suave(0.74, 0.94, p).toFixed(3));
    pila.style.transform = "scale(" + escala.toFixed(4) + ") rotateX(" + ax.toFixed(2) + "deg) rotateZ(" + az.toFixed(2) + "deg) translateZ(" + (-medio).toFixed(1) + "px)";
    capas.forEach(function (c, i) { c.style.transform = "translateZ(" + zs[i].toFixed(1) + "px)"; });
    luz.style.opacity = (0.45 + 0.55 * abre).toFixed(3);
    const c = capituloDe(p);
    if (c !== actual) cambiarCapitulo(c);
  }

  // ---------- Los capítulos ----------
  let actual = -1;
  function cambiarCapitulo(c) {
    const primera = actual < 0;
    actual = c;
    const d = CAPITULOS[c];
    $("historia-ante").textContent = d.ante;
    $("historia-l1").textContent = d.l1;
    $("historia-l2").textContent = d.l2;
    $("historia-texto").textContent = d.texto;
    $("historia-nota").textContent = d.nota;
    const boton = $("historia-boton");
    boton.textContent = d.boton;
    if (typeof d.ir === "number") { boton.href = "#inicio"; boton.dataset.ir = d.ir; }
    else { boton.href = d.ir; delete boton.dataset.ir; }
    escena.dataset.capitulo = c;
    encenderHerramientas(c);
    enlaces.forEach(function (e, i) {
      if (i === c) e.setAttribute("aria-current", "step"); else e.removeAttribute("aria-current");
    });
    if (!primera) {
      copia.classList.remove("entra");
      void copia.offsetWidth;                 // obliga al navegador a "olvidar" la animación para repetirla
      copia.classList.add("entra");
      $("historia-anuncio").textContent = d.l1 + " " + d.l2;
    }
  }
  function irA(c) {
    const y = window.scrollY + historia.getBoundingClientRect().top + PARADAS[c] * recorrido();
    window.scrollTo({ top: Math.ceil(y), behavior: menos.matches ? "auto" : "smooth" });
  }
  enlaces.forEach(function (e) {
    e.addEventListener("click", function (ev) { ev.preventDefault(); irA(Number(e.dataset.irCapitulo)); });
  });
  $("historia-boton").addEventListener("click", function (ev) {
    const ir = this.dataset.ir;
    if (ir !== undefined) { ev.preventDefault(); irA(Number(ir)); }
  });

  // ---------- Vida: despertar, parpadear, sonreír ----------
  const botonesH = Array.from(pila.querySelectorAll(".boton-h"));
  let feliz = 0;
  function parpadear() {
    if (menos.matches || pila.classList.contains("dormido") || pila.classList.contains("feliz")) return;
    pila.classList.add("parpadeo");
    setTimeout(function () { pila.classList.remove("parpadeo"); }, 130);
  }
  (function siguienteParpadeo() {
    setTimeout(function () {
      parpadear();
      if (Math.random() < 0.25) setTimeout(parpadear, 260);   // a veces parpadea dos veces
      siguienteParpadeo();
    }, 2600 + Math.random() * 3200);
  })();
  // Llega dormido y despierta un momento después (con menos movimiento, ya despierto)
  if (menos.matches) pila.classList.remove("dormido");
  else setTimeout(function () { pila.classList.remove("dormido"); }, 900);
  // Si lo tocas, sonríe con los ojos (^ ^) un ratito
  caja.style.pointerEvents = "auto";
  caja.addEventListener("click", function () {
    pila.classList.remove("dormido");
    pila.classList.add("feliz");
    clearTimeout(feliz);
    feliz = setTimeout(function () { pila.classList.remove("feliz"); }, 1400);
  });
  // En el capítulo 3 las herramientas se encienden una tras otra, como un saludo
  let ronda = 0;
  function encenderHerramientas(c) {
    ronda++;
    const mia = ronda;
    botonesH.forEach(function (b) { b.classList.remove("encendido"); });
    if (c !== 2 || menos.matches) return;
    botonesH.forEach(function (b, i) {
      setTimeout(function () { if (mia === ronda) b.classList.add("encendido"); }, 250 + i * 140);
      setTimeout(function () { if (mia === ronda) b.classList.remove("encendido"); }, 250 + i * 140 + 700);
    });
  }

  // Los ojos miran hacia el mouse (poquito)
  const ojos = escena.querySelector(".capa-ojos");
  escena.addEventListener("pointermove", function (e) {
    const r = caja.getBoundingClientRect();
    const x = limitar((e.clientX - (r.left + r.width / 2)) / r.width, -1, 1);
    const y = limitar((e.clientY - (r.top + r.height / 2)) / r.height, -1, 1);
    ojos.style.setProperty("--mx", (x * 6).toFixed(1) + "%");
    ojos.style.setProperty("--my", (y * 8).toFixed(1) + "%");
  });

  // ---------- El ciclo de cuadros ----------
  let p = 0, dibujado = -1, antes = -1, visible = true, corriendo = false;
  function cuadro(ms) {
    if (!visible || document.hidden) { corriendo = false; antes = -1; return; }
    requestAnimationFrame(cuadro);
    const dt = antes < 0 ? 1 / 60 : Math.min(0.1, (ms - antes) / 1000);   // tope de 100 ms tras una pausa
    antes = ms;
    const m = meta();
    if (menos.matches) {
      p = PARADAS[capituloDe(m)];                  // menos movimiento: salta a la foto de cada capítulo
    } else {
      const tope = dt * 0.9;                       // como mucho 0.9 del recorrido por segundo
      p += limitar((m - p) * (1 - Math.exp(-dt * 6)), -tope, tope);
      if (Math.abs(m - p) < 0.0004) p = m;
    }
    if (p !== dibujado) { pintar(p); dibujado = p; }
  }
  function arrancar() { if (!corriendo && visible && !document.hidden) { corriendo = true; requestAnimationFrame(cuadro); } }

  medir();
  p = menos.matches ? PARADAS[capituloDe(meta())] : meta();
  pintar(p); dibujado = p;
  window.addEventListener("resize", function () { medir(); dibujado = -1; });
  document.addEventListener("visibilitychange", arrancar);
  if ("IntersectionObserver" in window) {
    new IntersectionObserver(function (en) { visible = en[0].isIntersecting; arrancar(); }).observe(historia);
  }
  arrancar();
})();
