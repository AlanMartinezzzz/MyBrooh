/*
  Brooh · página de descarga

  Qué hace este archivo:
  1. Mira si el visitante usa Windows o Mac y le ofrece su versión primero.
  2. Pregunta a GitHub cuál es la versión MÁS NUEVA de Brooh (incluye las "pre-release")
     y pone ese enlace en los botones. Así, al publicar otra versión, la página se actualiza sola.
  3. Si GitHub no contesta, usa "versiones.json" (lo genera la acción al publicar la página)
     y, si tampoco existe, la versión escrita abajo en RESPALDO.
  4. Muestra cuánto pesa la descarga (con un contador) y hace aparecer las secciones al bajar.
     (Brooh por dentro está en capas.js, los estilos en apariencias.js y las capturas en vitrina.js.)
*/
(function () {
  "use strict";

  const REPO = "AlanMartinezzzz/MyBrooh";
  const ARCHIVOS = { windows: "Brooh-Windows.zip", mac: "Brooh-Mac.zip" };
  const PAGINA = "v1.0.0-beta.4";   // la versión que describe la página: si la descarga es anterior, se avisa
  const MINUTOS_GUARDADO = 15; // cuánto tiempo recordar la respuesta de GitHub (para no preguntarle a cada rato)

  // Solo se usa si GitHub no responde y tampoco existe versiones.json
  const BASE = "https://github.com/" + REPO + "/releases";
  const RESPALDO = {
    windows: { url: BASE + "/download/v1.0.0-beta.4/Brooh-Windows.zip", tamano: 214848235,
               version: "Brooh 1.0 Beta 4", beta: true, notas: BASE + "/tag/v1.0.0-beta.4" },
    mac:     { url: BASE + "/download/v1.0.0-beta.4/Brooh-Mac.zip", tamano: 158064840,
               version: "Brooh 1.0 Beta 4", beta: true, notas: BASE + "/tag/v1.0.0-beta.4" }
  };

  // Íconos de Windows y Mac (están dibujados una sola vez al principio de index.html)
  const ICONOS = { windows: '<svg><use href="#i-windows"/></svg>', mac: '<svg><use href="#i-mac"/></svg>' };

  // ---------- 1. ¿Qué computadora usa el visitante? ----------
  function detectarSistema() {
    const ua = navigator.userAgent || "";
    // Los iPad nuevos dicen "Macintosh", pero tienen pantalla táctil
    const esMovil = /Android|iPhone|iPad|iPod|Mobile/i.test(ua) ||
                    (/Macintosh/.test(ua) && navigator.maxTouchPoints > 1);
    if (esMovil) return "movil";
    const plataforma = (navigator.userAgentData && navigator.userAgentData.platform) || navigator.platform || "";
    if (/mac/i.test(plataforma) || /Mac OS X/.test(ua)) return "mac";
    if (/win/i.test(plataforma) || /Windows/.test(ua)) return "windows";
    return "otro"; // Linux u otro
  }

  // ---------- 2. ¿Cuál es la versión más nueva? ----------
  // Recibe la lista de versiones de GitHub y, para cada sistema, toma la más nueva que YA tenga su .zip.
  // (Al publicar una versión, los .zip tardan unos minutos en construirse: mientras, se ofrece la anterior.)
  function elegirVersiones(lista) {
    if (!Array.isArray(lista)) return null;
    const ordenadas = lista
      .filter(function (v) { return !v.draft; })
      .sort(function (a, b) { return new Date(b.published_at) - new Date(a.published_at); });
    const resultado = {};
    ["windows", "mac"].forEach(function (so) {
      for (const v of ordenadas) {
        const archivo = (v.assets || []).find(function (a) { return a.name === ARCHIVOS[so]; });
        if (archivo) {
          resultado[so] = {
            url: archivo.browser_download_url, tamano: archivo.size,
            version: v.name || v.tag_name, beta: !!v.prerelease, notas: v.html_url
          };
          break;
        }
      }
    });
    return resultado.windows || resultado.mac ? resultado : null;
  }

  async function pedirJSON(url) {
    const r = await fetch(url, { headers: { Accept: "application/vnd.github+json" } });
    if (!r.ok) throw new Error("HTTP " + r.status);
    return r.json();
  }

  async function obtenerVersiones() {
    // a) ¿Ya preguntamos hace poco?
    try {
      const guardado = JSON.parse(sessionStorage.getItem("brooh-versiones") || "null");
      if (guardado && Date.now() - guardado.hora < MINUTOS_GUARDADO * 60000) return guardado.datos;
    } catch (e) { /* sin sessionStorage: no pasa nada */ }

    // b) Preguntarle a GitHub (la lista incluye las pre-release; "latest" no las incluiría)
    let datos = null;
    try {
      datos = elegirVersiones(await pedirJSON("https://api.github.com/repos/" + REPO + "/releases?per_page=20"));
    } catch (e) { /* GitHub no respondió o llegamos al límite de consultas */ }

    // c) Copia que guarda la acción de GitHub al publicar la página
    if (!datos) {
      try { datos = elegirVersiones(await pedirJSON("versiones.json")); } catch (e) { /* no existe */ }
    }

    if (datos) {
      try { sessionStorage.setItem("brooh-versiones", JSON.stringify({ hora: Date.now(), datos: datos })); } catch (e) {}
    }
    // d) Si nada funcionó, la versión escrita arriba
    return datos || RESPALDO;
  }

  // ---------- 3. Poner todo en la página ----------
  function megas(bytes) {
    return bytes ? Math.round(bytes / 1048576) + " MB" : ".zip";
  }

  function pintar(versiones, sistema) {
    const principal = sistema === "mac" ? "mac" : "windows";
    const otro = principal === "mac" ? "windows" : "mac";
    const vp = versiones[principal] || RESPALDO[principal];
    const vo = versiones[otro] || RESPALDO[otro];
    const $ = function (id) { return document.getElementById(id); };

    const botonPrincipal = $("boton-principal");
    botonPrincipal.href = vp.url;
    $("icono-principal").innerHTML = ICONOS[principal];
    $("titulo-principal").textContent = principal === "mac" ? "Descargar para Mac" : "Descargar para Windows";
    $("detalle-principal").textContent = vp.version + " · " +
      (principal === "mac" ? "Mac con chip Apple" : "Windows 10/11") + " · " + megas(vp.tamano);

    $("boton-secundario").href = vo.url;
    $("icono-secundario").innerHTML = ICONOS[otro];
    $("titulo-secundario").textContent = otro === "mac"
      ? "¿Usas Mac con chip Apple? Descarga para Mac"
      : "¿Usas Windows? Descarga para Windows";

    if (sistema === "movil") $("nota-celular").hidden = false;
    if (sistema === "otro") {
      const nota = $("nota-celular");
      nota.textContent = "Brooh todavía no funciona en Linux. Por ahora es para Windows 10/11 y Mac con chip Apple.";
      nota.hidden = false;
    }

    $("aviso-anterior").hidden = !(vp.beta && vp.notas.split("/").pop().localeCompare(PAGINA, "en", { numeric: true }) < 0);
    $("enlace-novedades").href = vp.notas;
    document.querySelectorAll("[data-version]").forEach(function (el) { el.textContent = vp.version; });
    $("tipo-version").textContent = vp.beta ? "versión beta" : "versión estable";

    // Cuánto pesa la descarga: el número grande, la barra de "Brooh" y la tabla de requisitos
    const mb = vp.tamano ? Math.round(vp.tamano / 1048576) : 0;
    if (mb) {
      $("peso-brooh").dataset.hasta = mb;
      if (!esperandoContador) $("peso-brooh").textContent = mb;   // si el contador aún no corre, él pondrá el número
      document.querySelectorAll("[data-tamano-principal]").forEach(function (el) { el.textContent = mb + " MB"; });
    }
    ["windows", "mac"].forEach(function (so) {
      const v = versiones[so] || RESPALDO[so];
      document.querySelectorAll('[data-tamano="' + so + '"]').forEach(function (el) { el.textContent = megas(v.tamano); });
    });
    document.querySelectorAll(".etiqueta-beta").forEach(function (el) { el.hidden = !vp.beta; });

    // En la sección "Cómo instalar", abrir la pestaña del sistema del visitante
    if (principal === "mac") elegirPestana("mac");
  }

  // ---------- Pestañas Windows / Mac ----------
  function elegirPestana(so) {
    ["windows", "mac"].forEach(function (s) {
      document.getElementById("pestana-" + s).setAttribute("aria-selected", String(s === so));
      document.getElementById("pasos-" + s).hidden = s !== so;
    });
  }
  ["windows", "mac"].forEach(function (s) {
    document.getElementById("pestana-" + s).addEventListener("click", function () { elegirPestana(s); });
  });

  // ---------- 4. Animaciones ----------
  // Las tarjetas aparecen al bajar
  const tarjetas = document.querySelectorAll(".aparece");
  if ("IntersectionObserver" in window) {
    const observador = new IntersectionObserver(function (entradas) {
      entradas.forEach(function (en, i) {
        if (en.isIntersecting) {
          en.target.style.transitionDelay = (i * 0.08) + "s";
          en.target.classList.add("visible");
          observador.unobserve(en.target);
        }
      });
    }, { threshold: 0.15 });
    tarjetas.forEach(function (t) { observador.observe(t); });
  } else {
    tarjetas.forEach(function (t) { t.classList.add("visible"); });
  }

  // El número de megas cuenta desde 0 la primera vez que se ve
  let esperandoContador = false;
  const peso = document.getElementById("peso-brooh");
  const menosMovimiento = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (peso && "IntersectionObserver" in window && !menosMovimiento) {
    peso.textContent = "0";
    esperandoContador = true;
    const obs = new IntersectionObserver(function (en) {
      if (!en[0].isIntersecting) return;
      obs.disconnect();
      const hasta = Number(peso.dataset.hasta) || 0, inicio = performance.now(), dura = 1400;
      (function paso(ms) {
        const t = Math.min(1, (ms - inicio) / dura);
        peso.textContent = Math.round(hasta * (1 - Math.pow(1 - t, 3)));   // frena al final
        if (t < 1) requestAnimationFrame(paso); else { peso.textContent = peso.dataset.hasta; esperandoContador = false; }
      })(inicio);
    }, { threshold: 0.6 });
    obs.observe(peso);
  }

  // El contador de FPS del modo juego se mueve un poco
  const fps = document.getElementById("fps");
  if (fps) setInterval(function () { fps.textContent = 138 + Math.floor(Math.random() * 10); }, 900);

  // ---------- Arrancar ----------
  const sistema = detectarSistema();
  pintar(RESPALDO, sistema);                                   // primero, algo que funcione al instante
  obtenerVersiones().then(function (v) { pintar(v, sistema); }); // luego, la versión más nueva
})();
