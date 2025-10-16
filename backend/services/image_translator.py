# -*- coding: utf-8 -*-
"""
图片翻译渲染服务

将图片中的文字翻译后渲染回图片上
"""

import logging
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
from typing import List, Tuple, Dict, Optional
import os

# 尝试导入OpenCV（可选）
try:
    import cv2  # type: ignore
    _CV2_AVAILABLE = True
except Exception:
    cv2 = None  # type: ignore
    _CV2_AVAILABLE = False

logger = logging.getLogger(__name__)


class TextBlock:
    """文字块"""
    def __init__(self, text: str, bbox: Tuple[int, int, int, int], confidence: float = 0):
        """
        Args:
            text: 识别的文字
            bbox: 边界框 (x, y, width, height)
            confidence: 置信度
        """
        self.text = text
        self.bbox = bbox  # (x, y, width, height)
        self.confidence = confidence
        self.translated_text = ""
        
    @property
    def center(self) -> Tuple[int, int]:
        """获取中心点"""
        x, y, w, h = self.bbox
        return (x + w // 2, y + h // 2)
    
    @property
    def area(self) -> int:
        """获取面积"""
        return self.bbox[2] * self.bbox[3]


class ImageTranslator:
    """图片翻译器 - 将翻译后的文字渲染回图片"""
    
    def __init__(self):
        self.default_font_path = self._find_font()
        
    def _find_font(self) -> Optional[str]:
        """查找可用的中文字体"""
        # macOS 字体路径
        font_paths = [
            "/System/Library/Fonts/PingFang.ttc",
            "/System/Library/Fonts/STHeiti Light.ttc",
            "/System/Library/Fonts/Hiragino Sans GB.ttc",
            # 添加其他常见字体路径
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        ]
        
        for path in font_paths:
            if os.path.exists(path):
                logger.info(f"找到字体: {path}")
                return path
        
        logger.warning("未找到合适的字体，将使用默认字体")
        return None
    
    def extract_text_blocks_tesseract(self, image_path: str) -> List[TextBlock]:
        """使用 Tesseract 提取文字块及位置"""
        try:
            import pytesseract
            from PIL import Image
            
            # 读取图片
            image = Image.open(image_path)
            
            # 使用 pytesseract 获取详细信息
            # image_to_data 返回包含位置信息的数据
            data = pytesseract.image_to_data(image, output_type=pytesseract.Output.DICT)
            
            text_blocks = []
            n_boxes = len(data['text'])
            
            for i in range(n_boxes):
                # 过滤空文本和低置信度
                if int(data['conf'][i]) > 30 and data['text'][i].strip():
                    x = data['left'][i]
                    y = data['top'][i]
                    w = data['width'][i]
                    h = data['height'][i]
                    text = data['text'][i]
                    conf = float(data['conf'][i])
                    
                    text_blocks.append(TextBlock(text, (x, y, w, h), conf))
            
            logger.info(f"提取到 {len(text_blocks)} 个文字块")
            return text_blocks
            
        except Exception as e:
            logger.error(f"提取文字块失败: {e}")
            return []
    
    def remove_text_regions(self, image_pil: Image.Image, text_blocks: List[TextBlock]) -> Image.Image:
        """去除文字区域
        优先使用OpenCV修复；若不可用，则用Pillow近似覆盖。
        """
        if _CV2_AVAILABLE:
            image = np.array(image_pil.convert("RGB"))[:, :, ::-1]  # RGB->BGR for cv2
            mask = np.zeros(image.shape[:2], dtype=np.uint8)
            for block in text_blocks:
                x, y, w, h = block.bbox
                padding = 5
                x = max(0, x - padding)
                y = max(0, y - padding)
                w = min(image.shape[1] - x, w + 2 * padding)
                h = min(image.shape[0] - y, h + 2 * padding)
                cv2.rectangle(mask, (x, y), (x + w, y + h), 255, -1)
            result = cv2.inpaint(image, mask, 3, cv2.INPAINT_TELEA)
            return Image.fromarray(result[:, :, ::-1])  # BGR->RGB
        
        # Pillow 近似：用周边均值颜色填充并轻微模糊
        img = image_pil.copy()
        draw = ImageDraw.Draw(img)
        for block in text_blocks:
            x, y, w, h = block.bbox
            # 边缘采样区域
            border = 4
            left = max(0, x - border)
            right = min(img.width, x + w + border)
            top = max(0, y - border)
            bottom = min(img.height, y + h + border)
            region = img.crop((left, top, right, bottom))
            # 取均值颜色
            arr = np.array(region)
            avg = arr.reshape(-1, 3).mean(axis=0).astype(int)
            fill_color = (int(avg[0]), int(avg[1]), int(avg[2]))
            # 填充矩形覆盖
            draw.rectangle([x, y, x + w, y + h], fill=fill_color)
            # 轻微模糊边缘
            blur_pad = 2
            patch = img.crop((x - blur_pad, y - blur_pad, x + w + blur_pad, y + h + blur_pad)).filter(ImageFilter.GaussianBlur(radius=1.2))
            img.paste(patch, (x - blur_pad, y - blur_pad))
        return img
    
    def estimate_font_size(self, bbox: Tuple[int, int, int, int], text: str) -> int:
        """估算合适的字体大小"""
        x, y, w, h = bbox
        
        # 简单估算：基于高度
        # 通常文字高度约为字体大小的 1.2 倍
        estimated_size = int(h * 0.8)
        
        # 限制范围
        estimated_size = max(12, min(estimated_size, 200))
        
        return estimated_size
    
    def get_text_color(self, image_pil: Image.Image, bbox: Tuple[int, int, int, int]) -> Tuple[int, int, int]:
        """提取原文字区域的主要颜色（RGB）"""
        x, y, w, h = bbox
        region = image_pil.crop((x, y, x + w, y + h))
        if region.width == 0 or region.height == 0:
            return (0, 0, 0)
        arr = np.array(region)
        avg = arr.reshape(-1, 3).mean(axis=0)
        return (int(avg[0]), int(avg[1]), int(avg[2]))
    
    def draw_text_on_image(
        self, 
        image_pil: Image.Image, 
        text: str, 
        bbox: Tuple[int, int, int, int],
        font_size: int,
        color: Tuple[int, int, int]
    ):
        """在图片上绘制文字"""
        draw = ImageDraw.Draw(image_pil)
        
        # 加载字体
        try:
            if self.default_font_path:
                font = ImageFont.truetype(self.default_font_path, font_size)
            else:
                font = ImageFont.load_default()
        except Exception as e:
            logger.warning(f"加载字体失败: {e}，使用默认字体")
            font = ImageFont.load_default()
        
        x, y, w, h = bbox
        
        # 计算文字位置（居中）
        # 使用 textbbox 获取文字大小
        bbox_text = draw.textbbox((0, 0), text, font=font)
        text_width = bbox_text[2] - bbox_text[0]
        text_height = bbox_text[3] - bbox_text[1]
        
        # 居中对齐
        text_x = x + (w - text_width) // 2
        text_y = y + (h - text_height) // 2
        
        # 绘制文字
        draw.text((text_x, text_y), text, font=font, fill=color)
    
    def translate_image(
        self, 
        image_path: str, 
        output_path: str,
        translate_func,
        target_lang: str = "en",
        source_lang: str = "auto"
    ) -> Dict:
        """
        翻译图片并渲染
        
        Args:
            image_path: 输入图片路径
            output_path: 输出图片路径
            translate_func: 翻译函数
            target_lang: 目标语言
            source_lang: 源语言
            
        Returns:
            翻译结果信息
        """
        try:
            # 1. 提取文字块
            logger.info("1. 提取文字块...")
            text_blocks = self.extract_text_blocks_tesseract(image_path)
            
            if not text_blocks:
                logger.warning("未检测到文字")
                return {
                    "success": False,
                    "message": "未检测到文字"
                }
            
            # 2. 读取图片
            image_pil = Image.open(image_path).convert("RGB")
            
            # 3. 翻译每个文字块
            logger.info(f"2. 翻译 {len(text_blocks)} 个文字块...")
            for block in text_blocks:
                translated = translate_func(
                    block.text, 
                    target_lang=target_lang,
                    source_lang=source_lang
                )
                block.translated_text = translated if translated else block.text
                logger.info(f"   '{block.text}' -> '{block.translated_text}'")
            
            # 4. 去除原文字（可选）
            logger.info("3. 去除原文字...")
            image_pil = self.remove_text_regions(image_pil, text_blocks)
            
            # 5. 渲染翻译后的文字
            logger.info("4. 渲染翻译后的文字...")
            for block in text_blocks:
                font_size = self.estimate_font_size(block.bbox, block.translated_text)
                color = self.get_text_color(image_pil, block.bbox)
                self.draw_text_on_image(
                    image_pil,
                    block.translated_text,
                    block.bbox,
                    font_size,
                    color
                )
            
            # 6. 保存结果
            image_pil.save(output_path, quality=95)
            logger.info(f"5. 保存结果到: {output_path}")
            
            return {
                "success": True,
                "output_path": output_path,
                "text_blocks_count": len(text_blocks),
                "translations": [
                    {
                        "original": block.text,
                        "translated": block.translated_text,
                        "position": block.bbox
                    }
                    for block in text_blocks
                ]
            }
            
        except Exception as e:
            logger.error(f"图片翻译失败: {e}", exc_info=True)
            return {
                "success": False,
                "message": str(e)
            }


# 单例
_image_translator_instance = None


def get_image_translator() -> ImageTranslator:
    """获取图片翻译器实例"""
    global _image_translator_instance
    
    if _image_translator_instance is None:
        _image_translator_instance = ImageTranslator()
    
    return _image_translator_instance
