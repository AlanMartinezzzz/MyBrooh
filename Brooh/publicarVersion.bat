@echo off
rem === PUBLICAR VERSION: sube todo y abre la pagina para publicar ===
rem 1) Sube todo con subirGitHub.bat
rem 2) Abre GitHub con la version ya escrita: solo tocas "Publish release"
rem    Si esa version ya esta publicada, te pregunta y cambia sus archivos por los de hoy
rem 3) Espera a que GitHub construya los .zip, los firma y sube la firma (para actualizar con un clic)
call "%~dp0subirGitHub.bat"
if errorlevel 1 (
    echo  La subida fallo: no abro GitHub. Toma una captura para pedir ayuda.
    pause
    exit /b 1
)
gh release view v1.0.0-beta.4 --repo AlanMartinezzzz/MyBrooh >nul 2>&1
if not errorlevel 1 goto :reemplazar
echo.
echo Abriendo GitHub: revisa y toca el boton verde "Publish release".
start "" "https://github.com/AlanMartinezzzz/MyBrooh/releases/new?tag=v1.0.0-beta.4&prerelease=1&title=Brooh%%201.0%%20Beta%%204&body=Cuarta%%20beta%%20de%%20Brooh%%3A%%20di%%20%%C2%%ABOye%%20Brooh%%C2%%BB%%20y%%20platica%%20con%%20%%C3%%A9l.%%20%%2A%%2ABrooh%%20IA%%2A%%2A%%20se%%20instala%%20sola%%20con%%20un%%20s%%C3%%AD%%2C%%20abre%%20y%%20cierra%%20lo%%20que%%20le%%20pides%%20y%%20te%%20avisa%%20de%%20tus%%20tareas.%%20Tambi%%C3%%A9n%%20trae%%20la%%20%%2A%%2AAgenda%%2A%%2A%%20con%%20tus%%20entregas%%2C%%20%%2A%%2ADel%%20celular%%2A%%2A%%20para%%20pasar%%20fotos%%20a%%20la%%20compu%%2C%%20seis%%20estilos%%2C%%20Brooh%%20en%%20un%%20costado%%20y%%20videos%%20de%%20ayuda.%%0A%%0A%%2A%%2ADescarga%%2A%%2A%%20%%28abajo%%2C%%20en%%20%%2AAssets%%2A%%29%%3A%%0A-%%20%%2A%%2AWindows%%2010/11%%3A%%2A%%2A%%20%%60Brooh-Windows.zip%%60%%0A-%%20%%2A%%2AMac%%20con%%20chip%%20de%%20Apple%%20%%28M1%%E2%%80%%A6%%20o%%20A18%%20Pro%%29%%3A%%2A%%2A%%20%%60Brooh-Mac.zip%%60%%0A%%0ASi%%20ya%%20tienes%%20Brooh%%3A%%20cierra%%20Brooh%%2C%%20descarga%%20el%%20.zip%%20nuevo%%20y%%20reemplaza%%20la%%20carpeta%%20%%28tus%%20ajustes%%20y%%20tu%%20memoria%%20se%%20conservan%%29.%%0A%%0APasos%%20de%%20instalaci%%C3%%B3n%%3A%%20%%5Bdocs/instalacion.md%%5D%%28https%%3A//github.com/AlanMartinezzzz/MyBrooh/blob/main/docs/instalacion.md%%29%%0A%%0ANovedades%%3A%%20%%5BCHANGELOG%%5D%%28https%%3A//github.com/AlanMartinezzzz/MyBrooh/blob/main/CHANGELOG.md%%29%%0A%%0ARequisitos%%3A%%20%%5Bdocs/requisitos.md%%5D%%28https%%3A//github.com/AlanMartinezzzz/MyBrooh/blob/main/docs/requisitos.md%%29%%0A%%0A%%3E%%20Es%%20una%%20beta%%3A%%20si%%20algo%%20falla%%2C%%20abre%%20un%%20%%2AIssue%%2A%%20en%%20este%%20repositorio."
echo.
echo Cuando lo publiques, espero a que GitHub construya Brooh y lo firmo. No cierres esta ventana.
python "%~dp0firmar.py" firmar
if errorlevel 1 echo  No pude firmar todo: toma una captura para pedir ayuda.
pause
exit /b 0

:reemplazar
echo.
echo  La Beta 4 ya esta publicada. Puedo cambiar sus archivos por los de hoy, con el mismo nombre.
set "SIGUE="
set /p SIGUE=Escribe SI para cambiarlos: 
if /i not "%SIGUE%"=="SI" (
    echo  No cambie nada.
    pause
    exit /b 0
)
echo  GitHub construye Brooh otra vez y luego lo firmo. No cierres esta ventana.
python "%~dp0firmar.py" reemplazar
if errorlevel 1 (echo  No pude terminar: toma una captura para pedir ayuda.) else echo  Listo: la Beta 4 ya trae lo de hoy.
pause
