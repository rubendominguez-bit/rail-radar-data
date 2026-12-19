# Actualizador de Ouigo para Rail Radar

Publicación activa en un repositorio público de GitHub, con GitHub Actions y GitHub Pages. Este directorio es el repositorio de publicación; no se publica el código de la app ni se incluye la clave del NAP en ningún fichero.

1. Crear el repositorio con el contenido de este directorio.
2. Guardar la clave del NAP como secreto de Actions llamado `NAP_API_KEY`.
3. Activar GitHub Pages con Source: GitHub Actions. El trabajo publica únicamente el directorio `docs` con las acciones oficiales de Pages.
4. Ejecutar «Renovar horario Ouigo» una primera vez y verificar la publicación.
5. Configurar `RailRadarOuigoManifestURL` en la app con `https://rubendominguez-bit.github.io/rail-radar-data/ouigo.json`.

El trabajo comprueba diariamente a las 06:17 UTC el último fichero GTFS validado del conjunto 1515. Descarga el enlace temporal emitido por el NAP sin enviar la clave al almacén del fichero. Valida estructura, límites, calendarios y caducidad antes de publicar. La app solo recibe el GTFS público y metadatos con hash SHA-256; nunca recibe la clave ni el enlace firmado temporal.

Si el último calendario válido ya terminó, el trabajo finaliza correctamente y vuelve a comprobarlo al día siguiente. Conserva el manifiesto sin alterar `checkedAt` y omite el despliegue. El rango refleja días de servicio de los viajes incluidos, con sus excepciones. El último día se considera válido hasta el final de la jornada UTC.

Los errores de descarga o validación se reintentan hasta tres veces. Si persisten, GitHub marca el trabajo como fallido. Los despliegues también tienen tres intentos. La programación diaria se mantiene y los cambios del publicador en main activan una comprobación adicional. Las actualizaciones de datos en docs no disparan el trabajo. La app debe comprobar la vigencia del calendario.

La publicación contiene datos programados, sin retrasos ni confirmaciones de circulación. Los avisos de ADIF y los comunicados oficiales del operador se consultan por separado.

Estado: desplegado y verificado el 1 de noviembre de 2026. La primera ejecución descargó y validó el GTFS del NAP y publicó correctamente en GitHub Pages. La renovación diaria está activada y la app tiene configurado el manifiesto público.

- Repositorio: https://github.com/rubendominguez-bit/rail-radar-data
- Manifiesto: https://rubendominguez-bit.github.io/rail-radar-data/ouigo.json
- Primera ejecución correcta: https://github.com/rubendominguez-bit/rail-radar-data/actions/runs/41310537327
