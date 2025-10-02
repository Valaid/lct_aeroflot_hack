import os
import logging
from typing import Optional
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from omegaconf import OmegaConf

from src.containers.containers import AppContainer
from src.routes.routers import router as app_router
from src.routes import tools as tools_routes
from src.utils.downloader import download_file_from_yandex_disk  # ← новый импорт

# Настройка логирования
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def ensure_model_exists(cfg) -> str:
    """Гарантирует, что модель существует локально (скачивает при необходимости)."""
    model_path = cfg.services.tools_detector.model_path
    yandex_url = cfg.services.tools_detector.yandex_public_url

    if not os.path.exists(model_path):
        if not yandex_url:
            raise FileNotFoundError(f"Модель не найдена по пути: {model_path}, и не указана ссылка на Яндекс.Диск")
        logger.info(f"Модель не найдена. Скачиваем с Яндекс.Диска...")
        download_file_from_yandex_disk(
            public_url=yandex_url,
            local_path=model_path
        )
    else:
        logger.info(f"Модель найдена: {model_path}")
    return model_path


def create_app() -> FastAPI:
    cfg = OmegaConf.load('config/config.yml')
    
    # 🔽 СКАЧИВАЕМ МОДЕЛЬ ПЕРЕД ЗАПУСКОМ
    ensure_model_exists(cfg)

    container = AppContainer()
    container.config.from_dict(cfg)
    container.wire(modules=[tools_routes])

    app = FastAPI(title="Tools Analyzer", description="YOLOv9-based tool set analyzer")

    app.mount("/static", StaticFiles(directory="static"), name="static")

    @app.get("/", include_in_schema=False)
    async def index():
        return FileResponse("static/index.html")

    set_routers(app)
    return app


def set_routers(app: FastAPI):
    # Все эндпоинты будут доступны по префиксу /poster (как в шаблоне)
    # Но вы можете изменить на /tools, если хотите
    app.include_router(app_router, prefix='/api.v1', tags=['tools'])


if __name__ == '__main__':
    app = create_app()
    uvicorn.run(app, port=2444, host='0.0.0.0')