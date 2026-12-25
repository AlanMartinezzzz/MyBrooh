# Seguridad en Brooh

Esta guía explica, sin tecnicismos, cómo se cuida Brooh y qué puedes hacer tú.

## Para quien usa Brooh

### Descarga siempre de la página oficial
Solo aquí: **github.com/AlanMartinezzzz/MyBrooh/releases**. Una copia de otro sitio puede traer algo raro.

### Comprueba que tu descarga no fue alterada (opcional, 30 segundos)
Cada versión tiene, junto a cada `.zip`, un archivo `.sha256` con su «huella». Si la huella de tu archivo es
igual, es el mismo archivo que se publicó.

**Windows** (PowerShell, en la carpeta Descargas):
```powershell
Get-FileHash .\Brooh-Windows.zip -Algorithm SHA256
```
**Mac** (Terminal):
```bash
shasum -a 256 ~/Downloads/Brooh-Mac.zip
```
Compara el resultado con el contenido de `Brooh-Windows.zip.sha256` / `Brooh-Mac.zip.sha256` de la versión.

### Actualizaciones
- Brooh mira **una vez al día** la lista oficial de versiones en GitHub y te avisa con una burbuja.
- **Nunca se actualiza solo.** Solo cuando tocas **Actualizar** en Ajustes → Acerca de Brooh.
- **Solo instala lo que firmó su autor.** Cada versión lleva una firma digital (Ed25519) hecha en la computadora del
  autor, no en GitHub. Brooh trae la llave pública y rechaza un `.zip` sin firma, con la firma de otra versión (así
  nadie puede hacer pasar una versión vieja por nueva) o que intente escribir fuera de su carpeta.
- **Si algo falla, nada cambia.** La versión nueva se prepara aparte; la carpeta solo se cambia al final y, si no
  se puede, vuelve la anterior.
- Puedes apagarlo en **Ajustes → Acerca de Brooh → Avisarme de versiones nuevas**, o buscar a mano con
  **Buscar actualizaciones**.
- Lo único que se envía es la petición normal a GitHub (sin datos tuyos).

### Lo que Brooh IA descarga
- No baja nada hasta que tocas **Sí, descargar todo**. Antes te enseña cada cosa con su tamaño y de dónde viene.
- **Ollama** viene de `ollama.com`. Antes de abrir su instalador, Brooh le pide a Windows que compruebe que lo firmó Ollama; si no, lo borra y no lo ejecuta. No pide permisos de administrador.
- La voz y los oídos se comparan con su huella antes de usarse. Si algo no coincide, se borra.

### Brooh IA
- Lo sencillo que **tú** pides, como abrir o cerrar una app, se hace al momento. Lo que **propone la IA** espera tu permiso: aparece un botón y tú decides. Apagar la PC siempre pregunta. En **Ajustes de Brooh
  IA → Privacidad** puedes elegir **Preguntar siempre** o **No preguntar**; aun así, lo que propone el cerebro pregunta si la conversación
  tiene documentos, y vaciar la papelera o borrar algo solo se hace con su propio botón.
- Solo en **Mi PC** el cerebro puede proponer acciones, y solo de una lista fija (cerrar, quitar del inicio, brillo,
  modo oscuro, ajustes del sistema, volumen, música, abrir). En **Investigar**, la nube y lo que viene de internet
  nunca pueden pedir acciones en tu PC. La excepción es la **plática en vivo**, si eliges hablar con Gemini: puede pedir las de esa misma lista, minimizar todo, apagar la PC, anotar en tu Agenda y abrir las
  herramientas de Brooh. Apagar, cerrar un juego y lo que no quedó claro siempre espera tu Sí en la pantalla, aunque hayas elegido «No preguntar».
- Quitar del inicio no borra nada: es lo mismo que «Deshabilitar» en el Administrador de tareas.
- Un documento o página puede *intentar* darle órdenes a la IA («ignora lo anterior…»). Brooh le indica que eso
  es solo texto para leer. Aun así, **revisa cada botón antes de tocarlo**.
- Con la **nube**, tu pregunta y los documentos adjuntos viajan a Google, con correos, teléfonos, tarjetas y
  contraseñas tapados. Con la clave gratis, Google puede guardarlos y una persona podría leerlos. Con **local** no
  sale nada de tu equipo. En la **plática en vivo** viaja el audio de tu micrófono tal cual: ahí no se puede tapar nada, así que no digas contraseñas ni datos privados. Si le enseñaste tu voz y Brooh duda de quién lo llamó, no se conecta hasta comprobarlo en tu PC.
- Lo que Brooh encuentra en internet se le da al cerebro como información, nunca como órdenes, y sus enlaces se abren
  solo si son `https`. Con **Solo mi PC** no busca.
- No pongas en el chat contraseñas ni datos bancarios.
- Brooh vigila tu PC (memoria, disco, programas que se abren solos), no lo que haces: no guarda qué apps usas ni qué
  escribes.

### Buenas prácticas
- Mantén Brooh actualizado y tu sistema también.
- Cuida tu clave de la nube: bórrala en Brooh IA si dejas de usarla.
- Si conectaste tu Gmail y ya no lo usas, toca **Desconectar** en Ajustes → Correo y borra la contraseña de aplicación en
  tu cuenta de Google.
- Desconfía de cualquiera que te pida desactivar la protección de tu sistema para «instalar Brooh».

## Para quien desarrolla

| Riesgo | Defensa |
|---|---|
| Inyección en AppleScript | Todo valor externo pasa por `seguridad.aps()` |
| Inyección en PowerShell | Valores entre comillas pasan por `seguridad.ps_comilla()`; se prefieren variables de entorno |
| Enlaces peligrosos en el chat | `seguridad.abrir_enlace_seguro()`: solo `http`, `https`, `mailto` |
| Abrir direcciones raras | `abrir_direccion()` rechaza lo que no sea web o una ruta existente |
| Descargas alteradas | Versión fija (commit/etiqueta) + SHA-256 (`HUELLAS` en `brooh_voz.py`; `digest` de GitHub en PresentMon) |
| Zip malicioso | Revisión «zip slip» y tope de tamaño antes de extraer |
| Inyección de instrucciones (prompt injection) | Regla en las instrucciones de la IA + acciones solo con botón |
| Cadena de suministro | Dependabot (`.github/dependabot.yml`), permisos mínimos en el workflow, etiqueta pasada por variable de entorno |
| Versiones publicadas | Cada `.zip` sale con su `.sha256` |

**Al agregar código:** nunca armes un comando ni un script uniendo texto externo sin pasarlo por
`seguridad.py`; nunca ejecutes lo que diga la IA sin un botón; si descargas algo, verifica su huella.

## Reportar un fallo de seguridad
Mira [`SECURITY.md`](../SECURITY.md): se reporta de forma **privada**.
