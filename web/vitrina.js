/*
  Brooh · la vitrina de la app y el movimiento de "Qué hace"

  1. "Así se ve en tu computadora": siete capturas reales de Brooh que cambian solas cada 7 segundos.
     Una barrita llena el tiempo que falta. Si pasas el mouse se pausa; si tocas una, se queda en ella.
     Con el teclado: flechas para moverte entre las pestañas.
  2. La captura se inclina un poquito hacia el mouse (como si la tuvieras en la mano).
  3. En "Qué hace": una luz sigue al mouse dentro de cada tarjeta, la charla de Brooh IA se
     escribe sola y el reloj del modo enfoque cuenta hacia atrás.
  Todo se detiene si la persona pidió "menos movimiento" en su sistema.
*/
(function () {
  "use strict";
  const menos = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ---------- 1. Las capturas que cambian solas ----------
  const lista = document.querySelector(".vistazo-lista");
  const marco = document.getElementById("vistazo-marco");
  if (lista && marco) {
    const pestanas = Array.from(lista.querySelectorAll('[role="tab"]'));
    const paneles = pestanas.map(function (t) { return document.getElementById(t.getAttribute("aria-controls")); });
    const ESPERA = 7000;
    let actual = 0, reloj = 0, fijo = menos, inicio = 0, restante = ESPERA;

    paneles.forEach(function (p) { p.hidden = false; });   // el CSS los oculta con opacidad para poder animarlos

    function mostrar(i, conFoco) {
      actual = (i + pestanas.length) % pestanas.length;
      pestanas.forEach(function (t, j) {
        const si = j === actual;
        t.setAttribute("aria-selected", String(si));
        t.tabIndex = si ? 0 : -1;
        paneles[j].classList.toggle("activa", si);
        paneles[j].setAttribute("aria-hidden", String(!si));
      });
      if (conFoco) pestanas[actual].focus();
      // en el celular la lista va de lado: acercar la que se ve, sin mover la página
      lista.scrollTo({ left: pestanas[actual].offsetLeft - lista.offsetLeft - 16, behavior: menos ? "auto" : "smooth" });
      // la luz del fondo cambia de lugar con cada captura
      marco.style.setProperty("--lx", [50, 30, 70, 45, 60, 35, 55][actual] + "%");
      marco.style.setProperty("--ly", [35, 55, 40, 60, 35, 55, 40][actual] + "%");
      reiniciarBarra();
    }
    function reiniciarBarra() {
      clearTimeout(reloj);
      lista.classList.remove("corriendo");
      if (fijo) return;
      void lista.offsetWidth;               // para que la barrita vuelva a empezar
      lista.classList.add("corriendo");
      restante = ESPERA; inicio = Date.now();
      reloj = setTimeout(function () { mostrar(actual + 1); }, restante);
    }
    function pausar() {
      if (fijo) return;
      clearTimeout(reloj);
      restante -= Date.now() - inicio;
      lista.classList.add("pausado");
    }
    function seguir() {
      if (fijo) return;
      lista.classList.remove("pausado");
      inicio = Date.now();
      reloj = setTimeout(function () { mostrar(actual + 1); }, Math.max(300, restante));
    }

    pestanas.forEach(function (t, i) {
      t.addEventListener("click", function () { fijo = true; mostrar(i); });
      t.addEventListener("keydown", function (e) {
        const mov = { ArrowDown: 1, ArrowRight: 1, ArrowUp: -1, ArrowLeft: -1 }[e.key];
        if (mov) { e.preventDefault(); fijo = true; mostrar(actual + mov, true); }
        if (e.key === "Home") { e.preventDefault(); fijo = true; mostrar(0, true); }
        if (e.key === "End") { e.preventDefault(); fijo = true; mostrar(pestanas.length - 1, true); }
      });
    });
    [lista, marco].forEach(function (el) {
      el.addEventListener("pointerenter", pausar);
      el.addEventListener("pointerleave", seguir);
    });

    // Solo corre mientras la sección se ve (si no, nadie la está mirando)
    let empezo = false;
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (en) {
        if (en[0].isIntersecting) { if (!empezo) { empezo = true; mostrar(actual); } else seguir(); }
        else if (empezo) pausar();
      }, { threshold: 0.35 }).observe(marco);
    } else {
      mostrar(0);
    }

    // ---------- 2. La captura se inclina hacia el mouse ----------
    if (!menos) {
      marco.addEventListener("pointermove", function (e) {
        const r = marco.getBoundingClientRect();
        const x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
        marco.style.setProperty("--ry", (x * 6).toFixed(2) + "deg");
        marco.style.setProperty("--rx", (-y * 6).toFixed(2) + "deg");
      });
      marco.addEventListener("pointerleave", function () {
        marco.style.setProperty("--ry", "0deg");
        marco.style.setProperty("--rx", "0deg");
      });
    }
  }

  // ---------- 3a. Una luz que sigue al mouse en cada tarjeta ----------
  document.querySelectorAll(".tarjeta").forEach(function (t) {
    t.addEventListener("pointermove", function (e) {
      const r = t.getBoundingClientRect();
      t.style.setProperty("--x", (e.clientX - r.left) + "px");
      t.style.setProperty("--y", (e.clientY - r.top) + "px");
    });
  });

  // ---------- 3b. La charla de Brooh IA se escribe sola ----------
  const chat = document.querySelector(".demo-chat");
  if (chat) {
    const burbujas = Array.from(chat.querySelectorAll(".burbuja"));
    if (menos) {
      burbujas.forEach(function (b) { b.classList.add("ver"); });
    } else {
      let paso = 0, timer = 0, activa = false;
      const tiempo = [700, 1300, 1600, 1100];             // cuánto espera antes de cada burbuja
      function siguiente() {
        if (!activa) return;
        if (paso < burbujas.length) {
          burbujas[paso].classList.add("ver");
          paso++;
          timer = setTimeout(siguiente, tiempo[paso] || 3200);
        } else {
          timer = setTimeout(function () {               // al final, se borra y empieza otra vez
            burbujas.forEach(function (b) { b.classList.remove("ver"); });
            paso = 0;
            timer = setTimeout(siguiente, 700);
          }, 3200);
        }
      }
      new IntersectionObserver(function (en) {
        activa = en[0].isIntersecting;
        clearTimeout(timer);
        if (activa) timer = setTimeout(siguiente, tiempo[paso] || 700);
      }, { threshold: 0.4 }).observe(chat);
    }
  }

  // ---------- 3c. El reloj del modo enfoque cuenta hacia atrás (un minuto por segundo) ----------
  const relojEnfoque = document.getElementById("reloj-enfoque");
  if (relojEnfoque && !menos) {
    let minutos = 25;
    setInterval(function () {
      minutos = minutos <= 0 ? 25 : minutos - 1;
      relojEnfoque.textContent = String(minutos).padStart(2, "0") + ":00";
    }, 1000);
  }
})();
