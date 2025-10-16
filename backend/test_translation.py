#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
翻译服务测试脚本

测试 DeepSeek 和 Gemini 翻译功能，以及自动故障转移
"""

import sys
import os
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from backend.services.translate_service import get_translate_service
from backend.config import TRANSLATE_CONFIG


def test_translation():
    """测试翻译功能"""
    
    # 测试文本
    test_texts = {
        "中文": "你好，这是一个测试文本。人工智能正在改变世界。",
        "英文": "Hello, this is a test text. Artificial intelligence is changing the world.",
        "日文": "こんにちは、これはテストテキストです。人工知能が世界を変えています。"
    }
    
    print("=" * 80)
    print("🧪 翻译服务测试")
    print("=" * 80)
    
    # 显示配置
    print(f"\n📋 当前配置:")
    print(f"  主要服务: {TRANSLATE_CONFIG['service']}")
    print(f"  备用服务: {TRANSLATE_CONFIG['fallback_service']}")
    print(f"  DeepSeek API Key: {'✅ 已配置' if TRANSLATE_CONFIG['deepseek']['api_key'] else '❌ 未配置'}")
    print(f"  Gemini API Key: {'✅ 已配置' if TRANSLATE_CONFIG['gemini']['api_key'] else '❌ 未配置'}")
    
    # 获取翻译服务
    print("\n🔧 初始化翻译服务...")
    translate_service = get_translate_service()
    print(f"  主要服务: {translate_service.service}")
    print(f"  备用服务: {translate_service.fallback_service}")
    
    # 测试翻译
    print("\n" + "=" * 80)
    print("🌐 开始翻译测试")
    print("=" * 80)
    
    for lang, text in test_texts.items():
        print(f"\n📝 测试文本 ({lang}):")
        print(f"  原文: {text}")
        
        # 翻译成英文
        print(f"\n  ➡️  翻译成英文...")
        try:
            result = translate_service.translate(text, target_lang="en", source_lang="auto")
            if result:
                print(f"  ✅ 成功: {result}")
            else:
                print(f"  ❌ 失败: 返回空结果")
        except Exception as e:
            print(f"  ❌ 异常: {e}")
        
        # 翻译成中文
        if lang != "中文":
            print(f"\n  ➡️  翻译成中文...")
            try:
                result = translate_service.translate(text, target_lang="zh", source_lang="auto")
                if result:
                    print(f"  ✅ 成功: {result}")
                else:
                    print(f"  ❌ 失败: 返回空结果")
            except Exception as e:
                print(f"  ❌ 异常: {e}")
    
    print("\n" + "=" * 80)
    print("✅ 测试完成")
    print("=" * 80)


def test_gemini_directly():
    """直接测试Gemini"""
    print("\n" + "=" * 80)
    print("🤖 直接测试 Gemini API")
    print("=" * 80)
    
    from backend.services.translate_service import TranslateService
    
    gemini_service = TranslateService(service="gemini")
    
    test_text = "Hello world! How are you today?"
    print(f"\n原文: {test_text}")
    print(f"翻译成中文...")
    
    try:
        result = gemini_service.translate(test_text, target_lang="zh")
        if result:
            print(f"✅ 翻译结果: {result}")
        else:
            print(f"❌ 翻译失败")
    except Exception as e:
        print(f"❌ 错误: {e}")


def test_fallback():
    """测试故障转移"""
    print("\n" + "=" * 80)
    print("🔄 测试自动故障转移")
    print("=" * 80)
    
    from backend.services.translate_service import TranslateService
    
    # 模拟主服务失败的场景（使用无效的API Key）
    print("\n使用无效的 DeepSeek API Key 来测试故障转移...")
    
    # 创建一个会失败的服务实例
    service = TranslateService(service="deepseek", fallback_service="gemini")
    
    # 临时替换API Key为无效值
    from backend.config import TRANSLATE_CONFIG
    original_key = TRANSLATE_CONFIG["deepseek"]["api_key"]
    TRANSLATE_CONFIG["deepseek"]["api_key"] = "invalid_key_for_testing"
    
    test_text = "This is a test for automatic fallback mechanism."
    print(f"\n原文: {test_text}")
    print(f"翻译成中文...")
    
    try:
        result = service.translate(test_text, target_lang="zh")
        if result:
            print(f"✅ 翻译成功（应该是通过备用服务）: {result}")
        else:
            print(f"❌ 翻译失败")
    except Exception as e:
        print(f"❌ 错误: {e}")
    finally:
        # 恢复原始API Key
        TRANSLATE_CONFIG["deepseek"]["api_key"] = original_key


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="翻译服务测试")
    parser.add_argument("--test-gemini", action="store_true", help="直接测试Gemini")
    parser.add_argument("--test-fallback", action="store_true", help="测试故障转移")
    
    args = parser.parse_args()
    
    if args.test_gemini:
        test_gemini_directly()
    elif args.test_fallback:
        test_fallback()
    else:
        # 默认运行全部测试
        test_translation()
        test_gemini_directly()
