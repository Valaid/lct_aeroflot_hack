import cv2
import numpy as np
from typing import List, Tuple

from src.utils.yoloseg import YOLOSeg


class ToolsDetector:
    def __init__(self, model_path: str, class_names: List[str],conf_thres: float = 0.3, iou_thres: float = 0.5):
        self.model = YOLOSeg(model_path, class_names=class_names, conf_thres=conf_thres, iou_thres=iou_thres)

    def detect(self, image: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """
        Returns: boxes, scores, class_ids, mask_maps
        """
        return self.model(image)

    def draw(self, image: np.ndarray) -> np.ndarray:
        return self.model.draw_masks(image)
