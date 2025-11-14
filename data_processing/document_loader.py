import os
import fitz  # PyMuPDF
from docx import Document
import pandas as pd
import chardet

class MultiFormatLoader:
    def __init__(self):
        # 初始化加载器，移除了OCR相关功能
        pass
    
    def load_from_directory(self, directory_path):
        """从目录加载所有文档"""
        documents = []
        
        for root, dirs, files in os.walk(directory_path):
            for file in files:
                file_path = os.path.join(root, file)
                try:
                    if file.endswith('.pdf'):
                        content = self._load_pdf(file_path)
                    elif file.endswith('.docx'):
                        content = self._load_docx(file_path)
                    elif file.endswith(('.xlsx', '.xls')):
                        content = self._load_excel(file_path)
                    elif file.endswith('.txt'):
                        content = self._load_txt(file_path)
                    # 移除图片OCR处理功能
                    else:
                        continue
                    
                    documents.append({
                        'file_path': file_path,
                        'content': content,
                        'file_type': os.path.splitext(file)[1]
                    })
                    
                except Exception as e:
                    print(f"加载文件 {file_path} 时出错: {str(e)}")
                    continue
        
        return documents
    
    # def _load_pdf(self, file_path):
    #     """加载PDF文件"""
    #     text = ""
    #     with fitz.open(file_path) as doc:
    #         for page in doc:
    #             text += page.get_text()
    #     return text
    
    def _load_docx(self, file_path):
        """加载Word文档，基于doc.py的表格提取方法"""
        try:
            doc = Document(file_path)
            print(f"✅ 成功打开文档: {file_path}")
        except Exception as e:
            print(f"❌ 打开Word文档失败: {file_path}, 错误: {e}")
            return ""
        
        text = ""
        
        # 处理段落
        for paragraph in doc.paragraphs:
            if paragraph.text.strip():
                text += paragraph.text + "\n\n"
        
        # 改进的表格处理逻辑
        if doc.tables:
            text += "\n" + "="*60 + " 表格内容 " + "="*60 + "\n\n"
            text += f"文档中共有 {len(doc.tables)} 个表格\n\n"
            
            for table_index, table in enumerate(doc.tables, 1):
                text += f"{'='*30} 表格 {table_index} {'='*30}\n"
                
                try:
                    # 获取表格基本信息
                    row_count = len(table.rows)
                    col_count = len(table.columns) if table.rows else 0
                    text += f"表格信息: {row_count}行, {col_count}列\n"
                    
                    if row_count == 0 or col_count == 0:
                        text += "⚠️  表格没有数据\n"
                        continue
                    
                    # 提取表头（假设第一行是表头）
                    headers = []
                    header_row = table.rows[0]
                    for cell_index, cell in enumerate(header_row.cells):
                        cell_text = cell.text.strip()
                        headers.append(cell_text if cell_text else f"列{cell_index+1}")
                    
                    text += "\n" + "表头: " + " | ".join(headers) + "\n"
                    text += "-" * (sum(len(h) for h in headers) + (len(headers) - 1) * 3 + 4) + "\n"
                    
                    # 提取所有行数据
                    valid_rows = 0
                    for row_index, row in enumerate(table.rows):
                        try:
                            row_data = []
                            for cell_index, cell in enumerate(row.cells):
                                cell_text = cell.text.strip()
                                row_data.append(cell_text)
                            
                            # 使用更清晰的格式显示表格行
                            text += " | ".join(row_data) + "\n"
                            valid_rows += 1
                            
                        except Exception as e:
                            text += f"⚠️  读取行 {row_index+1} 时出错: {str(e)}\n"
                            continue
                    
                    text += f"\n✅ 表格 {table_index} 成功读取 {valid_rows} 行数据\n\n"
                    
                    # 尝试将表格转换为DataFrame格式（仅用于验证，内容已加入文本）
                    try:
                        table_data = []
                        for row in table.rows:
                            row_dict = {}
                            for cell_index, cell in enumerate(row.cells):
                                key = headers[cell_index] if cell_index < len(headers) else f"列{cell_index+1}"
                                row_dict[key] = cell.text.strip()
                            table_data.append(row_dict)
                        
                        # 验证转换是否成功，但不改变文本输出格式
                        df = pd.DataFrame(table_data)
                        print(f"✅ 表格 {table_index} 成功转换为DataFrame，形状: {df.shape}")
                    except Exception as e:
                        print(f"⚠️  表格 {table_index} 转换为DataFrame失败（不影响文本提取）: {e}")
                    
                except Exception as e:
                    text += f"❌ 处理表格 {table_index} 时发生错误: {str(e)}\n\n"
                    continue
            
            text += "="*128 + "\n\n"
            print(f"✅ 所有表格处理完成，共 {len(doc.tables)} 个表格")
        
        return text.strip()
    
    # def _load_excel(self, file_path):
    #     """加载Excel文件"""
    #     text = ""
    #     excel_file = pd.ExcelFile(file_path)
        
    #     for sheet_name in excel_file.sheet_names:
    #         df = pd.read_excel(file_path, sheet_name=sheet_name)
    #         text += f"Sheet: {sheet_name}\n"
    #         text += df.to_string() + "\n\n"
        
    #     return text
    
    # def _load_txt(self, file_path):
    #     """加载文本文件，自动检测编码"""
    #     with open(file_path, 'rb') as f:
    #         raw_data = f.read()
    #         encoding = chardet.detect(raw_data)['encoding']
        
    #     with open(file_path, 'r', encoding=encoding) as f:
    #         return f.read()
    
    # 移除OCR相关方法