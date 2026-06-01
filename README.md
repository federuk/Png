# 🎨 Telegram Sticker Pack Bot

Бот принимает фото и создаёт из него стикер-пак в Telegram, разрезая изображение на квадраты по пропорциям оригинала.

---

## ⚙️ Установка

### 1. Клонируй / скопируй проект

```bash
git clone <repo>   # или просто распакуй архив
cd tg_sticker_bot
```

### 2. Создай виртуальное окружение

```bash
python3 -m venv venv
source venv/bin/activate        # Linux / macOS
# venv\Scripts\activate.bat    # Windows
```

### 3. Установи зависимости

```bash
pip install -r requirements.txt
```

### 4. Создай .env файл

```bash
cp .env.example .env
# Открой .env и вставь токен от @BotFather
```

`.env`:
```
BOT_TOKEN=1234567890:ABCDefGhIJKlmNoPQRsTUVwxyZ
```

### 5. Запусти бота

```bash
python bot.py
```

---

## 🚀 Запуск на VPS (systemd)

Создай файл `/etc/systemd/system/stickerbot.service`:

```ini
[Unit]
Description=Telegram Sticker Bot
After=network.target

[Service]
User=ubuntu
WorkingDirectory=/home/ubuntu/tg_sticker_bot
ExecStart=/home/ubuntu/tg_sticker_bot/venv/bin/python bot.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable stickerbot
sudo systemctl start stickerbot
sudo systemctl status stickerbot
```

---

## 📖 Как пользоваться

1. Найди бота в Telegram
2. Напиши `/start`
3. (Опционально) задай имя пака: `/setname my_pack_name`
4. Отправь фото **как документ** (без сжатия) для лучшего качества
5. Бот нарежет его на стикеры и пришлёт ссылку на пак

---

## 📐 Логика нарезки

| Размер фото | Сетка | Итого |
|-------------|-------|-------|
| 1000×1000 (1:1) | 7×7 | 49 |
| 1600×1000 (1.6:1) | 9×6 | 48 |
| 1000×2000 (1:2) | 5×10 | 50 |
| 1920×1080 (16:9) | 9×5 | 45 |

Алгоритм подбирает сетку `cols × rows ≤ 50` так, чтобы соотношение `cols/rows` максимально совпадало с соотношением сторон фото.

---

## ⚠️ Ограничения Telegram

- Стикер-паки создаются только для пользователей с **@username**
- Имя пака: только латиница, цифры, `_`, и автоматически добавляется `_by_<botusername>`
- Максимум **50 стикеров** в паке (ограничение API)
- Каждый стикер: **512×512 px PNG**

---

## 📁 Структура проекта

```
tg_sticker_bot/
├── bot.py          # Основной файл бота (handlers, polling)
├── image_utils.py  # Нарезка изображений
├── config.py       # Загрузка конфига из .env
├── requirements.txt
├── .env.example
└── README.md
```
