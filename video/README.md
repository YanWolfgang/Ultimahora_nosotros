# Última en 30

Plantilla de video vertical de NOSOTROS. Cada nota es un `nota.json`; el diseño no se toca.

## Duración (regla de Ian, 25-dic-2026)

- 20 a 25 s: un solo dato o hecho simple (unas 55 a 65 palabras).
- 35 a 45 s: hay conflicto, dos versiones o hace falta contexto (unas 95 a 120 palabras).
- Más de 1 minuto: solo los NR a fondo, no esta plantilla.
- Siempre: el hecho más fuerte en los primeros 3 segundos, sin saludo.

## Pasos

1. Cerrar y verificar el guion (largo según la regla de duración) ANTES de generar la voz.
2. Generar la voz en ElevenLabs: voz «Ian Professional clone», modelo `eleven_multilingual_v2`, **una sola toma**. Flash no: suena robótica.
3. Copiar los tiempos de cada palabra a `palabras` («segundo palabra|segundo palabra…»).
4. Elegir clips de Wikimedia Commons, solo dominio público, CC0, CC BY o CC BY-SA. Revisar su descripción: no usar un clip de otro hecho de forma que parezca el de la nota.
5. En una carpeta con `voz.mp3` y `nota.json`: `python3 plantilla.py nota.json --prueba 0.5 3 8` y mirar `hoja.jpg`.
6. `python3 plantilla.py nota.json` deja `final.mp4`.
7. Mandarlo a aprobar antes de publicar.

## nota.json

- `duracion`, `voz_fin`: segundos. `gancho_hasta`: hasta dónde van los cortes rápidos con sacudida.
- `clips`: nombre → `commons` (título del archivo) o `url`, `credito` y, si trae barras negras, `recorte` «w:h:x:y».
- `cortes`: `a` y `b` (segundos), `clip` (o `MAPA`), `src` (segundo del clip), `vel`, `x`/`y` (encuadre de 0 a 1), `zoom`, `oscuro` (0 a 1). En el gancho, un corte cada 0.5 a 0.8 s.
- `titulares`: `a`, `b`, `y`, `txt`, `tam`, `fondo`, `color`, `rot`.
- `cifras`: `a`, `b`, `n`, `txt`, `sub`, `fuente`.
- `mapa`: `base` (`mundo` o `eeuu`), `centro`, `escala`, `resalta` (nombres en inglés), `lugares`, `punto`.
- `cierre`: `a`, `fuentes`.

Ver `ejemplo.json`.
