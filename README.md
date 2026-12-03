# Holly

Telegram Mini App + бот: короткие практики на 30–120 секунд, оценка стресса до и после, 30-дневный протокол для команды.

## Структура
- `web/index.html`: Mini App (без Telegram работает в демо-режиме, данные в браузере)
- `app/`: FastAPI + SQLite + aiogram 3 (long polling), проверка подписи initData
- `tests/`: `pytest tests`

## Запуск локально
```
pip install -r requirements.txt
cp .env.example .env   # заполнить
export $(grep -v '^#' .env | xargs)
uvicorn app.main:app --port 8000
```

## Деплой на Hetzner (Ubuntu)
1. DNS: A-запись `holly.<домен>` на IP сервера.
2. `apt update && apt install -y docker.io docker-compose-v2 nginx certbot python3-certbot-nginx git`
3. `git clone <репозиторий> && cd holly && cp .env.example .env`, заполнить `BOT_TOKEN`, `WEBAPP_URL=https://holly.<домен>`, `TEAM_CODE`.
4. `docker compose up -d --build`, проверка: `curl localhost:8000/api/health`
5. nginx, файл `/etc/nginx/sites-available/holly`:
```
server {
    server_name holly.<домен>;
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $remote_addr;
    }
}
```
`ln -s /etc/nginx/sites-available/holly /etc/nginx/sites-enabled/ && nginx -t && systemctl reload nginx`
6. HTTPS: `certbot --nginx -d holly.<домен>`
7. В Telegram: `/start` у бота, кнопка «Holly».

## Команды бота
`/start`, `/today`, `/time 08:30`, `/off`, `/on`, `/join КОД`
