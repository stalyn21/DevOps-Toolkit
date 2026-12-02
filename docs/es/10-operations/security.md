# Seguridad en operaciones

## Acceso de emergencia

- El trabajo diario no necesita permisos en producción.
- En un incidente: elevación temporal, con motivo, que vence sola y deja registro.
- Una cuenta *break-glass* para cuando cae el proveedor de identidad: claves en una caja fuerte, alerta en cada uso, probada cada trimestre.
- Nadie por sí solo puede borrar producción **y** sus respaldos.

## Respaldos que sobreviven a un ataque

El ransomware busca primero los respaldos.

| Control | Por qué |
|---|---|
| Otra cuenta, otras credenciales | Las de producción no llegan |
| Inmutables (object lock), con plazo | Ni quien administra los borra |
| Quien escribe no lee ni borra | El servidor de la base se compromete primero |
| Cifrados, con la clave en otro lugar | Una copia perdida es una fuga |
| Retención mayor que la detección | Si tardas 30 días en enterarte, 7 días de respaldos están todos mal |
| Firmados o con el checksum en otro lugar | El checksum junto al archivo detecta accidentes, no atacantes |

La clave de cifrado merece su propio respaldo, y un simulacro: sin ella no hay respaldo.

## Restaurar también es un riesgo

- Una copia de producción en pruebas tiene los mismos datos: enmascárala, o protégela igual.
- Restaurada, puede enviar correos o cobrar otra vez: sin red, o con los jobs apagados.
- Devuelve usuarios y permisos ya revocados, y datos cuyo borrado alguien pidió. Repite esos cambios.
- `pg_restore` ejecuta el SQL del archivo: si el origen no es de confianza, en un servidor aislado.

## Un incidente de seguridad

Distinto a los demás en tres cosas: hay un adversario, que puede estar leyendo el canal; la evidencia importa, así que **aísla en lugar de borrar**; y puede haber plazos legales. Ver [Seguridad](../09-security/security.md).

## Comandos peligrosos

- En `psql`, `BEGIN` antes de un `DELETE`, mira el número de filas, y solo entonces `COMMIT`.
- En scripts, `"${var:?}"` antes de `rm -rf`.
- Un prompt de otro color en producción, y el nombre del entorno escrito a mano para confirmar.
- Protección contra borrado en la nube y `prevent_destroy` en lo que tiene datos.
- Para lo que se repite: un script revisado con `--dry-run`, no un comando del historial.

## Controles que crean caídas

Certificados vencidos, rotaciones sin solapamiento, un servicio de autorización como punto único de falla, límites que bloquean tus propios reintentos. Inclúyelos en los simulacros.

## Postmortems y runbooks

Describen cómo tumbar el sistema. Sin secretos, datos de clientes ni detalles explotables si se publican, y nunca con contraseñas en un runbook: un enlace al gestor.
