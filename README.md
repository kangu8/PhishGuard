# PhishGuard

[![Pruebas de la rama principal](https://github.com/kangu8/PhishGuard/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/kangu8/PhishGuard/actions/workflows/ci.yml)

[English](README.en.md) · [Descargas](https://github.com/kangu8/PhishGuard/releases) · [Guía técnica](docs/guide.md) · [Seguridad](docs/security/threat-model.md) · [Contribuir](CONTRIBUTING.md) · [MIT](LICENSE)

Examina un correo sospechoso sin abrir sus enlaces ni ejecutar sus adjuntos. PhishGuard te permite leerlo en una vista protegida, identificar qué señales explican el riesgo y descargar un informe en PDF o JSON.

El análisis funciona en tu equipo, sin cuentas ni claves. El procesador lee archivos EML y un subconjunto de MSG Unicode en un contenedor sin red.

![Pantalla de análisis de PhishGuard](docs/assets/upload.png)

## Inicio rápido

Necesitas Docker Desktop en modo Linux o Docker Engine con Compose y el puerto 8080 libre. Desde la raíz del proyecto ejecuta esta orden. La primera compilación descarga dependencias y compila el lector QR.

```sh
docker compose up -d --build --wait
```

Abre [PhishGuard local](http://127.0.0.1:8080/). Arrastra un correo o pulsa **Elegir correo** para analizar un archivo de hasta 10 MiB. También puedes pulsar cualquiera de los cuatro ejemplos. El análisis empieza directamente, sin alta, código ni contraseña.

**Lectura del correo.** Al subir un EML o elegir un ejemplo, verás el asunto, el remitente, la fecha, los destinatarios y el cuerpo. Pulsa la flecha junto a «para» para comprobar la dirección de respuesta. Si hay dos versiones del mensaje, puedes alternar entre el formato simplificado y el texto plano. Los enlaces, imágenes y adjuntos están desactivados.

Pulsa un enlace marcado con una lupa para ver el dominio de destino sin visitarlo. En mensajes largos, pulsa **Ampliar mensaje**. Si falta un cuerpo legible y ninguna regla aporta evidencia, verás **Sin evaluar**. En ese caso, intenta guardar el correo original completo y analizarlo de nuevo.

En este [ejemplo de enlace reescrito](docs/assets/wrapped-1440.png), la lupa muestra el intermediario y el dominio incluido. El análisis suma 30 puntos por pedir acceso en un dominio distinto al del remitente y 25 por el aviso de suspensión. Los 55 puntos indican riesgo alto. Para aplicar las reglas nuevas a un correo del historial, vuelve a cargar el archivo original.

## Qué se conserva

| Datos | Tratamiento local |
| --- | --- |
| Original y adjuntos | Se eliminan al terminar el análisis. |
| Vista del cuerpo | Hasta 15 minutos en memoria. No se incluye en la base de datos ni en los informes. |
| Resultado, asunto abreviado, dominios y hashes | SQLite en un volumen local. Retención inicial de 30 días. Puedes borrar un análisis antes desde su ficha. |

Cualquiera que use el mismo perfil del navegador puede ver los resultados. Al borrar la cookie pierdes el acceso. El historial de las antiguas cuentas permanece separado. Protege el volumen y los informes descargados. Mantén el servicio en `127.0.0.1`. Las integraciones están desactivadas de fábrica.

## Demo en 90 segundos

1. Pulsa **Confirmación de reserva**. Obtendrás 0 puntos. Revisa la cobertura parcial del calendario. La ausencia de señales no garantiza que el mensaje sea legítimo.
2. Vuelve y elige **Acta del comité de revisión**. El campo de contraseña del HTML adjunto suma 55, la dirección que aparece en el nombre del remitente suma 25 y el cambio del dominio de respuesta suma 15. Total de 95 sobre 100. En **Autenticación**, un `pass` en la cabecera importada es solo una declaración.
3. Prueba [03-link.eml](tests/fixtures/synthetic/03-link.eml). Pulsa la lupa junto a `laboratorio[.]example` para ver el destino `destino[.]example`. Esta discrepancia suma 35 puntos y el cambio del dominio de respuesta suma 15. El riesgo es alto con 50 puntos.
4. Descarga el PDF y el JSON de un mismo análisis y compara sus identificadores. También puedes abrir el [informe de muestra](docs/assets/demo.pdf). En **Historial** abre un resultado y pulsa **Eliminar análisis**.

![Tres señales explican los 95 puntos del correo sintético](docs/assets/detail.png)

[Recorrido](docs/assets/demo.gif) · [Caso de 50 puntos](docs/assets/overview.png) · [Historial](docs/assets/history.png) · [Móvil](docs/assets/mobile-upload.png) · [Siete casos sintéticos](tests/fixtures/synthetic/expected.json)

Las pruebas sintéticas comprueban reglas y formatos concretos. La tasa de detección de fraude real y la de falsos positivos siguen sin medirse. El análisis estático no comprueba el contenido remoto ni descomprime archivos.

Para detener el servicio y conservar los datos, usa `docker compose down`. Para volver a iniciarlo, usa `docker compose up -d`. Si ves la interfaz anterior después de actualizar, recarga la página sin caché.

## Diseño

SQLite en volumen local simplifica las copias con un único escritor lógico y una tarea pesada a la vez. Ante un reinicio, la API comprueba las entradas y resultados pendientes. Un trabajo sin datos recuperables falla sin puntuación. Si varias máquinas necesitaran escribir a la vez, habría que reevaluar esta arquitectura.

Consulta [API, reglas y pruebas](docs/guide.md), [límites de seguridad](SECURITY.md) y [cambios](CHANGELOG.md).

[Validación y capturas](docs/validation.md) · [Integración continua](https://github.com/kangu8/PhishGuard/actions/workflows/ci.yml)
