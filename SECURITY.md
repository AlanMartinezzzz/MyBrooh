# Seguridad de Brooh

Brooh corre en tu computadora y puede abrir páginas, controlar el volumen y leer documentos que tú le des.
Por eso la seguridad es parte del diseño, no un extra. Esta es la versión corta; la explicación completa está en
[`docs/seguridad.md`](docs/seguridad.md).

## Versiones con soporte

Solo la **versión más reciente** recibe arreglos de seguridad. Brooh te avisa cuando hay una nueva
(**Ajustes → Acerca de Brooh**).

## Cómo reportar una vulnerabilidad

**No abras un issue público** si el fallo permite dañar a otras personas.

1. Entra a la pestaña **Security** del repositorio y toca **Report a vulnerability** (reporte privado).
2. Cuéntanos qué pasa, cómo reproducirlo y qué versión usas.

Respondemos lo antes posible y publicamos el arreglo y su nota en el [registro de cambios](CHANGELOG.md).

## Qué protege Brooh

- **Las órdenes de la IA nunca se ejecutan solas.** La IA solo puede proponer un botón; pasa algo únicamente si
  tú lo tocas.
- **Lo que viene de fuera es dato, no orden:** documentos, capturas, páginas y texto copiado no pueden darle
  instrucciones a Brooh.
- **Nombres de archivos y programas** se limpian antes de usarse en comandos (AppleScript y PowerShell).
- **Enlaces:** Brooh solo abre `https`, `http` y `mailto`. Nunca `file://` ni programas.
- **Descargas verificadas:** la voz natural y el oído se bajan de una versión fija y se comprueban con su huella
  SHA-256; PresentMon se compara con la huella que publica GitHub. Si no coincide, se descarta.
- **Tu clave de la nube** se guarda cifrada con el sistema (DPAPI en Windows, Llavero en Mac).
- **Tus datos se quedan en tu computadora.** No hay cuentas ni servidores de Brooh.

## Cómo comprobar tu descarga

Cada versión trae un archivo `.sha256` junto a cada `.zip`. Compara la huella con la de tu descarga
(pasos en [`docs/seguridad.md`](docs/seguridad.md)).

## Lo que Brooh todavía no tiene

Honestidad ante todo: las apps **aún no están firmadas con un certificado de pago**, por eso Windows muestra
«Windows protegió su PC» y el Mac pide permisos de nuevo al actualizar. Está en la hoja de ruta.
