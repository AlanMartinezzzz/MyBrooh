@echo off
rem === PUBLICAR VERSION: sube todo y abre la pagina para publicar ===
rem 1) Sube todo con subirGitHub.bat
rem 2) Abre GitHub con la version ya escrita: solo tocas "Publish release"
rem 3) Espera a que GitHub construya los .zip, los firma y sube la firma (para actualizar con un clic)
call "%~dp0subirGitHub.bat"
if errorlevel 1 (
    echo  La subida fallo: no abro GitHub. Toma una captura para pedir ayuda.
    pause
    exit /b 1
)
echo.
echo Abriendo GitHub: revisa y toca el boton verde "Publish release".
start "" "https://github.com/AlanMartinezzzz/MyBrooh/releases/new?tag=v1.0.0-beta.4&prerelease=1&title=Brooh%%201.0%%20Beta%%204&body=Cuarta%%20beta%%20de%%20Brooh%%3A%%20la%%20%%2A%%2ARepisa%%2A%%2A%%20%%28guarda%%20archivos%%20mientras%%20trabajas%%29%%2C%%20el%%20%%2A%%2Amini%%20Brooh%%2A%%2A%%20con%%20siete%%20personajes%%20en%%20p%%C3%%ADxeles%%2C%%20ventanas%%20que%%20se%%20ajustan%%20de%%20tama%%C3%%B1o%%2C%%20traducci%%C3%%B3n%%20en%%20la%%20captura%%20y%%20muchos%%20arreglos.%%0A%%0A%%2A%%2ADescarga%%2A%%2A%%20%%28abajo%%2C%%20en%%20%%2AAssets%%2A%%29%%3A%%0A-%%20%%2A%%2AWindows%%2010/11%%3A%%2A%%2A%%20%%60Brooh-Windows.zip%%60%%0A-%%20%%2A%%2AMac%%20con%%20chip%%20de%%20Apple%%20%%28M1%%E2%%80%%A6%%20o%%20A18%%20Pro%%29%%3A%%2A%%2A%%20%%60Brooh-Mac.zip%%60%%0A%%0ASi%%20ya%%20tienes%%20Brooh%%3A%%20cierra%%20Brooh%%2C%%20descarga%%20el%%20.zip%%20nuevo%%20y%%20reemplaza%%20la%%20carpeta%%20%%28tus%%20ajustes%%20y%%20tu%%20memoria%%20se%%20conservan%%29.%%0A%%0APasos%%20de%%20instalaci%%C3%%B3n%%3A%%20%%5Bdocs/instalacion.md%%5D%%28https%%3A//github.com/AlanMartinezzzz/MyBrooh/blob/main/docs/instalacion.md%%29%%0A%%0ANovedades%%3A%%20%%5BCHANGELOG%%5D%%28https%%3A//github.com/AlanMartinezzzz/MyBrooh/blob/main/CHANGELOG.md%%29%%0A%%0ARequisitos%%3A%%20%%5Bdocs/requisitos.md%%5D%%28https%%3A//github.com/AlanMartinezzzz/MyBrooh/blob/main/docs/requisitos.md%%29%%0A%%0A%%3E%%20Es%%20una%%20beta%%3A%%20si%%20algo%%20falla%%2C%%20abre%%20un%%20%%2AIssue%%2A%%20en%%20este%%20repositorio."
echo.
echo Cuando lo publiques, espero a que GitHub construya Brooh y lo firmo. No cierres esta ventana.
python "%~dp0firmar.py" firmar
if errorlevel 1 echo  No pude firmar todo: toma una captura para pedir ayuda.
pause
