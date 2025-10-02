import cv2
import numpy as np
from typing import List, Dict, Any, Tuple
from pathlib import Path
import zipfile
import io

from src.services.tools_detector import ToolsDetector


class ToolsAnalyzer:
    def __init__(self, detector: ToolsDetector, expected_tools: List[str]):
        self.detector = detector
        self.expected_tools = set(expected_tools)
        self.class_names = expected_tools  # Предполагаем, что модель обучена на этих классах в этом порядке

    def analyze_single(self, image: np.ndarray) -> Dict[str, Any]:
        boxes, scores, class_ids, mask_maps = self.detector.detect(image)
        # detected_classes = []
        # for i in class_ids:
        #     if i < len(self.class_names):
        #         detected_classes.append(self.class_names[i])
        detected_classes = [self.class_names[int(i)] for i in class_ids if i < len(self.class_names)]

        detected_set = set(detected_classes)
        missing = list(self.expected_tools - detected_set)
        extra = list(detected_set - self.expected_tools)

        # Визуализация
        vis_image = self.detector.draw(image)

        return {
            "detected": detected_classes,
            "missing": missing,
            "extra": extra,
            "is_complete": len(missing) == 0 and len(extra) == 0,
            "visualization": vis_image,
        }
    
    def create_visualizations_zip(self, images: List[Tuple[str, np.ndarray]]) -> bytes:
        """
        Генерирует ZIP-архив с визуализациями в памяти.
        :param images: Список кортежей (имя_файла, изображение)
        :return: Байты ZIP-архива
        """
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            for filename, image in images:
                result = self.analyze_single(image)
                vis_img = result["visualization"]

                # Кодируем изображение в JPEG
                success, buffer = cv2.imencode(".jpg", vis_img, [int(cv2.IMWRITE_JPEG_QUALITY), 90])
                if not success:
                    continue

                # Имя файла в архиве: vis_originalname.jpg
                arcname = f"vis_{filename.rsplit('.', 1)[0]}.jpg"
                zf.writestr(arcname, buffer.tobytes())

        return zip_buffer.getvalue()

    def analyze_folder(self, folder_path: str) -> List[Dict[str, Any]]:
        results = []
        folder = Path(folder_path)
        for img_path in folder.iterdir():
            if img_path.suffix.lower() in {".jpg", ".jpeg", ".png"}:
                image = cv2.imread(str(img_path))
                if image is None:
                    continue
                result = self.analyze_single(image)
                result["filename"] = img_path.name
                results.append(result)
        return results