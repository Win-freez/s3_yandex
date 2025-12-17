# Yandex Object Storage Async Client

Асинхронный клиент для работы с **Yandex Object Storage** (S3-совместимое хранилище) на Python.

Использует `aioboto3` + `aiofiles` для полностью асинхронной загрузки файлов любой величины с автоматическим multipart upload.

## Особенности

- Полностью асинхронная работа (не блокирует event loop при чтении с диска и отправке в сеть)
- Автоматический managed multipart upload для больших файлов
- Возврат **presigned URL** сразу после загрузки — удобно для фронтенда (скачивание напрямую из Yandex Cloud без нагрузки на ваш сервер)
- Генерация временных ссылок на скачивание существующих объектов
- Удаление объектов
- Простая интеграция с FastAPI, Quart или любым async-проектом
- Параллельная загрузка множества файлов

## Установка зависимостей

```bash
pip install aioboto3 aiofiles pydantic pydantic-settings
```

## Настройка доступа

- В Yandex Cloud создайте сервисный аккаунт.
- Назначьте роль storage.editor (или более ограниченную, например storage.uploader).
- Создайте статический ключ доступа (Access Key ID + Secret Access Key).

### Рекомендуется хранить ключи в переменных окружения или .env:
`S3__KEY_ID=your_access_key_id
S3__SECRET_KEY=your_secret_access_key
S3__URL=https://storage.yandexcloud.net
S3__BUCKET_NAME=your-bucket-name`

## Пример использования

```
import asyncio
from s3_client import S3Client
from config import settings

async def main():
    s3 = S3Client(
        access_key=settings.s3.KEY_ID,
        secret_key=settings.s3.SECRET_KEY,
        endpoint_url=settings.s3.URL,
        bucket_name=settings.s3.BUCKET_NAME,
    )

    # Одиночная загрузка
    url = await s3.upload_file("/path/to/file.pdf")
    print("Ссылка:", url)

    # Параллельная загрузка
    files = ["file1.jpg", "file2.mp4", "big_video.mov"]
    tasks = [s3.upload_file(f) for f in files]
    urls = await asyncio.gather(*tasks)
    print("Все ссылки:", urls)

asyncio.run(main())
```