import cv2
import numpy as np
import tempfile
import os
import zipfile
from fastapi import File, UploadFile, Depends, HTTPException
from fastapi.responses import StreamingResponse, JSONResponse
from dependency_injector.wiring import Provide, inject

from src.containers.containers import AppContainer
from src.services.tools_analyzer import ToolsAnalyzer
from src.routes.routers import router


def encode_image(image: np.ndarray) -> bytes:
    _, buffer = cv2.imencode(".jpg", image)
    return buffer.tobytes()

def read_image_from_upload(file: UploadFile) -> np.ndarray:
    """Читает изображение из UploadFile в numpy array."""
    contents = file.file.read()
    file.file.seek(0)  # Возвращаем указатель на начало (на случай повторного чтения)
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(status_code=400, detail=f"Невозможно декодировать изображение: {file.filename}")
    return image


@router.post("/analyze_image")
@inject
async def analyze_image(
    file: UploadFile = File(...),
    analyzer: ToolsAnalyzer = Depends(Provide[AppContainer.tools_analyzer]),
):
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(status_code=400, detail="Invalid image")

    result = analyzer.analyze_single(image)

    return JSONResponse({
        "detected": result["detected"],
        "missing": result["missing"],
        "extra": result["extra"],
        "is_complete": result["is_complete"],
    })


@router.post("/analyze_and_visualize")
@inject
async def analyze_and_visualize(
    file: UploadFile = File(...),
    analyzer: ToolsAnalyzer = Depends(Provide[AppContainer.tools_analyzer]),
):
    contents = await file.read()
    nparr = np.frombuffer(contents, np.uint8)
    image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
    if image is None:
        raise HTTPException(status_code=400, detail="Invalid image")

    result = analyzer.analyze_single(image)
    img_bytes = encode_image(result["visualization"])

    return StreamingResponse(
        iter([img_bytes]),
        media_type="image/jpeg",
        headers={"Content-Disposition": f"inline; filename=visualization.jpg"}
    )


@router.post("/analyze_folder")
@inject
async def analyze_folder(
    files: list[UploadFile] = File(...),
    analyzer: ToolsAnalyzer = Depends(Provide[AppContainer.tools_analyzer]),
):
    if not files:
        raise HTTPException(status_code=400, detail="Не загружено ни одного файла")

    # Собираем изображения
    image_list = []
    results = []

    for file in files:
        if not file.filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            continue
        try:
            image = read_image_from_upload(file)
            result = analyzer.analyze_single(image)
            results.append({
                "filename": file.filename,
                "detected": result["detected"],
                "missing": result["missing"],
                "extra": result["extra"],
                "is_complete": result["is_complete"],
            })
            image_list.append((file.filename, image))
        except Exception as e:
            results.append({
                "filename": file.filename,
                "error": str(e),
                "detected": [],
                "missing": list(analyzer.expected_tools),
                "extra": [],
                "is_complete": False,
            })

    # Генерируем ZIP в памяти
    zip_bytes = analyzer.create_visualizations_zip(image_list)

    return {
        "summary": results,
        "zip_size_bytes": len(zip_bytes),
        "visualization_zip": "/poster/download_visualizations",  # ← клиент запрашивает отдельно
        # Но лучше — сразу отдавать ZIP? Нет, клиент хочет и JSON, и ZIP.
        # Поэтому сделаем отдельный эндпоинт с кэшированием или передачей данных.
    }


# 🔥 НОВЫЙ ЭНДПОИНТ: скачивание ZIP
@router.post("/download_visualizations")
@inject
async def download_visualizations(
    files: list[UploadFile] = File(...),
    analyzer: ToolsAnalyzer = Depends(Provide[AppContainer.tools_analyzer]),
):
    if not files:
        raise HTTPException(status_code=400, detail="Нет файлов для обработки")

    image_list = []
    for file in files:
        if file.filename.lower().endswith(('.png', '.jpg', '.jpeg')):
            try:
                image = read_image_from_upload(file)
                image_list.append((file.filename, image))
            except:
                continue  # пропускаем битые

    if not image_list:
        raise HTTPException(status_code=400, detail="Нет валидных изображений")

    zip_bytes = analyzer.create_visualizations_zip(image_list)

    return StreamingResponse(
        iter([zip_bytes]),
        media_type="application/zip",
        headers={
            "Content-Disposition": "attachment; filename=tool_visualizations.zip"
        }
    )