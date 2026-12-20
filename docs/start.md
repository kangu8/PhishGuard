# Primer análisis / First scan

## Castellano

En Windows, tras instalar Docker Desktop y extraer el ZIP, haz doble clic en `PhishGuard.cmd`. Espera a que se abra el navegador. Si prefieres usar la terminal, sigue los pasos que hay a continuación.

En Linux y macOS abre la terminal en la carpeta extraída. Comprueba que `docker compose version` funciona y continúa en el paso 3. No necesitas instalar Tesseract por separado.

1. Si usas Windows, instala y abre [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/). Espera a que termine de arrancar y usa contenedores Linux. Para otros sistemas, consulta la [instalación de Compose](https://docs.docker.com/compose/install/). La primera compilación requiere conexión.
2. Extrae el ZIP en una carpeta. En el explorador, busca el archivo `compose.yaml`. Abre la terminal en esa misma carpeta. En Windows puedes escribir `powershell` en la barra de direcciones del explorador y pulsar Intro.
3. Ejecuta las órdenes de abajo. La primera comprueba que Compose está disponible. La segunda prepara la aplicación y la deja ejecutándose. La primera vez puede tardar varios minutos.

```sh
docker compose version
docker compose up -d --build --wait
```

4. Abre [PhishGuard en tu equipo](http://127.0.0.1:8080/). Pulsa **Cuenta suspendida**. Debes ver 55 puntos. Pulsa la lupa para comparar el intermediario y el destino del enlace. Puedes eliminar la prueba desde la ficha.
5. Para analizar un correo guarda el mensaje original como EML. Evita copiar solo su texto, ya que perderías cabeceras y destinos de enlaces. Para un lote, selecciona hasta ocho archivos en **Elegir archivos**. Si solo tienes una dirección, usa **Analizar URL** y pégala en el cuadro de la aplicación.

## English

On Windows, install Docker Desktop, extract the ZIP and double-click `PhishGuard.cmd`. Wait for the browser to open. For a terminal installation, follow the steps below.

On Linux and macOS open a terminal in the extracted folder. Check that `docker compose version` works and continue at step 3. Tesseract is included in the worker.

1. On Windows, install and open [Docker Desktop](https://docs.docker.com/desktop/setup/install/windows-install/). Wait for it to start and use Linux containers. For other platforms, see [Compose installation](https://docs.docker.com/compose/install/). The first build requires internet access.
2. Extract the ZIP and open a terminal in the folder containing `compose.yaml`. On Windows you can type `powershell` into File Explorer’s address bar and press Enter.
3. Run the two commands above. The first checks that Compose is available. The second builds and starts the app. The initial build may take several minutes.
4. Open [local PhishGuard](http://127.0.0.1:8080/), choose **EN** and select **Account suspended**. Expect 55 points. Select the magnifying glass to compare the intermediary and the embedded destination. You can delete the example from the result view.
5. Save the original email as EML to preserve headers and link destinations. Use **Choose files** for a batch of up to eight files. If you have just a link, select **Check URL** and paste it into the application.

## Uso diario / Everyday use

| Tarea / Task | Comando / Command |
| --- | --- |
| Comprobar servicios / Check services | `docker compose ps` |
| Detener y mantener el historial / Stop and keep history | `docker compose down` |
| Volver a abrir / Start again | `docker compose up -d --wait` |

Si no carga la web, comprueba que Docker está abierto y que el puerto 8080 está libre. Si cambias de versión, conserva el perfil del navegador, el origen local y el [nombre de proyecto](https://docs.docker.com/compose/how-tos/project-name/). Haz una [copia](guide.md) antes de actualizar. No uses `down -v` para detener el servicio porque elimina los volúmenes del proyecto.

If the page fails to load, check Docker and port 8080. Keep the same browser profile, local origin and [project name](https://docs.docker.com/compose/how-tos/project-name/) across upgrades. Make a [backup](guide.md) first. Avoid `down -v` when stopping the app because it removes project volumes.
