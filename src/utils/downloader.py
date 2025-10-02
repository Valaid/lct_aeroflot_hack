import os
import requests
from urllib.parse import urlencode
import logging

logger = logging.getLogger(__name__)


def download_file_from_yandex_disk(public_url: str, local_path: str, chunk_size: int = 8192):
    """
    Скачивает файл с Яндекс.Диска по публичной ссылке.
    
    :param public_url: Публичная ссылка вида https://disk.yandex.ru/d/...
    :param local_path: Локальный путь для сохранения файла
    :param chunk_size: Размер чанка для скачивания
    """
    if os.path.exists(local_path):
        logger.info(f"Файл уже существует: {local_path}")
        return

    os.makedirs(os.path.dirname(local_path), exist_ok=True)

    # Получаем прямую ссылку через API Яндекс.Диска
    api_url = "https://cloud-api.yandex.net/v1/disk/public/resources/download"
    params = {"public_key": public_url}
    response = requests.get(api_url, params=params)
    
    if response.status_code != 200:
        raise RuntimeError(f"Не удалось получить прямую ссылку. Статус: {response.status_code}, Тело: {response.text}")

    download_url = response.json().get("href")
    if not download_url:
        raise RuntimeError("Не удалось извлечь ссылку для скачивания из ответа Яндекс.Диска")

    logger.info(f"Начинаю скачивание модели с Яндекс.Диска → {local_path}")
    
    with requests.get(download_url, stream=True) as r:
        r.raise_for_status()
        total_size = int(r.headers.get('content-length', 0))
        downloaded = 0
        with open(local_path, 'wb') as f:
            for chunk in r.iter_content(chunk_size=chunk_size):
                if chunk:
                    f.write(chunk)
                    downloaded += len(chunk)
                    if total_size > 0:
                        percent = (downloaded / total_size) * 100
                        if downloaded % (chunk_size * 100) == 0:
                            logger.info(f"Загружено: {percent:.1f}%")
        logger.info(f"Файл успешно сохранён: {local_path}")