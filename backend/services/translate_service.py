# -*- coding: utf-8 -*-
"""
翻译服务

支持多种翻译API：
- DeepSeek（推荐）
- Google Translate
- 百度翻译
- 腾讯翻译
"""

import logging
from typing import Optional
import requests

logger = logging.getLogger(__name__)


class TranslateService:
    """翻译服务"""

    def __init__(self, service: str = "deepseek", fallback_service: str = None):
        """
        初始化翻译服务
        
        Args:
            service: 翻译服务类型 (deepseek, gemini, google, baidu, tencent)
            fallback_service: 备用翻译服务
        """
        self.service = service.lower()
        self.fallback_service = fallback_service.lower() if fallback_service else None
        logger.info(f"初始化翻译服务: {self.service}")
        if self.fallback_service:
            logger.info(f"备用翻译服务: {self.fallback_service}")

    def translate(
        self,
        text: str,
        target_lang: str = "en",
        source_lang: str = "auto"
    ) -> Optional[str]:
        """
        翻译文本（支持自动故障转移）
        
        Args:
            text: 待翻译文本
            target_lang: 目标语言 (en, zh, ja, ko, etc.)
            source_lang: 源语言 (auto 为自动检测)
            
        Returns:
            翻译后的文本
        """
        if not text or not text.strip():
            return ""
        
        # 尝试主要服务
        try:
            result = self._translate_with_service(self.service, text, target_lang, source_lang)
            if result:
                return result
        except Exception as e:
            logger.warning(f"{self.service} 翻译失败: {e}")
        
        # 如果主要服务失败，尝试备用服务
        if self.fallback_service:
            try:
                logger.info(f"切换到备用翻译服务: {self.fallback_service}")
                result = self._translate_with_service(self.fallback_service, text, target_lang, source_lang)
                if result:
                    logger.info(f"备用服务 {self.fallback_service} 翻译成功")
                    return result
            except Exception as e:
                logger.error(f"备用服务 {self.fallback_service} 也失败: {e}")
        
        logger.error("所有翻译服务均失败")
        return None
    
    def _translate_with_service(
        self,
        service: str,
        text: str,
        target_lang: str,
        source_lang: str
    ) -> Optional[str]:
        """使用指定服务翻译"""
        if service == "deepseek":
            return self._translate_deepseek(text, target_lang, source_lang)
        elif service == "gemini":
            return self._translate_gemini(text, target_lang, source_lang)
        elif service == "google":
            return self._translate_google(text, target_lang, source_lang)
        elif service == "baidu":
            return self._translate_baidu(text, target_lang, source_lang)
        elif service == "tencent":
            return self._translate_tencent(text, target_lang, source_lang)
        else:
            raise ValueError(f"不支持的翻译服务: {service}")

    def _translate_deepseek(self, text: str, target_lang: str, source_lang: str) -> str:
        """使用DeepSeek翻译"""
        from backend.config import TRANSLATE_CONFIG
        
        config = TRANSLATE_CONFIG["deepseek"]
        if not config["api_key"]:
            raise ValueError("DeepSeek API Key未配置")
        
        # 构建提示词
        lang_map = {
            "en": "英语",
            "zh": "中文",
            "ja": "日语",
            "ko": "韩语",
            "es": "西班牙语",
            "fr": "法语",
            "de": "德语",
        }
        target_lang_name = lang_map.get(target_lang, target_lang)
        
        prompt = f"请将以下文本翻译成{target_lang_name}，只返回翻译结果，不要任何解释：\\n\\n{text}"
        
        # 调用DeepSeek API
        url = f"{config['base_url']}/v1/chat/completions"
        headers = {
            "Authorization": f"Bearer {config['api_key']}",
            "Content-Type": "application/json"
        }
        data = {
            "model": "deepseek-chat",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.3
        }
        
        response = requests.post(url, headers=headers, json=data, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        return result["choices"][0]["message"]["content"].strip()

    def _translate_gemini(self, text: str, target_lang: str, source_lang: str) -> str:
        """使用Gemini翻译"""
        from backend.config import TRANSLATE_CONFIG
        
        config = TRANSLATE_CONFIG["gemini"]
        if not config["api_key"]:
            raise ValueError("Gemini API Key未配置")
        
        # 构建提示词
        lang_map = {
            "en": "English",
            "zh": "Chinese",
            "ja": "Japanese",
            "ko": "Korean",
            "es": "Spanish",
            "fr": "French",
            "de": "German",
        }
        target_lang_name = lang_map.get(target_lang, target_lang)
        
        # 使用英文提示词以提高成功率
        prompt = f"Translate the following text to {target_lang_name}. Only return the translation, no explanations:\n\n{text}"
        
        # 调用Gemini API (使用 gemini-2.5-flash 模型)
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={config['api_key']}"
        headers = {
            "Content-Type": "application/json"
        }
        data = {
            "contents": [{
                "parts": [{"text": prompt}]
            }],
            "generationConfig": {
                "temperature": 0.3,
                "maxOutputTokens": 2048,
            },
            "safetySettings": [
                {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
                {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"}
            ]
        }
        
        try:
            response = requests.post(url, headers=headers, json=data, timeout=60)
            response.raise_for_status()
            
            result = response.json()
            
            # 解析Gemini响应
            if "candidates" in result and len(result["candidates"]) > 0:
                candidate = result["candidates"][0]
                if "content" in candidate and "parts" in candidate["content"]:
                    parts = candidate["content"]["parts"]
                    if len(parts) > 0 and "text" in parts[0]:
                        return parts[0]["text"].strip()
            
            # 检查是否有错误信息
            if "error" in result:
                raise Exception(f"Gemini API错误: {result['error'].get('message', 'Unknown error')}")
            
            raise Exception(f"Gemini API返回格式错误: {result}")
        except requests.exceptions.RequestException as e:
            logger.error(f"Gemini API请求失败: {e}")
            raise Exception(f"Gemini API网络错误: {str(e)}")

    def _translate_google(self, text: str, target_lang: str, source_lang: str) -> str:
        """使用Google Translate翻译"""
        from backend.config import TRANSLATE_CONFIG
        
        config = TRANSLATE_CONFIG["google"]
        if not config["api_key"]:
            raise ValueError("Google Translate API Key未配置")
        
        url = "https://translation.googleapis.com/language/translate/v2"
        params = {
            "key": config["api_key"],
            "q": text,
            "target": target_lang,
        }
        
        if source_lang != "auto":
            params["source"] = source_lang
        
        response = requests.post(url, params=params, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        return result["data"]["translations"][0]["translatedText"]

    def _translate_baidu(self, text: str, target_lang: str, source_lang: str) -> str:
        """使用百度翻译"""
        import hashlib
        import random
        from backend.config import TRANSLATE_CONFIG
        
        config = TRANSLATE_CONFIG["baidu"]
        if not all([config["app_id"], config["api_key"]]):
            raise ValueError("百度翻译配置不完整")
        
        # 语言代码转换
        lang_map = {"zh": "zh", "en": "en", "ja": "jp", "ko": "kor"}
        from_lang = lang_map.get(source_lang, "auto")
        to_lang = lang_map.get(target_lang, "en")
        
        # 生成签名
        salt = str(random.randint(32768, 65536))
        sign_str = config["app_id"] + text + salt + config["api_key"]
        sign = hashlib.md5(sign_str.encode()).hexdigest()
        
        url = "https://fanyi-api.baidu.com/api/trans/vip/translate"
        params = {
            "q": text,
            "from": from_lang,
            "to": to_lang,
            "appid": config["app_id"],
            "salt": salt,
            "sign": sign
        }
        
        response = requests.get(url, params=params, timeout=30)
        response.raise_for_status()
        
        result = response.json()
        if "trans_result" in result:
            return result["trans_result"][0]["dst"]
        else:
            raise Exception(f"百度翻译API错误: {result.get('error_msg', '未知错误')}")

    def _translate_tencent(self, text: str, target_lang: str, source_lang: str) -> str:
        """使用腾讯翻译（待实现）"""
        raise NotImplementedError("腾讯翻译暂未实现")


# 单例模式
_translate_service_instance = None


def get_translate_service(service: Optional[str] = None, fallback_service: Optional[str] = None) -> TranslateService:
    """获取翻译服务实例（单例）"""
    global _translate_service_instance
    
    if _translate_service_instance is None or (service and _translate_service_instance.service != service):
        from backend.config import TRANSLATE_CONFIG
        service = service or TRANSLATE_CONFIG["service"]
        fallback_service = fallback_service or TRANSLATE_CONFIG["fallback_service"]
        _translate_service_instance = TranslateService(service=service, fallback_service=fallback_service)
    
    return _translate_service_instance
