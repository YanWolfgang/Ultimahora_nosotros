"""Lee lo que Ian le contesta al bot y lo guarda en respuestas/<AAAAMMDD>.txt (hora de CDMX).

Solo guarda mensajes del chat TELEGRAM_CHAT_ID. Lleva el último update leído en respuestas/offset.txt.
Formato de cada renglón:  HH:MM | <id_mensaje> | <responde_a_id o -> | texto (saltos de línea como ' / ')
"""
import os, sys, requests
from datetime import datetime, timezone, timedelta

# Usa el bot de redacción (el principal tiene webhook al Worker despertador-ultima-noticia)
TOKEN = os.environ.get("TELEGRAM_REDACCION_TOKEN") or os.environ.get("TELEGRAM_BOT_TOKEN")
CHAT = os.environ.get("TELEGRAM_CHAT_ID")
if not TOKEN or not CHAT:
    print("Faltan los secrets TELEGRAM_BOT_TOKEN y TELEGRAM_CHAT_ID"); sys.exit(1)
API = f"https://api.telegram.org/bot{TOKEN}"
OFF = "respuestas/offset.txt"
MX = timezone(timedelta(hours=-6))  # CDMX sin horario de verano

offset = int(open(OFF).read().strip()) if os.path.exists(OFF) else 0
# Ian autorizó (10-dic-2026) desconectar el webhook viejo del Worker despertador-ultima-noticia
if os.path.exists("respuestas/pedir/desconectar-webhook.txt"):
    d = requests.post(f"{API}/deleteWebhook", timeout=30).json()
    print("deleteWebhook:", d.get("ok"), d.get("description"))
r = requests.get(f"{API}/getUpdates", params={"offset": offset, "timeout": 0, "allowed_updates": '["message","callback_query"]'}, timeout=60)
if r.status_code == 409:
    from urllib.parse import urlparse
    w = requests.get(f"{API}/getWebhookInfo", timeout=30).json().get("result", {})
    host = urlparse(w.get("url") or "").netloc or "(sin webhook)"
    from datetime import datetime as _d
    le = w.get("last_error_date"); le = _d.fromtimestamp(le, MX).strftime("%Y-%m-%d %H:%M") if le else "-"
    nota = (f"409: {r.json().get('description','')} | webhook: {host} | pendientes: {w.get('pending_update_count')}"
            f" | ultimo_error: {le} {w.get('last_error_message','')} | max_conn: {w.get('max_connections')} | updates: {w.get('allowed_updates')}")
    print(nota); open("respuestas/DIAGNOSTICO.txt", "w").write(nota + "\n")
    sys.exit(0)
r.raise_for_status()
if os.path.exists("respuestas/DIAGNOSTICO.txt"):
    os.remove("respuestas/DIAGNOSTICO.txt")
open("respuestas/ULTIMA_LECTURA.txt", "w").write(datetime.now(MX).strftime("%Y-%m-%d %H:%M:%S") + "\n")
nuevos = 0
for u in r.json().get("result", []):
    offset = max(offset, u["update_id"] + 1)
    m = u.get("message")
    if u.get("callback_query"):
        cq = u["callback_query"]; m = dict(cq.get("message") or {}); m["text"] = cq.get("data", ""); m["from"] = cq.get("from")
        requests.post(f"{API}/answerCallbackQuery", data={"callback_query_id": cq["id"]}, timeout=30)
    if not m or str((m.get("chat") or {}).get("id")) != str(CHAT):
        continue
    texto = (m.get("text") or m.get("caption") or "").strip()
    t = datetime.fromtimestamp(m.get("date", 0), MX)
    doc = m.get("document")
    if doc:  # PDF u otro archivo (ej. temas de NL): se guarda en respuestas/archivos/<fecha>/
        try:
            fp = requests.get(f"{API}/getFile", params={"file_id": doc["file_id"]}, timeout=60).json()["result"]["file_path"]
            nombre = "".join(c for c in (doc.get("file_name") or "archivo.pdf") if c.isalnum() or c in "._- ") or "archivo.pdf"
            carpeta = f"respuestas/archivos/{t:%Y%m%d}"; os.makedirs(carpeta, exist_ok=True)
            open(f"{carpeta}/{t:%H%M}-{nombre}", "wb").write(requests.get(f"https://api.telegram.org/file/bot{TOKEN}/{fp}", timeout=120).content)
            texto = (texto + " " if texto else "") + f"[ARCHIVO: {carpeta}/{t:%H%M}-{nombre}]"
        except Exception as e:
            texto = (texto + " " if texto else "") + f"[ARCHIVO no se pudo bajar: {e}]"
    if not texto:
        continue
    resp = (m.get("reply_to_message") or {}).get("message_id", "-")
    linea = f"{t:%H:%M} | {m.get('message_id')} | {resp} | {texto.replace(chr(10), ' / ')}\n"
    open(f"respuestas/{t:%Y%m%d}.txt", "a", encoding="utf-8").write(linea)
    nuevos += 1
open(OFF, "w").write(f"{offset}\n")
print("mensajes nuevos:", nuevos)
