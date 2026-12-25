/*
  Los estilos de Brooh · la sección "Un Brooh. Seis estilos."

  Los mismos 6 estilos de Ajustes → Apariencia (Brooh/temas.py), con capturas reales de Brooh.
  Al elegir uno, el Brooh nuevo aparece ENCIMA del anterior (se desvanece y se acomoda);
  cuando termina, el de abajo se quita. Así nunca se ve un hueco.
*/
(function () {
  const marco = document.getElementById("apariencia-marco");
  if (!marco) return;
  const botones = document.querySelectorAll(".muestras [data-estilo]");
  const nombre = document.getElementById("apariencia-nombre");
  const desc = document.getElementById("apariencia-desc");
  const menos = window.matchMedia("(prefers-reduced-motion: reduce)");

  const ESTILOS = {
    original: ["Original", "Negro mate y azul, con una tira de luz."],
    estandar: ["Estándar", "Vidrio oscuro con brillo azul."],
    relieve: ["Relieve", "Negro mate en relieve, sobrio."],
    analogico: ["Analógico", "Crema, nogal y naranja, como una radio."],
    abismo: ["Abismo", "Azul noche, plata y motas de luz."],
    ruinas: ["Ruinas", "Piedra, oro viejo y luciérnagas."]
  };
  // Las imágenes son capturas reales de Brooh en cada estilo (img/app/despierto_*.webp, dormido_*.webp y lado_*.webp)
  function vista(estilo) {
    const v = document.createElement("div");
    v.className = "apariencia-vista";
    v.dataset.estilo = estilo;
    let ambiente = "";
    if (estilo === "abismo" || estilo === "ruinas") {     // motas de luz o luciérnagas
      for (let i = 0; i < 16; i++) {
        ambiente += '<i style="left:' + ((i * 37) % 100) + '%;top:' + ((i * 59 + 11) % 100) + '%;animation-delay:-' + (i * 0.7).toFixed(1) + 's"></i>';
      }
    }
    v.innerHTML = '<div class="ambiente">' + ambiente + '</div>' +
      '<div class="mini-pantalla"><img src="img/app/despierto_' + estilo + '.webp" width="744" height="360" alt="Brooh despierto en el estilo ' + ESTILOS[estilo][0] + '"></div>' +
      '<p class="estados"><img src="img/app/dormido_' + estilo + '.webp" width="440" height="210" alt=""><span>Así se ve dormido.<br>En la orilla, cambia de forma.</span></p>' +
      '<img class="de-lado" src="img/app/lado_' + estilo + '.webp" width="280" height="1000" alt="Brooh en la orilla de la pantalla en el estilo ' + ESTILOS[estilo][0] + '">';
    return v;
  }

  let actual = "original";
  marco.appendChild(vista(actual));

  function elegir(estilo) {
    if (estilo === actual || !ESTILOS[estilo]) return;   // tocar el mismo lo deja igual
    actual = estilo;
    nombre.textContent = ESTILOS[estilo][0];
    desc.textContent = ESTILOS[estilo][1];
    botones.forEach(function (b) { b.setAttribute("aria-pressed", String(b.dataset.estilo === estilo)); });
    const nueva = vista(estilo);
    marco.appendChild(nueva);
    if (menos.matches) {
      while (marco.firstChild !== nueva) marco.removeChild(marco.firstChild);
      return;
    }
    nueva.classList.add("entrando");
    nueva.addEventListener("animationend", function () {
      while (marco.firstChild && marco.firstChild !== nueva) marco.removeChild(marco.firstChild);
    }, { once: true });
  }
  botones.forEach(function (b) { b.addEventListener("click", function () { elegir(b.dataset.estilo); }); });
})();
