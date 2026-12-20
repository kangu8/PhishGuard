# PhishGuard

[![Pruebas de la rama principal](https://github.com/kangu8/PhishGuard/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kangu8/PhishGuard/actions/workflows/ci.yml)

[English](README.en.md) · [Descargar](https://github.com/kangu8/PhishGuard/releases/latest) · [Guía técnica](docs/guide.md) · [Seguridad](SECURITY.md) · [Licencia MIT](LICENSE)

PhishGuard analiza **correos, capturas, PDF y enlaces** en tu equipo. Puedes leer un correo EML, comparar el texto de un botón con su destino y ver qué señales han elevado el riesgo. El procesador trabaja sin red. La vista del mensaje bloquea los enlaces, las imágenes y los adjuntos.

![Pantalla de inicio con el selector de archivos y cinco ejemplos de correo](docs/assets/upload.png)

## Puesta en marcha

[Guía paso a paso](docs/start.md) · [Demostración animada](docs/assets/demo.gif) · [Resultados de las pruebas](docs/validation.md)

Descarga y extrae [PhishGuard-0.5.0.zip](https://github.com/kangu8/PhishGuard/releases/download/v0.5.0/PhishGuard-0.5.0.zip). Necesitas Docker con Compose, contenedores Linux y el puerto 8080 libre.

- **Windows** · Con Docker Desktop instalado, abre `PhishGuard.cmd`. El navegador se abrirá cuando la aplicación esté lista.
- **Linux, macOS o terminal de Windows** · Ejecuta el comando de abajo desde la carpeta que contiene `compose.yaml`.

```sh
docker compose up -d --build --wait
```

La primera compilación descarga dependencias y compila el lector de códigos QR. Cuando termine, abre [PhishGuard](http://127.0.0.1:8080/). Pulsa **Elegir archivos** para analizar hasta ocho archivos. El límite es de 10 MiB por EML o MSG y de 5 MiB por PDF o imagen PNG, JPG o WebP. También puedes empezar con cualquiera de los cinco ejemplos, sin crear una cuenta.

Si solo tienes un enlace, pulsa **Analizar URL**. El motor revisa la dirección sin abrirla. Los PDF se examinan de forma parcial, incluyendo enlaces y códigos QR en imágenes compatibles. Desde **Historial** puedes consultar estadísticas de 7 o 30 días.

Para actualizar desde la 0.4.0, haz una copia del volumen y conserva el nombre del proyecto de Compose. Los análisis guardados mantienen su puntuación. Si quieres aplicar las reglas nuevas, vuelve a cargar el original.

## Cómo interpretar un resultado

Si recibiste una captura de SMS, carga la imagen con **Elegir archivos**. El procesador identifica códigos QR y extrae texto en castellano e inglés mediante OCR local. La lectura puede ser incompleta. La imagen y la transcripción no aparecen en los informes.

[Ejemplo con una captura](docs/assets/image-result.png) · [Selección en el móvil](docs/assets/selection-mobile.png)

En un correo selecciona **Ver en el correo** para localizar la evidencia en la vista protegida. En el historial puedes buscar dominios, IP y huellas SHA-256, agrupar mensajes que comparten destino, revisar duplicados y exportar o eliminar una selección. Tu valoración privada no cambia la puntuación.

El ejemplo **Cuenta suspendida** anuncia una suspensión y pide verificar la cuenta. Al pulsar la lupa junto a «Verificar cuenta» se ven dos dominios. El primero corresponde al servicio que reescribió el enlace. El segundo se ha extraído de la propia dirección, sin visitar la página.

![El enlace de verificación lleva a otro dominio y el asunto anuncia una suspensión](docs/assets/wrapped-1440.png)

El acceso en otro dominio suma **30 puntos** y el aviso de suspensión añade **25**. Con **55 de 100**, el riesgo es alto. Un servicio de acceso externo también puede ser legítimo. Comprueba el aviso desde la aplicación que usas habitualmente.

Cada una de las [30 reglas](docs/guide.md) puntúa una sola vez. Si el cuerpo es ilegible y faltan señales, verás **Sin evaluar**. Un resultado de cero tampoco garantiza que el mensaje sea legítimo.

## Privacidad e historial

| Datos | Dónde quedan |
| --- | --- |
| Original y adjuntos | Se eliminan al terminar el análisis. |
| Vista del cuerpo | Hasta 15 minutos en memoria. Se excluye de la base de datos y de los informes. |
| Resultado, asunto abreviado, dominios y hashes | SQLite en un volumen local durante 30 días por defecto. Puedes eliminar cada resultado desde su ficha. |

El historial pertenece al perfil del navegador. Quien tenga acceso a ese perfil puede consultarlo. Si borras la cookie, perderás el acceso. Mantén el servicio en `127.0.0.1` y revisa los archivos PDF, JSON y CSV antes de compartirlos. Las integraciones opcionales están desactivadas por defecto.

## Cuatro casos para probar

| Correo | Puntos | Qué mirar |
| --- | ---: | --- |
| Confirmación de reserva | 0 | El calendario adjunto limita la cobertura. |
| [03-link.eml](tests/fixtures/synthetic/03-link.eml) | 50 | La etiqueta y el destino del enlace difieren (+35). La respuesta va a otro dominio (+15). |
| Cuenta suspendida | 55 | Un enlace de acceso externo (+30) coincide con un aviso de suspensión (+25). |
| Acta del comité de revisión | 95 | El adjunto HTML contiene un campo de contraseña (+55). El nombre del remitente muestra otra dirección (+25) y cambia el dominio de respuesta (+15). |

En **Autenticación**, un `pass` indica lo que declara la cabecera importada. PhishGuard no puede confirmar quién la añadió. Desde el detalle puedes descargar [un informe como este](docs/assets/demo.pdf) o exportar los datos en JSON. El CSV reúne los dominios e IP neutralizados y los hashes de los adjuntos.

[Vista del correo](docs/assets/detail.png) · [Historial](docs/assets/history.png) · [Móvil](docs/assets/wrapped-390.png) · [Pruebas y capturas](docs/validation.md)

## Límites y mantenimiento

El motor inspecciona el contenido local y admite parte del formato MSG Unicode. No sigue redirecciones ni descomprime archivos. Las pruebas usan mensajes sintéticos. Queda por medir la precisión sobre correo real.

Para parar sin perder los datos, usa `docker compose down`. Para arrancar de nuevo, ejecuta `docker compose up -d`.

[API, arquitectura y copias](docs/guide.md) · [Modelo de amenazas](docs/security/threat-model.md) · [Cambios por versión](CHANGELOG.md)
