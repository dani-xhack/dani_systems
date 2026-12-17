import json
import os
import re
import time
import urllib.parse
import urllib.request

API_BASE = 'https://' + 'platform-api.max.ru'


def api_call(token, path, payload=None, timeout=35):
    url = API_BASE + path
    data = json.dumps(payload).encode('utf-8') if payload is not None else None
    headers = {'Authorization': token}
    if data is not None:
        headers['Content-Type'] = 'application/json'
    req = urllib.request.Request(url, data=data, headers=headers, method='POST' if data is not None else 'GET')
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read().decode('utf-8')
        return json.loads(raw) if raw else {}


def send_msg(token, user_id, text):
    if not user_id or not text:
        return
    try:
        api_call(token, f'/messages?user_id={int(user_id)}', {'text': text[:3500]}, timeout=10)
    except Exception:
        pass


def main():
    token = (os.environ.get('MAX_BOT_TOKEN') or '').strip()
    admin_id = int((os.environ.get('MAX_ADMIN_ID') or '0').strip() or 0)
    if not token or not admin_id:
        raise RuntimeError('MAX_BOT_TOKEN or MAX_ADMIN_ID not configured')

    marker = None
    last_seen = {}
    while True:
        try:
            qs = {'timeout': 25, 'types': 'message_created'}
            if marker is not None:
                qs['marker'] = marker
            res = api_call(token, '/updates?' + urllib.parse.urlencode(qs), timeout=35)
            if 'marker' in res and res['marker'] is not None:
                marker = res['marker']

            for upd in res.get('updates', []):
                if upd.get('update_type') != 'message_created':
                    continue
                msg = upd.get('message') or {}
                sender = msg.get('sender') or {}
                uid = sender.get('user_id')
                if not uid or sender.get('is_bot'):
                    continue
                body = msg.get('body') or {}
                text = (body.get('text') or '').strip()
                if not text:
                    continue

                if int(uid) == admin_id:
                    link = msg.get('link') or {}
                    quoted = ((link.get('message') or {}).get('text')) or ''
                    m = re.search(r'\[ID:\s*(\d+)\]', quoted)
                    if m:
                        target_uid = int(m.group(1))
                        send_msg(token, target_uid, f"💬 Ответ специалиста Dani Systems:\n\n{text}")
                        send_msg(token, admin_id, f"✅ Ответ отправлен клиенту [ID: {target_uid}].")
                    continue

                now = time.time()
                if now - last_seen.get(uid, 0) < 8:
                    continue
                last_seen[uid] = now

                sname = (sender.get('name') or sender.get('username') or 'Клиент').strip()
                send_msg(
                    token,
                    admin_id,
                    f"📩 Сообщение от клиента [ID: {uid}] ({sname}):\n\n{text}\n\n(Чтобы ответить клиенту — сделайте «Ответить» на это сообщение)"
                )
                send_msg(token, uid, "Сообщение передано специалисту Dani Systems. Отвечу вам в ближайшее время!")
        except Exception:
            time.sleep(3)


if __name__ == '__main__':
    main()
