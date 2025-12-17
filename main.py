import asyncio
import logging
import sys
from contextlib import asynccontextmanager
from pathlib import Path
from typing import AsyncGenerator

import aioboto3
import aiofiles
from aiobotocore.config import AioConfig
from botocore.exceptions import ClientError

from config import settings

logger = logging.getLogger(__name__)


class S3Client:
    """
    Асинхронный клиент для работы с Yandex Object Storage (S3-совместимый).
    Использует aioboto3 для поддержки managed transfers (автоматический multipart upload).
    """

    def __init__(
        self,
        access_key: str,
        secret_key: str,
        endpoint_url: str,
        bucket_name: str,
    ) -> None:
        self.session = aioboto3.Session(
            aws_access_key_id=access_key,
            aws_secret_access_key=secret_key,
        )
        self.endpoint_url = endpoint_url
        self.bucket_name = bucket_name

    @asynccontextmanager
    async def _get_client(self, config: AioConfig | None = None) -> AsyncGenerator:
        """Внутренний контекстный менеджер для создания S3 клиента."""
        async with self.session.client(
            "s3",
            endpoint_url=self.endpoint_url,
            config=config,
        ) as client:
            yield client

    async def upload_file(
        self,
        file_path: Path | str,
        file_name: str | None = None,
        expires_in: int = 3600 * 24 * 7,  # 7 дней по умолчанию для presigned URL
    ) -> str:
        """
        Загружает файл в Yandex Object Storage и возвращает presigned URL для скачивания.

        :param file_path: Путь к локальному файлу
        :param file_name: Имя объекта в бакете (key). Если None — берётся имя исходного файла
        :param expires_in: Время жизни presigned URL в секундах (макс. 7 дней)
        :return: Presigned URL для скачивания файла
        :raises FileNotFoundError: Если файл не найден
        :raises RuntimeError: При ошибке загрузки
        """
        if isinstance(file_path, str):
            file_path = Path(file_path)

        if not file_path.exists():
            logger.error("Файл не найден: %s", file_path)
            raise FileNotFoundError(f"Файл не найден: {file_path}")

        object_key = file_name or file_path.name

        try:
            logger.info("Начата загрузка файла %s", file_path)
            async with self._get_client() as client:
                async with aiofiles.open(file_path, "rb") as file_obj:
                    await client.upload_fileobj(
                        Fileobj=file_obj,
                        Bucket=self.bucket_name,
                        Key=object_key,
                    )

                presigned_url = await client.generate_presigned_url(
                    "get_object",
                    Params={"Bucket": self.bucket_name, "Key": object_key},
                    ExpiresIn=expires_in,
                )

                logger.info("Файл %s успешно загружен как %s", file_path, object_key)
                return presigned_url

        except ClientError as e:
            error_code = e.response["Error"]["Code"]
            error_message = e.response["Error"]["Message"]
            logger.exception("Ошибка загрузки файла %s", file_path)
            raise RuntimeError(f"Ошибка S3: {error_code} — {error_message}") from e

    async def generate_download_url(
        self,
        object_key: str,
        expires_in: int = 3600 * 24,
    ) -> str:
        """
        Генерирует presigned URL для скачивания существующего объекта.

        :param object_key: Ключ объекта в бакете
        :param expires_in: Время жизни ссылки в секундах (макс. 7 дней = 604800)
        :return: Presigned URL
        """
        try:
            async with self._get_client() as client:
                url = await client.generate_presigned_url(
                    "get_object",
                    Params={"Bucket": self.bucket_name, "Key": object_key},
                    ExpiresIn=expires_in,
                )
                logger.info("Сгенерирована ссылка на скачивание для %s", object_key)
                return url
        except ClientError as e:
            logger.exception("Ошибка генерации presigned URL для %s", object_key)
            raise

    async def delete_file(self, object_key: str) -> None:
        """
        Удаляет объект из бакета.

        :param object_key: Ключ объекта
        """
        try:
            async with self._get_client() as client:
                await client.delete_object(Bucket=self.bucket_name, Key=object_key)
            logger.info("Файл %s успешно удалён", object_key)
        except ClientError as e:
            logger.exception("Ошибка удаления файла %s", object_key)
            raise


# Пример использования
async def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        stream=sys.stdout,
    )

    s3_client = S3Client(
        access_key=settings.s3.KEY_ID,
        secret_key=settings.s3.SECRET_KEY,
        endpoint_url=settings.s3.URL,
        bucket_name=settings.s3.BUCKET_NAME,
    )

if __name__ == "__main__":
    asyncio.run(main())