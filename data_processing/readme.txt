finance_knowledge_base/
├── data_processing/     # 数据处理模块
│   ├── document_loader.py # 文档加载器
│   ├── text_cleaner.py  # 文本清洗器
│   ├── chunk_splitter.py # 文本分块器
│   └── ocr_processor.py # OCR处理器

各文件的简短功能说明：
1. ument_loader.py：实现了MultiFormatLoader类，用于从目录加载并解析PDF、DOCX、Excel和TXT等多种格式的文档内容。
2. teext_cleaner.py：实现了DataCleaner类，提供文本清洗功能，包括去除特殊字符、内容去重和移除模板化文本等。
3. chunk_splitter.py：实现了ChunkSplitter类，负责将文本按句子分割成指定大小的块，并支持重叠策略以保持上下文连贯性。
4. ocr_processor.py：实现了OCRProcessor类，基于PaddleOCR引擎处理图片文件，提取图片中的文字内容。