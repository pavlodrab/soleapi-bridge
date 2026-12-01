# soleapi-bridge

Регистрация аккаунтов **SoleAPI** (`soleapi.com`) через GitHub и
OpenAI-совместимый шлюз к пулу их ключей.

```
soleapi-bridge/
├── register/   ← реггер: GitHub OAuth по HTTP + ключ через headless-браузер
└── bridge/     ← шлюз (:12064), пул ключей с hot-reload
```

## Что даёт SoleAPI

| Что | Сколько |
|---|---|
| Бонус за GitHub-аккаунт | **$1** |
| Бонус за Google-аккаунт | $1 |
| Бонус за LinuxDo-аккаунт | **$5** |
| Модели | 63 карточки / 80 id: Anthropic, OpenAI, Google, xAI, Qwen, DeepSeek, Zhipu, Kimi, MiniMax, Hunyuan |
| Оплата | по токенам, 1 credit = $1, подписки нет |
| Каналы | ChatGPT Discount ×0.3, Kiro Claude ×0.5, Official Claude ×1.5, image gen ×3.5 — в карточках уже итоговая цена |

Цены на ключевые модели, **$ за 1M токенов (input / output)**:

| Модель | In | Out |
|---|---|---|
| claude-haiku-5-5 | 0.05 | 0.25 |
| gpt-6-luna | 0.25 | 1.25 |
| glm-5.3-flash | 0.48 | 1.68 |
| deepseek-v4.1-flash | 0.60 | 2.40 |
| gpt-6-sol / 6.1 / 6.2 | 0.60 | 3.00 |
| grok-4.5 / 4.6 / 4.7 | 0.80 | 2.40 |
| claude-sonnet-5 / 5-5 | 1.00 | 5.00 |
| gpt-5.6-sol | 1.50 | 9.00 |
| claude-opus-5-5 | 2.00 | 10.00 |
| claude-opus-4.6 / 4.7 / 4.8 / 5 | 2.50 | 12.50 |
| deepseek-v4-pro | 2.70 | 8.10 |
| glm-5.3 | 4.80 | 16.80 |
| kimi-k3.1-pro | 7.80 | 40.80 |
| gemini-4-argon | 14.00 | 70.00 |
| claude-fable-5 | 15.00 | 75.00 |
| gpt-5.5 | 12.50 | 75.00 |

На $1: ~4M токенов haiku-5-5, ~1M deepseek/gpt-6-sol, ~500K sonnet-5,
~250K opus-5-5 или ~33K fable-5.

## Как устроено

1. OAuth стартует через `GET /api/auth/oauth/github/start` — сразу 302 на
   github.com, **без капчи**. Капча Tencent (`turing.captcha.qcloud.com`)
   стоит только на email-входе.
2. GitHub-логин (пароль + TOTP) и consent `authorize=1` идут по HTTP;
   SoleAPI ставит cookie `sole_token`.
3. Ключ создаётся `POST /api/iam/api-keys` — но Cloudflare режет такие
   POST из python-requests и curl, поэтому запрос делается `fetch`'ем из
   headless Camoufox с этой cookie.
4. Баланс — `GET /api/iam/wallet` (`balanceUsd`). Ключи с `$1` идут в
   рабочий пул, нулевые — в `data/archive.jsonl`.

Ограничения: бонус $1 даётся не бесконечно — на практике первые ~10
аккаунтов с одного IP, дальше $0 (нужен свежий прокси на аккаунт).
Домены вроде `drakezakuru.com` сервис отвергает (`oauthError=domain`) —
рабочие аккаунты должны быть на gmail/обычном домене.

## Быстрый старт

```bash
# 0) GitHub-пул
cp register/gitaccs.example.txt register/gitaccs.txt  # email:password:TOTP

# 1) реггер
cd register
pip install -r requirements.txt
python3 main.py
# URNET_KEY=urn_... python3 main.py   # свежий прокси на аккаунт

# 2) мост
cd ../bridge
cp config.example.json config.json
pip install -r requirements.txt
python3 server.py                     # 127.0.0.1:12064
sudo ./install.sh 12064
```

## Клиент

```bash
curl -s http://127.0.0.1:12064/v1/chat/completions \
  -H 'Content-Type: application/json' \
  -d '{"model":"claude-haiku-5-5","messages":[{"role":"user","content":"hi"}]}'
```

`GET /health`, `GET /pool` — состояние пула без ключей.

---

🔥 Telegram: [@antivibedrake](https://t.me/antivibedrake) · [@zakurulife](https://t.me/zakurulife)
