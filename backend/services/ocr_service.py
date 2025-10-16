# -*- coding: utf-8 -*-
"""
OCR文字识别服务

支持多种OCR引擎：
- PaddleOCR（推荐，免费、离线）
- Tesseract（免费、开源）
- 百度OCR（云API）
- Google Vision OCR（云API）
"""

import logging
from typing import Optional, List, Dict
from pathlib import Path

# 延迟导入，避免未安装时报错
logger = logging.getLogger(__name__)


class OCRService:
    """OCR识别服务"""

    def __init__(self, engine: str = "paddleocr"):
        """
        初始化OCR服务
        
        Args:
            engine: OCR引擎类型 (paddleocr, tesseract, baidu, google)
        """
        self.engine = engine.lower()
        self.ocr_instance = None
        logger.info(f"初始化OCR服务: {self.engine}")
        self._init_engine()

    def _init_engine(self):
        """初始化OCR引擎"""
        if self.engine == "paddleocr":
            self._init_paddleocr()
        elif self.engine == "tesseract":
            self._init_tesseract()
        elif self.engine == "baidu":
            self._init_baidu()
        elif self.engine == "google":
            self._init_google()
        else:
            logger.warning(f"未知的OCR引擎: {self.engine}，回退到paddleocr")
            self.engine = "paddleocr"
            self._init_paddleocr()

    def _init_paddleocr(self):
        """初始化PaddleOCR"""
        try:
            from paddleocr import PaddleOCR
            self.ocr_instance = PaddleOCR(use_angle_cls=True, lang="ch", show_log=False)
            logger.info("PaddleOCR初始化成功")
        except ImportError:
            logger.error("PaddleOCR未安装，请运行: pip install paddleocr")
            raise

    def _init_tesseract(self):
        """初始化Tesseract"""
        try:
            import pytesseract
            from PIL import Image
            # 测试是否可用
            pytesseract.get_tesseract_version()
            self.ocr_instance = pytesseract
            logger.info("Tesseract初始化成功")
        except Exception as e:
            logger.error(f"Tesseract初始化失败: {e}")
            raise

    def _init_baidu(self):
        """初始化百度OCR"""
        try:
            from aip import AipOcr
            from backend.config import OCR_CONFIG
            
            config = OCR_CONFIG["baidu"]
            if not all([config["app_id"], config["api_key"], config["secret_key"]]):
                raise ValueError("百度OCR配置不完整")
            
            self.ocr_instance = AipOcr(
                config["app_id"],
                config["api_key"],
                config["secret_key"]
            )
            logger.info("百度OCR初始化成功")
        except Exception as e:
            logger.error(f"百度OCR初始化失败: {e}")
            raise

    def _init_google(self):
        """初始化Google Vision OCR"""
        try:
            from google.cloud import vision
            self.ocr_instance = vision.ImageAnnotatorClient()
            logger.info("Google Vision OCR初始化成功")
        except Exception as e:
            logger.error(f"Google Vision OCR初始化失败: {e}")
            raise

    def recognize(self, image_path: str) -> Optional[str]:
        """
        识别图片中的文字
        
        Args:
            image_path: 图片路径
            
        Returns:
            识别的文字内容
        """
        try:
            if self.engine == "paddleocr":
                return self._recognize_paddleocr(image_path)
            elif self.engine == "tesseract":
                return self._recognize_tesseract(image_path)
            elif self.engine == "baidu":
                return self._recognize_baidu(image_path)
            elif self.engine == "google":
                return self._recognize_google(image_path)
        except Exception as e:
            logger.error(f"OCR识别失败: {e}", exc_info=True)
            return None

    def _recognize_paddleocr(self, image_path: str) -> str:
        """PaddleOCR识别"""
        result = self.ocr_instance.ocr(image_path, cls=True)
        
        # 提取文本
        texts = []
        for line in result[0]:
            texts.append(line[1][0])
        
        return "\n".join(texts) if texts else ""

    def _recognize_tesseract(self, image_path: str) -> str:
        """Tesseract识别"""
        from PIL import Image
        image = Image.open(image_path)
        text = self.ocr_instance.image_to_string(image, lang="chi_sim+eng")
        return text.strip()

    def _recognize_baidu(self, image_path: str) -> str:
        """百度OCR识别"""
        with open(image_path, "rb") as f:
            image_data = f.read()
        
        result = self.ocr_instance.basicGeneral(image_data)
        
        if "words_result" in result:
            texts = [item["words"] for item in result["words_result"]]
            return "\n".join(texts)
        
        return ""

    def _recognize_google(self, image_path: str) -> str:
        """Google Vision OCR识别"""
        from google.cloud import vision
        
        with open(image_path, "rb") as f:
            content = f.read()
        
        image = vision.Image(content=content)
        response = self.ocr_instance.text_detection(image=image)
        
        if response.text_annotations:
            return response.text_annotations[0].description
        
        return ""


# 单例模式
_ocr_service_instance = None


def get_ocr_service(engine: Optional[str] = None) -> OCRService:
    """获取OCR服务实例（单例）"""
    global _ocr_service_instance
    
    if _ocr_service_instance is None or (engine and _ocr_service_instance.engine != engine):
        from backend.config import OCR_CONFIG
        engine = engine or OCR_CONFIG["engine"]
        _ocr_service_instance = OCRService(engine=engine)
    
    return _ocr_service_instance
