# Guía de uso

## Brooh dormido
Brooh descansa en un pequeño trapecio pegado al borde de arriba de tu pantalla, con los ojos cerrados.
Pasa el mouse **justo encima del trapecio** para despertarlo (o haz clic, si desactivaste "Abrir al pasar el mouse").

## Brooh despierto: la pantalla
Al despertar, el trapecio crece y se vuelve una pantalla con los ojos de Brooh. Abajo está la **barra de botones**:
| Botón | Qué hace |
|---|---|
| 📄 | Word a PDF |
| 🔔 ✓ 💬 | Recordatorios, Tareas del día, Pregúntale a Brooh (próximamente) |
| ⚙ | Opciones y Vista |
| ⏻ (rojo) | Salir de Brooh |
Al elegir algo, la pantalla lo muestra. La **✕** de la esquina regresa a los ojos.

## Word a PDF
1. Presiona el botón 📄 de la barra.
2. Arrastra tus archivos `.doc` o `.docx` a la zona punteada de la pantalla, o haz clic en ella para elegirlos.
   También puedes soltar archivos directamente sobre Brooh.
3. Presiona **Convertir a PDF**.
4. El PDF se guarda en la misma carpeta que el original. Usa **Abrir carpeta** para verlo.

**Requisitos:** [LibreOffice](https://www.libreoffice.org/) (gratis) o Microsoft Word instalado.

**Si algo falla:** el mensaje de error aparece en la isla. El detalle completo se guarda en
`C:\Users\<tu usuario>\.brooh\errores.log`.

## Opciones (⚙)
| Opción | Qué hace |
|---|---|
| Abrir al pasar el mouse | Si está apagado, Brooh despierta con un clic |
| Iniciar con Windows | Abre Brooh al encender la computadora |
| Moverlo libremente | Permite arrastrar a Brooh a cualquier lugar |
| Vista · Tema | Tema claro (próximamente) |
| Vista · Centrar | Regresa a Brooh al centro de arriba |
| Vista · Ocultar | Esconde a Brooh en la bandeja del sistema (junto al reloj) |

Para volver a mostrar Brooh oculto: clic en su ícono de la bandeja del sistema.

## Dónde guarda Brooh sus datos
| Qué | Dónde |
|---|---|
| Configuración | `C:\Users\<tu usuario>\.brooh\config.json` |
| Registro de errores | `C:\Users\<tu usuario>\.brooh\errores.log` |
| Programa instalado | `C:\Users\<tu usuario>\AppData\Local\Brooh` |
