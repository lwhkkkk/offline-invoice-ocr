import os
from paddleocr import PaddleOCR
import fitz  # PyMuPDF
import uuid

class OCREngine:
    _instance = None
    _ocr = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(OCREngine, cls).__new__(cls)
            # 初始化 PaddleOCR 默认中文，自动下载模型
            print("初始化 PaddleOCR 模型中 (首次运行会自动下载)...")
            cls._ocr = PaddleOCR(use_angle_cls=True, lang="ch", enable_mkldnn=False)
        return cls._instance

    def extract_text(self, image_path):
        """对输入的图片进行OCR提取坐标与文本。"""
        result = self._ocr.ocr(image_path)
        # res格式: [ [ [[x1,y1],[x2,y2],[x3,y3],[x4,y4]], ('文字内容', 置信度) ], ... ]
        if not result or not result[0]:
            return []
        return result[0]

def convert_pdf_to_img(pdf_path, output_dir):
    """提取PDF首页面保存为高分辨率jpg，用于OCR及前端显示"""
    doc = fitz.open(pdf_path)
    if len(doc) == 0:
        return None
    page = doc.load_page(0)
    # 设置分辨率，增强识别率
    zoom_x = 2.0
    zoom_y = 2.0
    mat = fitz.Matrix(zoom_x, zoom_y)
    pix = page.get_pixmap(matrix=mat, alpha=False)
    
    out_filename = f"{uuid.uuid4().hex}.jpg"
    out_path = os.path.join(output_dir, out_filename)
    pix.save(out_path)
    return out_path
