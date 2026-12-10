# nosotros-fotos

Repo para que Claude baje fotos libres de Wikimedia Commons
para los carruseles ÚLTIMA NOTICIA de NOSOTROS.

1. Claude hace push de `pedidos/<id>.txt` con una foto por renglón.
2. La Action `nosotros-fotos` las baja y deja `fotos/<id>/01.jpg…` y `fotos/<id>/meta.json`
   (autor, licencia, página) y mueve el pedido a `pedidos/hecho/`.
3. Claude hace pull y arma las láminas.

## Telegram

Claude hace push de `envios/<id>/` (láminas `01.jpg…` y `mensaje.txt`). La Action `telegram`
manda el álbum y el texto al bot y deja `ENVIADO.txt` (o `ERROR.txt`).
Necesita los secrets del repo `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID`.

## Respuestas de Ian (redacción)

La Action `telegram-respuestas` lee cada 5 minutos lo que Ian le escribe al bot y lo guarda en
`respuestas/<AAAAMMDD>.txt` (`HH:MM | id | responde_a | texto`, hora CDMX). Para forzar una lectura
al momento, haz push de cualquier archivo en `respuestas/pedir/`.
Las automatizaciones de redacción guardan su estado del día en `redaccion/<AAAAMMDD>/`.
El bot principal tiene un webhook (Worker `despertador-ultima-noticia`), así que la redacción usa un
segundo bot: secret `TELEGRAM_REDACCION_TOKEN` (mismo `TELEGRAM_CHAT_ID`; Ian debe mandarle /start).
