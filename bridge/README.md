# bridge

OpenAI-совместимый шлюз к `https://api.soleapi.com/v1`.

- `POST /v1/chat/completions`, `GET /v1/models` и любые `/v1/...` пути.
- Пул `keys.jsonl` (hot-reload), ротация на 401/402/429, кулдауны.
- Стриминг SSE проходит без буферизации.

```bash
cp config.example.json config.json
pip install -r requirements.txt
python3 server.py        # 127.0.0.1:12064
sudo ./install.sh 12064  # systemd
```
