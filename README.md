# Exam-day

Для локального запуска выполни миграции и запусти сервер. SQLite используется по умолчанию, письма выводятся в терминал.

```powershell
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py runserver
```

Регистрация принимает `username`, `email`, `password` и `password2` в `POST /profile/register/`. Отправь `POST` без тела по адресу из письма, затем войди через `POST /profile/login/`. JWT нужен для закрытых методов. [Локальный Swagger](http://127.0.0.1:8000/swagger/)

Для сброса отправь `email` в `POST /profile/password-reset/`, затем `new_password` в `POST` по адресу из письма. Для смены пароля отправь `old_password` и `new_password` в `POST /profile/change-password/` с JWT.

```text
GET /courses/?search=django&category=web&price_min=10&price_max=100&ordering=-price&page=1
```

## VPS cource.mukimov.site

Проект размещается в `/opt/exam-day`. Docker Compose запускает PostgreSQL и Gunicorn. Nginx на хосте принимает HTTPS и обслуживает `/static/` и `/media/`. PostgreSQL остаётся внутри Docker, Gunicorn слушает `127.0.0.1:18081` на VPS.

В SMTP2GO создай SMTP User и подтверди адрес отправителя или домен в **Sending → Verified Senders**. Контейнер на этом VPS подключается к `mail.smtp2go.com:443` через SSL. [Настройки соединения](https://developers.smtp2go.com/docs/smtp-relay) · [Подтверждение отправителя](https://support.smtp2go.com/hc/en-gb/articles/9150216032537-Verified-Senders-Sender-Domain-vs-Single-Sender-Emails)

Внеси данные в `/opt/exam-day/.env` прямо на VPS. После сохранения обнови контейнер командой `docker compose -f compose.yaml -f compose.vps.yaml up -d web` из `/opt/exam-day`.

```dotenv
SMTP_HOST=mail.smtp2go.com
SMTP_PORT=443
SMTP_USE_TLS=0
SMTP_USE_SSL=1
SMTP_USER=your-smtp-user
SMTP_PASSWORD='your-smtp-password'
DEFAULT_FROM_EMAIL=your-verified-sender@example.com
```

```sh
cd /opt/exam-day
docker compose -f compose.yaml -f compose.vps.yaml up -d --build web
docker compose -f compose.yaml -f compose.vps.yaml exec web python manage.py createsuperuser
```

Конфигурация виртуального хоста находится в `nginx/vps.conf`. Сертификат выпускается через Certbot с `--webroot -w /var/www/exam-day-acme`. [Руководство Certbot](https://eff-certbot.readthedocs.io/en/stable/using.html)
