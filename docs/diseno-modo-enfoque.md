# Diseño de luz del modo enfoque

Guía de iluminación, fondos y legibilidad del modo enfoque de Brooh. Está pensada para sesiones largas de
lectura, números y programación (estudiantes, ingenieros y administradores), de día y de noche.

## Principios

1. **El centro siempre limpio.** La luz de enfoque vive en las orillas de la pantalla. El 56 % central
   nunca se tiñe, para que el texto de tus documentos conserve su color y contraste.
2. **Frío de día, cálido de noche.** La luz azul ayuda a estar alerta por la mañana. De noche retrasa el
   sueño, así que la luz baja de temperatura (ámbar) y de intensidad.
3. **Nunca blanco puro ni negro puro.** `#FFFFFF` sobre `#000000` produce halos y deslumbra en sesiones
   largas. Se usan blancos rotos y negros azulados o cálidos.
4. **Nada cambia a media concentración.** La luz se fija al empezar una sesión y solo cambia en una pausa.
5. **El color nunca es la única señal.** Todo estado lleva ícono o texto (⏸, «en pausa», «Agua en 8 min»).

## 1. Franjas horarias

| Franja | Horario | Temperatura | Viñeta (HEX) | Intensidad* | Acento del reloj | Calidez de Brooh | Contraste objetivo |
|---|---|---|---|---|---|---|---|
| ☀ Mañana | 06:00–11:59 | 6000 K, neutra-fría | `#5B9BE0` | 0.50 | `#7DB6FF` | 0 % | Alto (≥ 12:1 en texto) |
| 🌤 Tarde | 12:00–17:29 | 5000 K, neutra | `#4C9FB8` | 0.44 | `#6CC7CF` | 5 % | Alto (≥ 12:1) |
| 🌇 Atardecer | 17:30–19:59 | 4000 K, cálida | `#E0965E` | 0.40 | `#F2AE76` | 15 % | Alto (≥ 12:1) |
| ☾ Noche | 20:00–23:59 | 3000 K, cálida | `#C47A48` | 0.32 | `#E8A97A` | 28 % | Medio-alto (≈ 10–14:1), sin brillos fuertes |
| 🌙 Madrugada | 00:00–05:59 | 2200 K, muy cálida | `#A8603E` | 0.24 | `#D69A78` | 40 % | Medio (≈ 8–12:1), todo más tenue |

\* Intensidad = opacidad máxima de la viñeta en las esquinas (0 a 1). En las orillas llega a ~45 % de ese
valor y en el centro es 0. El usuario la multiplica con **Suave (×0.6)**, **Media (×1.0)** o **Fuerte (×1.35)**;
el tope absoluto es 0.70.

**Por qué así**
- *Mañana:* lectura y números con máxima nitidez. El azul suave en las orillas marca «estoy en modo enfoque»
  sin cansar.
- *Tarde:* baja la energía. Un verde-azulado (teal) es menos frío y calma sin dar sueño.
- *Atardecer:* el ambiente ya es cálido. Una pantalla muy azul choca con la luz del cuarto y cansa la vista.
- *Noche:* menos azul y menos intensidad para no retrasar el sueño. Brooh también se vuelve más cálido.
- *Madrugada:* lo mínimo indispensable: tenue, cálido y sin destellos.

## 2. Transiciones

| Situación | Qué pasa |
|---|---|
| Sin sesión | La franja sigue el reloj de Windows y se revisa cada minuto. Brooh solo cambia su calidez cuando está dormido, para que no se note el salto. |
| Al empezar una sesión | La franja **se fija** para todo el bloque. |
| Cambia la hora durante el bloque | Nada cambia. La nueva luz espera a la siguiente **pausa del cuerpo** (cada 15 min) y entonces se mezcla en **60 s**. |
| El usuario elige otra luz | Se aplica de inmediato, pero con la misma mezcla de 60 s. |
| Pausa | La viñeta se desvanece (≈ 1.5 s). Volver al enfoque la trae de regreso. |
| Video o juego en pantalla completa | La viñeta desaparece mientras dure. |

**Modos:** `Automático` (recomendado) o una franja fija: Mañana, Tarde, Atardecer, Noche, Madrugada.
Se cambia con el botón de luz en la pantalla del modo enfoque y se guarda en la configuración
(`luz_enfoque`, `intensidad_enfoque`).

## 3. Fondos y efectos por franja

