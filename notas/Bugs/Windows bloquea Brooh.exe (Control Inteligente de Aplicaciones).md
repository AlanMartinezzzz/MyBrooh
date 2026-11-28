# Bug: Windows bloquea Brooh.exe
**Estado:** 🟡 Con solución temporal
**Fecha:** 2026-11-28

**Qué pasa:** al abrir `Brooh.exe` (o el acceso directo), Windows 11 muestra
"El Control Inteligente de Aplicaciones bloqueó una aplicación que podría no ser segura".

**Causa:** el `.exe` que crea PyInstaller **no está firmado digitalmente**, así que Windows
no puede comprobar quién lo publicó. El Control Inteligente de Aplicaciones (Smart App Control)
bloquea por defecto las apps sin firma y sin reputación. **No es un error de nuestro código.**
`python main.py` sí funciona porque `python.exe` está firmado.

**Soluciones:**
1. ✅ *Ahora (sin tocar la seguridad):* usar `probar.bat` para correr Brooh.
2. *Opcional:* desactivar el Control Inteligente en Seguridad de Windows →
   Control de aplicaciones y navegador. Desde la actualización de abril 2026 se puede volver a activar,
   pero si Windows avisa que el cambio es **permanente**, no hacerlo.
3. *Fase 7 (para usuarios futuros):* **firmar el .exe** con un certificado de firma de código.
   Cuando Brooh sea open source, buscar opciones de firma gratuita para proyectos de código abierto.

**Lección aprendida:** una app que funciona en mi PC no basta; para que otros la usen,
Windows tiene que confiar en ella (firma + reputación).

Relacionado: [[2026-11-28]] · [[04 - Ruta de aprendizaje]]
