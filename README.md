# PhishGuard

[English](README.en.md) · [Guía técnica](docs/guide.md) · [Seguridad](docs/security/threat-model.md) · [MIT](LICENSE)

Inspecciona un correo en local y descubre qué señales explican su puntuación. El procesador lee EML y un subconjunto de MSG Unicode en un contenedor sin red. No abre enlaces ni ejecuta adjuntos.

![Pantalla de análisis de PhishGuard](docs/assets/upload.png)

## Inicio rápido

Necesitas Docker Desktop en modo Linux o Docker Engine con Compose y el puerto 8080 libre. Desde la raíz del proyecto ejecuta esta orden. La primera compilación descarga dependencias y compila el lector QR.

```sh
docker compose up -d --build --wait
```

Abre [PhishGuard local](http://127.0.0.1:8080/). Arrastra un correo o pulsa **Elegir correo** para analizar un archivo de hasta 10 MiB. También puedes pulsar cualquiera de los cuatro ejemplos. El análisis empieza directamente, sin alta, código ni contraseña.

**Lectura del correo.** Al subir un EML o elegir un ejemplo, verás el asunto, el remitente, la fecha, los destinatarios y el cuerpo. Pulsa la flecha junto a «para» para comprobar la dirección de respuesta. Si hay dos versiones del mensaje, puedes alternar entre el formato simplificado y el texto plano. Los enlaces, imágenes y adjuntos están desactivados.

**Privacidad.** El original se elimina al terminar. La vista del cuerpo solo se sirve desde memoria durante un máximo de 15 minutos. No se incluye en el historial persistente ni en las exportaciones. El historial conserva metadatos sensibles, entre ellos el asunto abreviado y los dominios. La retención inicial es de 30 días. Una cookie local permite recuperar los resultados en el mismo perfil del navegador. Cualquiera que use ese perfil puede verlos. Al borrar la cookie pierdes el acceso. El historial de cuentas anteriores permanece separado. Protege el volumen y los informes descargados. Las integraciones están desactivadas de fábrica.

## Demo en 90 segundos

1. Pulsa **Confirmación de reserva**. Obtendrás 0 puntos. Revisa la cobertura parcial del calendario. La ausencia de señales no garantiza que el mensaje sea legítimo.
2. Vuelve y elige **Acta del comité de revisión**. El campo de contraseña del HTML adjunto suma 55, la dirección que aparece en el nombre del remitente suma 25 y el cambio del dominio de respuesta suma 15. Total de 95 sobre 100. En **Autenticación**, un `pass` en la cabecera importada es solo una declaración.
3. Prueba [03-link.eml](tests/fixtures/synthetic/03-link.eml). El cambio de dominio de respuesta suma 15 y la discrepancia entre el texto y el destino del enlace suma 35. El riesgo es alto con 50 puntos.
4. Compara los identificadores del [PDF de ejemplo](docs/assets/demo.pdf) y del JSON del mismo análisis. En **Historial** abre un resultado y pulsa **Eliminar análisis**.

![Tres señales explican los 95 puntos del correo sintético](docs/assets/detail.png)

[Recorrido](docs/assets/demo.gif) · [Caso de 50 puntos](docs/assets/overview.png) · [Historial](docs/assets/history.png) · [Móvil](docs/assets/mobile-upload.png) · [Siete casos sintéticos](tests/fixtures/synthetic/expected.json)

Las pruebas sintéticas comprueban reglas y formatos concretos. La tasa de detección de fraude real y la de falsos positivos siguen sin medirse. El análisis estático no comprueba el contenido remoto ni descomprime archivos.

Para detener el servicio y conservar los datos, usa `docker compose down`. Para volver a iniciarlo, usa `docker compose up -d`. Si ves la interfaz anterior después de actualizar, recarga la página sin caché.

## Diseño

SQLite en volumen local simplifica las copias con un único escritor lógico y una tarea pesada a la vez. Ante un reinicio, la API comprueba las entradas y resultados pendientes. Un trabajo sin datos recuperables falla sin puntuación. Si varias máquinas necesitaran escribir a la vez, habría que reevaluar esta arquitectura.

Consulta [API, reglas y pruebas](docs/guide.md), [límites de seguridad](SECURITY.md) y [cambios](CHANGELOG.md).

[Validación y capturas](docs/validation.md)
