# finance_knowledge_base/data_processing/ocr_processor.py
"""
OCR处理器
专门用于处理图片中的文字识别
"""

import logging
from paddleocr import PaddleOCR

class OCRProcessor:
    """OCR处理器类"""
    
    def __init__(self, use_angle_cls=True, lang='ch'):
        self.logger = logging.getLogger(__name__)
        try:
            self.ocr_engine = PaddleOCR(
                use_angle_cls=use_angle_cls,
                lang=lang,
                show_log=False
            )
            self.logger.info("OCR引擎初始化成功")
        except Exception as e:
            self.logger.error(f"OCR引擎初始化失败: {str(e)}")
            raise
    
    def process_image(self, image_path):
        """处理单张图片"""
        try:
            result = self.ocr_engine.ocr(image_path, cls=True)
            text = self._extract_text_from_result(result)
            return text
        except Exception as e:
            self.logger.error(f"处理图片 {image_path} 时出错: {str(e)}")
            return ""
    
    def _extract_text_from_result(self, result):
        """从OCR结果中提取文本"""
        text = ""
        if result and result[0]:
            for line in result:
                for word_info in line:
                    text += word_info[1][0] + " "
                text += "\n"
        return text.strip()
    
    def batch_process(self, image_paths):
        """批量处理图片"""
        results = {}
        for image_path in image_paths:
            text = self.process_image(image_path)
            results[image_path] = text
        return results