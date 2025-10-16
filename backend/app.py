# -*- coding: utf-8 -*-
"""
图片翻译器平台 - FastAPI主应用
"""

import logging
from pathlib import Path
from typing import Optional
import shutil

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, HTMLResponse, FileResponse
from fastapi.middleware.cors import CORSMiddleware
import uuid

from backend.config import APP_CONFIG, UPLOAD_CONFIG
from backend.services.ocr_service import get_ocr_service
from backend.services.translate_service import get_translate_service
from backend.services.image_translator import get_image_translator

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建FastAPI应用
app = FastAPI(title="图片翻译器平台", version="1.0.0")

# CORS配置
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载静态文件
app.mount("/static", StaticFiles(directory="frontend"), name="static")


@app.get("/", response_class=HTMLResponse)
async def index():
    """返回首页"""
    index_file = Path("frontend/index.html")
    if index_file.exists():
        return index_file.read_text(encoding="utf-8")
    return "<h1>图片翻译器平台</h1><p>请运行 frontend/index.html</p>"


@app.post("/api/translate")
async def translate_image(
    file: UploadFile = File(...),
    target_lang: str = Form("en"),
    source_lang: str = Form("auto"),
    render_mode: str = Form("text"),  # "text" 或 "image"
):
    """
    图片翻译API
    
    Args:
        file: 上传的图片文件
        target_lang: 目标语言
        source_lang: 源语言
        render_mode: "text" 返回文本, "image" 返回图片
        
    Returns:
        文本模式: JSON(识别和翻译结果)
        图片模式: 翻译后的图片文件
    """
    try:
        # 检查文件类型
        file_ext = file.filename.split(".")[-1].lower()
        if file_ext not in UPLOAD_CONFIG["allowed_extensions"]:
            raise HTTPException(400, f"不支持的文件格式: {file_ext}")
        
        # 保存上传的文件
        upload_dir = UPLOAD_CONFIG["upload_dir"]
        unique_id = str(uuid.uuid4())[:8]
        filename = f"{unique_id}_{file.filename}"
        file_path = upload_dir / filename
        
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        logger.info(f"文件上传成功: {file_path}")
        
        # 根据模式处理
        if render_mode == "image":
            # 图片模式: 翻译并渲染到图片
            logger.info("使用图片渲染模式")
            
            image_translator = get_image_translator()
            translate_service = get_translate_service()
            
            # 输出文件
            output_filename = f"translated_{unique_id}_{file.filename}"
            output_path = upload_dir / output_filename
            
            # 翻译图片
            result = image_translator.translate_image(
                image_path=str(file_path),
                output_path=str(output_path),
                translate_func=lambda text, **kwargs: translate_service.translate(text, **kwargs),
                target_lang=target_lang,
                source_lang=source_lang
            )
            
            if not result["success"]:
                raise HTTPException(500, result.get("message", "图片翻译失败"))
            
            # 返回图片文件
            return FileResponse(
                path=str(output_path),
                media_type=f"image/{file_ext}",
                filename=output_filename,
                headers={
                    "X-Text-Blocks-Count": str(result["text_blocks_count"]),
                    "X-Translation-Success": "true"
                }
            )
            
        else:
            # 文本模式: 只返回翻译文本
            logger.info("使用文本模式")
            
            # OCR识别
            ocr_service = get_ocr_service()
            recognized_text = ocr_service.recognize(str(file_path))
            
            if not recognized_text:
                raise HTTPException(400, "未能识别图片中的文字")
            
            logger.info(f"OCR识别成功，文本长度: {len(recognized_text)}")
            
            # 翻译
            translate_service = get_translate_service()
            translated_text = translate_service.translate(
                recognized_text,
                target_lang=target_lang,
                source_lang=source_lang
            )
            
            if not translated_text:
                raise HTTPException(500, "翻译失败")
            
            logger.info(f"翻译成功")
            
            # 返回结果
            return JSONResponse({
                "success": True,
                "data": {
                    "original_text": recognized_text,
                    "translated_text": translated_text,
                    "source_lang": source_lang,
                    "target_lang": target_lang,
                    "filename": file.filename
                }
            })
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"处理失败: {e}", exc_info=True)
        raise HTTPException(500, f"处理失败: {str(e)}")


@app.get("/api/health")
async def health_check():
    """健康检查"""
    from backend.config import get_config_status
    
    try:
        status = get_config_status()
        return JSONResponse({
            "status": "ok",
            "config": status
        })
    except Exception as e:
        return JSONResponse({
            "status": "error",
            "message": str(e)
        }, status_code=500)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "backend.app:app",
        host=APP_CONFIG["host"],
        port=APP_CONFIG["port"],
        reload=APP_CONFIG["debug"]
    )
