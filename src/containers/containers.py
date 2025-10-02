from dependency_injector import containers, providers

from src.services.tools_detector import ToolsDetector
from src.services.tools_analyzer import ToolsAnalyzer


class AppContainer(containers.DeclarativeContainer):
    config = providers.Configuration()

    tools_detector = providers.Singleton(
        ToolsDetector,
        model_path=config.services.tools_detector.model_path,
        class_names=config.services.tools_analyzer.expected_tools,
        conf_thres=config.services.tools_detector.conf_threshold,
        iou_thres=config.services.tools_detector.iou_threshold,
    )

    tools_analyzer = providers.Singleton(
        ToolsAnalyzer,
        detector=tools_detector,
        expected_tools=config.services.tools_analyzer.expected_tools,
    )
