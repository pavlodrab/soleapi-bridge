# register

```
gitaccs.txt           email:password:TOTP_SECRET
main.py               OAuth по HTTP + ключ через headless Camoufox
urnet.py              свежий residential-прокси URnetwork (опционально)
data/accounts.jsonl   ключи с балансом $1
data/archive.jsonl    ключи с $0
```

Переменные: `START`, `COUNT`, `GH_ACCS`, `OUT_FILE`, `PROXY`, `URNET_KEY`.

OAuth идёт без капчи (Tencent только на email-входе). Ключ создаётся
fetch'ем из браузера, потому что Cloudflare блокирует POST из requests.
