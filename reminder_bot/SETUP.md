# Установка и запуск бота

## Шаг 1 — Получи токен от BotFather

1. Открой Telegram и найди `@BotFather`
2. Напиши `/newbot`
3. Придумай имя (например: `Мой Напоминатель`)
4. Придумай username (например: `my_reminder_bot`)
5. Скопируй токен — строка типа `7123456789:AAF...`

---

## Шаг 2 — Купи VPS сервер

Рекомендую **Hetzner** (дёшево и надёжно):
- Зайди на hetzner.com
- Создай сервер: **Ubuntu 22.04**, план **CX22** (~4€/мес)
- Запомни IP адрес сервера

---

## Шаг 3 — Подключись к серверу

На Windows используй **PuTTY** или **Windows Terminal**:
```
ssh root@ВАШ_IP_АДРЕС
```

---

## Шаг 4 — Установи Docker

```bash
# Обновляем систему
apt update && apt upgrade -y

# Устанавливаем Docker
curl -fsSL https://get.docker.com | sh

# Устанавливаем Docker Compose
apt install docker-compose-plugin -y

# Проверяем
docker --version
docker compose version
```

---

## Шаг 5 — Загрузи код бота

```bash
# Создаём папку
mkdir -p /opt/reminder_bot
cd /opt/reminder_bot

# Копируем все файлы бота сюда
# (через FileZilla, scp или git clone)
```

---

## Шаг 6 — Настрой переменные окружения

```bash
# Копируем пример конфига
cp .env.example .env

# Открываем редактор
nano .env
```

Заполни файл `.env`:
```env
BOT_TOKEN=7123456789:AAF_твой_токен_здесь
POSTGRES_DB=reminder_bot
POSTGRES_USER=botuser
POSTGRES_PASSWORD=придумай_сложный_пароль_123
REDIS_HOST=redis
DEFAULT_TIMEZONE=Europe/Moscow
ADMIN_IDS=твой_telegram_id
```

> Чтобы узнать свой Telegram ID — напиши боту `@userinfobot`

Сохрани файл: `Ctrl+X`, затем `Y`, затем `Enter`

---

## Шаг 7 — Запусти бота!

```bash
docker compose up -d --build
```

Проверь что всё работает:
```bash
docker compose logs -f bot
```

Если видишь `Бот запущен!` — всё готово!

---

## Полезные команды

```bash
# Посмотреть логи
docker compose logs -f bot

# Перезапустить бота
docker compose restart bot

# Остановить всё
docker compose down

# Обновить бота после изменений кода
docker compose up -d --build bot
```

---

## Команды бота

| Команда | Описание |
|---------|----------|
| `/start` | Главное меню |
| `/reminders` | Список напоминаний |
| `/notes` | Список заметок |
| `/tz Europe/Moscow` | Установить часовой пояс |
| `/help` | Помощь |

## Примеры сообщений боту

```
напомни через 10 минут позвонить маме
разбуди в 7 утра
напомни завтра в 15:00 встреча с клиентом
будильник на 3 ночи
через 2 часа выпить таблетки
заметка: пароль wifi - 123456
запомни: идея для бизнеса...
```
