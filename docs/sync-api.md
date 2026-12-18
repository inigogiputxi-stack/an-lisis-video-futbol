PitchReplay — API de sincronización

1. Objetivo

Permitir que un usuario pueda trabajar con sus proyectos de PitchReplay desde Windows y iPad, manteniendo los mismos datos en ambos dispositivos.

2. Arquitectura

* Windows: aplicación de escritorio Python.
* iPad: aplicación web PWA.
* Servidor: API central de sincronización.
* Base de datos: almacenamiento persistente de proyectos.
* Almacenamiento de archivos: vídeos y resultados de análisis.

3. Identificación de proyectos

Cada proyecto tendrá un identificador único id.

Todos los dispositivos utilizarán el mismo identificador para reconocer un proyecto.

4. Endpoints previstos

Proyectos

* GET /api/v1/projects — obtener proyectos del usuario.
* GET /api/v1/projects/{id} — consultar un proyecto.
* POST /api/v1/projects — crear un proyecto.
* PUT /api/v1/projects/{id} — actualizar un proyecto.
* DELETE /api/v1/projects/{id} — eliminar un proyecto.

Sincronización

* POST /api/v1/sync — enviar cambios pendientes.
* GET /api/v1/sync/changes — recuperar cambios del servidor.

5. Control de versiones

Cada proyecto tendrá:

* revision: número de versión.
* updatedAt: fecha de última modificación.
* sync.status: local, pending, synced o conflict.
* sync.lastSyncedAt: última sincronización correcta.

Si dos dispositivos modifican el mismo proyecto, el sistema deberá detectar el conflicto y evitar sobrescribir datos silenciosamente.

6. Seguridad

* Autenticación obligatoria.
* Cada usuario solo podrá acceder a sus proyectos.
* Comunicación mediante HTTPS.
* No almacenar contraseñas en los proyectos.
* No permitir acceso público a los vídeos.

7. Funcionamiento sin conexión

El iPad podrá crear y modificar proyectos sin Internet.

Los cambios quedarán guardados localmente y pendientes de sincronización.

Cuando vuelva la conexión, se enviarán al servidor.

8. Vídeos y archivos pesados

Los vídeos se almacenarán independientemente de los datos del proyecto.

El proyecto conservará una referencia al archivo.

La carga y descarga de vídeos se implementará en una fase posterior.

9. Compatibilidad

La API deberá permitir que Windows y la PWA utilicen el mismo formato de proyecto:

schemaVersion: 1

Las futuras modificaciones del formato deberán contemplar migraciones de versiones.
