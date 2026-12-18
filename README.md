# PhishGuard

[English](README.en.md) · [Guía técnica](docs/guide.md) · [Seguridad](docs/security/threat-model.md) · [MIT](LICENSE)

Inspecciona un correo en local y descubre qué señales explican su puntuación. El procesador lee EML y un subconjunto de MSG Unicode en un contenedor sin red. No abre enlaces ni ejecuta adjuntos.

![Dos señales explican los 50 puntos del ejemplo sintético](docs/assets/detail.png)

## Inicio rápido

Desde la raíz, con Docker Desktop en modo Linux o Docker Engine con Compose y el puerto 8080 libre, ejecuta las dos órdenes siguientes. Espera a que termine el arranque antes de solicitar el código. La compilación inicial descarga dependencias y compila el lector QR.

```sh
docker compose up -d --build
docker compose exec api python -m backend.setup
```

Abre [PhishGuard local](http://127.0.0.1:8080). Introduce el código privado de un solo uso, elige usuario y contraseña de al menos 12 caracteres. El código caduca en diez minutos. Para sustituirlo antes del alta, repite la segunda orden. Tras el alta, gestiona las cuentas en **Ajustes**.

Los originales se eliminan al terminar el trabajo. El historial conserva metadatos sensibles, incluido el asunto abreviado y los dominios. La retención inicial es de 30 días. Protege el volumen y los informes descargados. Las integraciones están desactivadas de fábrica.

## Demo en 90 segundos

1. En **Nuevo análisis**, selecciona [01-control.eml](tests/fixtures/synthetic/01-control.eml). Obtendrás 0 puntos. Esto significa que ninguna regla puntuó. La cobertura se informa por separado.
2. Carga [02-reply.eml](tests/fixtures/synthetic/02-reply.eml). El dominio de respuesta cambia y suma 15 puntos.
3. En [03-link.eml](tests/fixtures/synthetic/03-link.eml), el texto muestra `laboratorio[.]example` y el enlace dirige a `destino[.]example`. Son otros 35 puntos. Total de 50, riesgo alto. Abre **Autenticación** y explica que cualquiera puede escribir un resultado SPF en una cabecera importada.
4. Descarga el PDF y compara el ID con el JSON. Vuelve al historial, elimina una muestra y comprueba el resumen.

[Ver recorrido](docs/assets/demo.gif) · [Carga](docs/assets/upload.png) · [Resumen](docs/assets/overview.png) · [Historial](docs/assets/history.png) · [Móvil](docs/assets/mobile.png)

Para detener el servicio y conservar los datos, usa `docker compose down`. Para volver a iniciarlo, usa `docker compose up -d`. Si el puerto está ocupado, detén la otra instancia antes de arrancar una segunda.

## Diseño

SQLite en volumen local simplifica las copias con un único escritor lógico y una tarea pesada a la vez. Ante un reinicio, la API comprueba las entradas y resultados pendientes. Un trabajo sin datos recuperables falla sin puntuación. Si varias máquinas necesitaran escribir a la vez, habría que reevaluar esta arquitectura.

Consulta [API, reglas y pruebas](docs/guide.md), [límites de seguridad](SECURITY.md) y [cambios](CHANGELOG.md).

[Validación y capturas](docs/validation.md)
