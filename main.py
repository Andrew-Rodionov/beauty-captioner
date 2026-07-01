from __future__ import annotations

import os
import sys
from pathlib import Path

from google import genai
from google.genai import types

BASE_DIR = Path(__file__).resolve().parent
IMAGES_DIR = BASE_DIR / "images"
DESCRIPTION_DIR = BASE_DIR / "description"
CATALOG_FILE = DESCRIPTION_DIR / "catalog.txt"
MODEL_NAME = "gemini-2.5-flash"
SUPPORTED_EXTENSIONS = {".jpg", ".jpeg", ".png"}

PROMPT = """
Ты — контент-редактор бьюти-бренда Latte Beauty.

Проанализируй фотографию так, как если бы она попала в архив маркетинговых материалов.

Определи:
- что изображено (продукт, текстура, упаковка, макияж или композиция);
- основные цвета и оттенки;
- настроение и атмосферу кадра (например: минималистичное, нежное, роскошное, свежее, яркое);
- визуальный стиль фотографии.

Сформируй результат в следующем формате:

Описание:
Напиши 2–3 естественных предложения. Описание должно быть информативным, лаконичным и подходить для подготовки публикации в социальных сетях или каталоге контента. Не придумывай свойства продукта, которых нельзя определить по изображению.

Теги:
Укажи 3–5 релевантных тегов через запятую. Используй существительные или короткие словосочетания (например: нюдовая помада, матовый финиш, розовый оттенок, минимализм, уходовая косметика).

Верни только результат без Markdown и дополнительных пояснений.
"""


def load_env_file(env_path: Path | None = None) -> None:
    env_path = env_path or BASE_DIR / ".env"
    if not env_path.exists():
        return

    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def get_api_key() -> str:
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print("Ошибка: переменная окружения GEMINI_API_KEY не задана.")
        sys.exit(1)
    return api_key


def find_images(directory: Path) -> list[Path]:
    if not directory.exists():
        return []

    images = [
        path
        for path in directory.iterdir()
        if path.is_file() and path.suffix.lower() in SUPPORTED_EXTENSIONS
    ]
    return sorted(images, key=lambda path: path.name.lower())


def get_mime_type(image_path: Path) -> str:
    extension = image_path.suffix.lower()
    if extension in {".jpg", ".jpeg"}:
        return "image/jpeg"
    if extension == ".png":
        return "image/png"
    raise ValueError(f"Неподдерживаемый формат: {image_path.suffix}")


def describe_image(client: genai.Client, image_path: Path) -> str:
    image_bytes = image_path.read_bytes()
    mime_type = get_mime_type(image_path)

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=[
            PROMPT,
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type),
        ],
    )

    response_text = getattr(response, "text", None)
    if not response_text:
        raise ValueError("Модель вернула пустой ответ")

    return response_text.strip()


def save_image_description(image_path: Path, description: str) -> Path:
    output_path = DESCRIPTION_DIR / f"{image_path.stem}.txt"
    output_path.write_text(description + "\n", encoding="utf-8")
    return output_path


def format_catalog_entry(filename: str, description: str) -> str:
    return (
        "=================================\n"
        f"{filename}\n\n"
        f"{description}\n"
        "=================================\n"
    )


def save_catalog(entries: list[str]) -> None:
    CATALOG_FILE.write_text("\n".join(entries).rstrip() + "\n", encoding="utf-8")


def process_images() -> int:
    load_env_file()

    try:
        client = genai.Client(api_key=get_api_key())
    except Exception as error:
        print(f"Ошибка инициализации клиента Gemini: {error}")
        save_catalog([])
        return 0

    images = find_images(IMAGES_DIR)
    if not images:
        print(f"Изображения не найдены в папке {IMAGES_DIR}/")
        save_catalog([])
        return 0

    catalog_entries: list[str] = []
    success_count = 0

    for image_path in images:
        try:
            description = describe_image(client, image_path)
            save_image_description(image_path, description)
            catalog_entries.append(format_catalog_entry(image_path.name, description))
            success_count += 1
            print(f"Обработано: {image_path.name}")
        except Exception as error:
            print(f"Ошибка при обработке {image_path.name}: {error}")

    save_catalog(catalog_entries)
    return success_count


def main() -> None:
    success_count = process_images()
    print(f"\nУспешно обработано изображений: {success_count}")


if __name__ == "__main__":
    main()
