# 图片翻译渲染实现指南

## 功能说明

将图片中的文字识别、翻译后，**渲染回原图位置**，返回翻译后的图片。

示例：
- 输入：包含中文文字的图片
- 输出：文字已翻译成英文的图片（文字位置、大小、颜色保持不变）

## 技术栈

### 1. **OCR 带位置信息**
- ✅ **Tesseract**：支持位置信息提取
- ✅ **PaddleOCR**：更准确，支持多语言
- 方法：`pytesseract.image_to_data()` 或 PaddleOCR API

### 2. **图像处理**
- 📦 **OpenCV** (`opencv-python`): 图像修复、绘制
- 📦 **Pillow** (`PIL`): 图像处理、文字渲染
- 功能：
  - 去除原文字（inpainting）
  - 估算字体大小
  - 提取文字颜色
  - 渲染翻译文字

### 3. **翻译服务**
- ✅ 已实现：Gemini, DeepSeek, 百度, 腾讯

## 安装依赖

### 快速安装（推荐）

```bash
# 使用 conda (如果你用 Anaconda)
conda install opencv -c conda-forge
conda install pillow

# 或使用 pip（可能需要较长时间编译）
pip install opencv-python pillow
```

### macOS 使用 Homebrew

```bash
# 安装预编译的 OpenCV
brew install opencv

# 然后安装 Python 绑定
pip install opencv-python
```

## API 使用

### 文本模式（当前已实现）

```bash
curl -X POST "http://localhost:8000/api/translate" \\
  -F "file=@image.png" \\
  -F "render_mode=text" \\
  -F "target_lang=en"
```

返回 JSON：
```json
{
  "success": true,
  "data": {
    "original_text": "你好，世界",
    "translated_text": "Hello, World",
    "filename": "image.png"
  }
}
```

### 图片渲染模式（需要 OpenCV）

```bash
curl -X POST "http://localhost:8000/api/translate" \\
  -F "file=@image.png" \\
  -F "render_mode=image" \\
  -F "target_lang=en" \\
  -F "source_lang=zh" \\
  --output translated_image.png
```

返回：翻译后的图片文件

## 实现原理

### 流程

```
1. 上传图片
   ↓
2. OCR 提取文字 + 位置（bounding box）
   ↓
3. 翻译每个文字块
   ↓
4. 图像修复：去除原文字
   ↓
5. 估算字体样式（大小、颜色）
   ↓
6. 渲染翻译文字到原位置
   ↓
7. 返回处理后的图片
```

### 核心代码已创建

文件位置：`backend/services/image_translator.py`

包含：
- ✅ `TextBlock`: 文字块数据结构
- ✅ `ImageTranslator`: 图片翻译器类
- ✅ `extract_text_blocks_tesseract()`: 提取文字和位置
- ✅ `remove_text_regions()`: 去除原文字
- ✅ `estimate_font_size()`: 估算字体大小
- ✅ `get_text_color()`: 提取文字颜色
- ✅ `draw_text_on_image()`: 渲染文字
- ✅ `translate_image()`: 完整流程

### 已集成到 API

文件位置：`backend/app.py`
- ✅ 支持 `render_mode` 参数
- ✅ `render_mode=text`: 返回文本
- ✅ `render_mode=image`: 返回图片

## 快速测试

### 1. 安装 OpenCV (简化版)

```bash
# 只安装核心模块（更快）
pip install opencv-python-headless
```

### 2. 测试图片翻译

```python
import sys
sys.path.insert(0, '.')

from backend.services.image_translator import get_image_translator
from backend.services.translate_service import get_translate_service

# 初始化
translator = get_image_translator()
translate_service = get_translate_service()

# 翻译图片
result = translator.translate_image(
    image_path="test.png",
    output_path="translated.png",
    translate_func=lambda text, **kwargs: translate_service.translate(text, **kwargs),
    target_lang="en",
    source_lang="zh"
)

print(result)
```

## 优化建议

### 1. 提高准确性
- 使用 **EasyOCR** 或 **PaddleOCR**（比 Tesseract 更准确）
- 添加文字检测预处理（去噪、二值化）

### 2. 提升渲染质量
- **字体匹配**：使用 OpenCV 的字体识别
- **背景修复**：使用更好的 inpainting 算法（LaMa, MAT）
- **文字效果**：支持描边、阴影、渐变

### 3. 性能优化
- 并行处理多个文字块
- 缓存字体加载
- 使用 GPU 加速（CUDA）

## 进阶功能

### 1. 文字方向检测
```python
# 检测文字角度并旋转
angle = estimate_text_angle(bbox, image)
rotated_text = rotate_text(text, angle)
```

### 2. 多行文字处理
```python
# 合并相近的文字块
merged_blocks = merge_nearby_blocks(text_blocks, threshold=10)
```

### 3. 背景自适应
```python
# 根据背景自动调整文字颜色
bg_color = get_background_color(image, bbox)
text_color = get_contrast_color(bg_color)
```

## 常见问题

### Q: 为什么 OpenCV 安装这么慢？
A: OpenCV 需要编译 C++ 代码。建议使用：
- `opencv-python-headless`（无 GUI，更小更快）
- conda 安装（预编译）
- 系统包管理器（brew, apt）

### Q: 翻译后的文字模糊或不清晰？
A: 需要：
- 提高输出图片质量（quality=95）
- 使用抗锯齿字体渲染
- 匹配原图的 DPI

### Q: 文字位置不准确？
A: OCR 可能不准确，可以：
- 使用更好的 OCR 引擎（PaddleOCR）
- 图片预处理（增强对比度）
- 手动校准位置偏移

## 参考资源

- [Tesseract OCR](https://github.com/tesseract-ocr/tesseract)
- [PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR)
- [OpenCV Inpainting](https://docs.opencv.org/master/df/d3d/tutorial_py_inpainting.html)
- [PIL ImageDraw](https://pillow.readthedocs.io/en/stable/reference/ImageDraw.html)

## 许可证

本项目使用的主要库：
- Tesseract: Apache 2.0
- OpenCV: Apache 2.0
- Pillow: HPND License
