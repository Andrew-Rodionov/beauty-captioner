# Beauty Captioner

Автоматическая генерация описаний и тегов для изображений бьюти-бренда с помощью Gemini Vision.

## Установка

1. Установить зависимости:

```bash
pip install -r requirements.txt
```

2. Создать файл `.env`:

```env
GEMINI_API_KEY= "ваш токен"
```

3. Поместить изображения (jpg, jpeg, png) в папку `images/`.

## Запуск

```bash
python main.py
```

## Результат

Для каждого изображения создаётся `.txt` файл в папку `description`, а все результаты собираются в `description\catalog.txt`.


