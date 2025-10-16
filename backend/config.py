# -*- coding: utf-8 -*-
"""
配置管理模块
"""

import os
from pathlib import Path
from typing import Optional

try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv(*args, **kwargs):
        pass

# 加载环境变量
project_root = Path(__file__).parent.parent
env_file = project_root / ".env"
if env_file.exists():
    load_dotenv(env_file)

# OCR配置
OCR_CONFIG = {
    "engine": os.getenv("OCR_ENGINE", "paddleocr"),  # paddleocr, tesseract, baidu, google
    "tesseract_path": os.getenv("TESSERACT_PATH", "/usr/local/bin/tesseract"),
    "baidu": {
        "app_id": os.getenv("BAIDU_OCR_APP_ID"),
        "api_key": os.getenv("BAIDU_OCR_API_KEY"),
        "secret_key": os.getenv("BAIDU_OCR_SECRET_KEY"),
    },
    "google_credentials": os.getenv("GOOGLE_APPLICATION_CREDENTIALS"),
}

# 翻译API配置
TRANSLATE_CONFIG = {
    "service": os.getenv("TRANSLATE_SERVICE", "deepseek"),  # deepseek, gemini, google, baidu, tencent
    "fallback_service": os.getenv("FALLBACK_TRANSLATE_SERVICE"),  # 备用服务
    "deepseek": {
        "api_key": os.getenv("DEEPSEEK_API_KEY"),
        "base_url": os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com"),
    },
    "gemini": {
        "api_key": os.getenv("GEMINI_API_KEY"),
    },
    "google": {
        "api_key": os.getenv("GOOGLE_TRANSLATE_API_KEY"),
    },
    "baidu": {
        "app_id": os.getenv("BAIDU_TRANSLATE_APP_ID"),
        "api_key": os.getenv("BAIDU_TRANSLATE_API_KEY"),
    },
    "tencent": {
        "secret_id": os.getenv("TENCENT_SECRET_ID"),
        "secret_key": os.getenv("TENCENT_SECRET_KEY"),
    },
}

# 数据库配置
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./translate.db")

# 应用配置
APP_CONFIG = {
    "host": os.getenv("HOST", "0.0.0.0"),
    "port": int(os.getenv("PORT", 8000)),
    "debug": os.getenv("DEBUG", "false").lower() == "true",
}

# 上传配置
UPLOAD_CONFIG = {
    "max_size": int(os.getenv("MAX_UPLOAD_SIZE", 10 * 1024 * 1024)),  # 10MB
    "upload_dir": Path(os.getenv("UPLOAD_DIR", "./uploads")),
    "allowed_extensions": os.getenv("ALLOWED_EXTENSIONS", "jpg,jpeg,png,webp").split(","),
}

# 确保上传目录存在
UPLOAD_CONFIG["upload_dir"].mkdir(exist_ok=True, parents=True)

# 积分系统配置
POINTS_CONFIG = {
    "per_translation": int(os.getenv("POINTS_PER_TRANSLATION", 10)),
    "free_trial": int(os.getenv("FREE_TRIAL_POINTS", 100)),
}

# 安全配置
SECURITY_CONFIG = {
    "secret_key": os.getenv("SECRET_KEY", "change-this-in-production"),
    "jwt_algorithm": os.getenv("JWT_ALGORITHM", "HS256"),
    "jwt_expire_minutes": int(os.getenv("JWT_EXPIRE_MINUTES", 30)),
}


def get_config_status() -> dict:
    """获取配置状态"""
    return {
        "ocr_engine": OCR_CONFIG["engine"],
        "ocr_configured": bool(
            OCR_CONFIG["engine"] in ["paddleocr", "tesseract"]
            or OCR_CONFIG["baidu"]["api_key"]
            or OCR_CONFIG["google_credentials"]
        ),
        "translate_service": TRANSLATE_CONFIG["service"],
        "translate_configured": bool(
            TRANSLATE_CONFIG["deepseek"]["api_key"]
            or TRANSLATE_CONFIG["google"]["api_key"]
            or TRANSLATE_CONFIG["baidu"]["api_key"]
            or TRANSLATE_CONFIG["tencent"]["secret_id"]
        ),
        "database": DATABASE_URL,
        "upload_dir": str(UPLOAD_CONFIG["upload_dir"]),
    }


if __name__ == "__main__":
    # 配置检查
    status = get_config_status()
    print("=" * 60)
    print("配置状态检查")
    print("=" * 60)
    for key, value in status.items():
        emoji = "✅" if (isinstance(value, bool) and value) or (isinstance(value, str) and value) else "❌"
        print(f"{emoji} {key}: {value}")
    print("=" * 60)
