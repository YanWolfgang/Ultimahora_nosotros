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
r = requests.get(f"{API}/getUpdates", params={"offset": offset, "timeout": 0, "allowed_updates": '["message","callback_query"]'}, timeout=60)
if r.status_code == 409:
    from urllib.parse import urlparse
    w = requests.get(f"{API}/getWebhookInfo", timeout=30).json().get("result", {})
    host = urlparse(w.get("url") or "").netloc or "(sin webhook)"
    nota = f"409: {r.json().get('description','')} | webhook: {host} | pendientes: {w.get('pending_update_count')}"
    print(nota); open("respuestas/DIAGNOSTICO.txt", "w").write(nota + "\n")
    sys.exit(0)
r.raise_for_status()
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
    if not texto:
        continue
    t = datetime.fromtimestamp(m.get("date", 0), MX)
    resp = (m.get("reply_to_message") or {}).get("message_id", "-")
    linea = f"{t:%H:%M} | {m.get('message_id')} | {resp} | {texto.replace(chr(10), ' / ')}\n"
    open(f"respuestas/{t:%Y%m%d}.txt", "a", encoding="utf-8").write(linea)
    nuevos += 1
open(OFF, "w").write(f"{offset}\n")
print("mensajes nuevos:", nuevos)