Superficies recomendadas para paneles, tarjetas y ventanas del modo enfoque (sin `#FFFFFF` ni `#000000`):

| Franja | Fondo oscuro | Texto sobre oscuro | Contraste | Fondo claro | Texto sobre claro | Contraste |
|---|---|---|---|---|---|---|
| Mañana | `#161A22` | `#E6EAF0` | 14.4:1 | `#F4F6F9` | `#1E2330` | 14.5:1 |
| Tarde | `#151B1E` | `#E4E9EA` | 14.2:1 | `#F3F5F4` | `#1F2528` | 14.2:1 |
| Atardecer | `#1A1714` | `#EDE6DC` | 14.4:1 | `#F6F1EA` | `#2A2420` | 13.6:1 |
| Noche | `#15120F` | `#E6DDD0` | 13.9:1 | — (no recomendado) | — | — |
| Madrugada | `#110F0D` | `#D9CFC0` | 12.4:1 | — (no recomendado) | — | — |

De noche y de madrugada no se recomienda el tema claro: una superficie clara grande deslumbra en un cuarto
oscuro.

**Efectos de luz ambiental**

| Efecto | Estado | Detalle |
|---|---|---|
| Viñeta de foco | ✅ Implementado | Degradado radial ovalado del tamaño del monitor. Transparente hasta el 56 % del radio, 45 % de la intensidad al 72 % y 100 % en las esquinas. Transparente al mouse y excluido de capturas. |
| Aura del reloj | ✅ Implementado | Halo del color de acento alrededor del reloj que «respira» muy lento (ciclo ≈ 5.7 s, opacidad 26–52 de 255). Solo mientras corre el tiempo. |
| Calidez de Brooh | ✅ Implementado | Ojos, brillo y «z» de Brooh se mezclan hacia ámbar (`#FFE8CD`, `#FFB078`) según la tabla de franjas. Solo en tema oscuro; se apaga con `brooh_calido: false`. |
| Halo de lectura | 💡 Opcional, futuro | Una luz muy tenue (opacidad ≤ 6 %) en el centro de la ventana activa. Útil de noche, pero requiere seguir la ventana. |

## 4. Accesibilidad y legibilidad

Contrastes medidos sobre el panel de Brooh (`#18191F`) y la cara del reloj (`#2A2E3A`):

| Elemento | Color | Sobre panel | Sobre reloj | Uso permitido |
|---|---|---|---|---|
| Texto principal | `#E2E8F2` | 14.2:1 | 11.0:1 | Todo |
| Texto suave | `#969AAA` | 6.3:1 | 4.8:1 | Etiquetas y botones secundarios |
| Texto gris | `#6E7482` | 3.7:1 | 2.9:1 | Solo decoración o desactivado, **nunca** información |
| Acento mañana | `#7DB6FF` | 8.4:1 | 6.5:1 | Texto de estado y anillo |
| Acento tarde | `#6CC7CF` | 8.9:1 | 6.9:1 | Ídem |
| Acento atardecer | `#F2AE76` | 9.3:1 | 7.2:1 | Ídem |
| Acento noche | `#E8A97A` | 8.7:1 | 6.7:1 | Ídem |
| Acento madrugada | `#D69A78` | 7.3:1 | 5.6:1 | Ídem |

**Reglas**
1. **Reloj:** números en negrita de 13 pt o más (10.5 pt si lleva horas, «1:37:12»), en el texto principal y
   nunca en el color de acento. Contraste ≥ 7:1.
2. **Etiquetas y tareas:** ≥ 4.5:1 (WCAG AA) y 8–9 pt como mínimo. El texto gris no lleva información.
3. **Estado sin depender del color:** pausa = ⏸ + «en pausa» + anillo gris; corriendo = anillo de color;
   próxima pausa = ícono + texto («💧 Agua en 8 min»).
4. **La viñeta no toca el contenido:** el centro siempre queda limpio, con un máximo de 0.70 en las esquinas.
5. **Movimiento tranquilo:** nada parpadea. Los ciclos son de 4 s o más y las mezclas de color de 60 s.
   Las animaciones de entrada duran menos de 1 s.
6. **Sin texto sobre degradados fuertes:** el texto siempre va sobre superficies sólidas (tarjetas, píldora).
7. **Nitidez:** las imágenes se reducen una sola vez al tamaño exacto de la pantalla (según la escala de
   Windows) y se dibujan pixel por pixel.
8. **Mínimo para tocar:** botones de 18 px de alto o más y 4 px de separación.
