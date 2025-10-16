#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
启动服务器脚本
"""
import sys
from pathlib import Path

# 添加项目根目录到Python路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 导入并启动应用
from backend.app import app
import uvicorn

if __name__ == "__main__":
    print("=" * 60)
    print("启动图片翻译器平台服务...")
    print("=" * 60)
    print(f"访问地址: http://localhost:8000")
    print(f"API文档: http://localhost:8000/docs")
    print("=" * 60)
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        log_level="info"
    )
