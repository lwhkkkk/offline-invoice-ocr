import os
import uuid
import shutil
import io
import openpyxl
from typing import Optional, List
from fastapi import APIRouter, UploadFile, File, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from database.db import get_db
from database.models import InvoiceMain
from ocr.engine import OCREngine, convert_pdf_to_img
from parsers.invoice_parser import InvoiceParser
from pydantic import BaseModel

router = APIRouter()
UPLOAD_DIR = "uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

class SaveInvoiceRequest(BaseModel):
    file_path: str
    invoice_no: str | None = None
    date: str | None = None
    buyer_name: str | None = None
    seller_name: str | None = None
    project_name: str | None = None
    total_amount: float | None = 0.0
    remark: str | None = None
    issuer: str | None = None

class BatchDeleteRequest(BaseModel):
    ids: List[str]

@router.post("/api/upload")
async def upload_invoice(file: UploadFile = File(...)):
    # 1. 暂存上传图片
    ext = file.filename.split('.')[-1].lower()
    save_filename = f"{uuid.uuid4().hex}.{ext}"
    save_path = os.path.join(UPLOAD_DIR, save_filename)
    
    with open(save_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
        
    img_path = save_path
    
    # 2. 如果是PDF，转高分辨率图片
    if ext == 'pdf':
        img_path = convert_pdf_to_img(save_path, UPLOAD_DIR)
        if not img_path:
            raise HTTPException(status_code=400, detail="PDF 处理转图失败")

    # 3. 提取文字
    try:
        ocr_engine = OCREngine()
        ocr_res = ocr_engine.extract_text(img_path)
        
        with open("ocr_result_log.txt", "w", encoding="utf-8") as f:
            f.write("=== 原始 OCR 识别结果 ===\n")
            # 兼容最新版 PaddleX (返回 dict) 或 传统 PaddleOCR (返回 list)
            if isinstance(ocr_res, dict) and "rec_texts" in ocr_res:
                texts = ocr_res["rec_texts"]
                f.write(f"共识别到 {len(texts)} 个文本块：\n")
                for idx, t in enumerate(texts):
                    score = ocr_res["rec_scores"][idx] if "rec_scores" in ocr_res and idx < len(ocr_res["rec_scores"]) else 0
                    line_str = f"[{idx}] {t} (置信度: {score})"
                    f.write(line_str + "\n")
                    print(line_str.encode("gbk", "replace").decode("gbk"))
            else:
                f.write(f"共识别到 {len(ocr_res)} 个文本块：\n")
                for idx, item in enumerate(ocr_res):
                    f.write(f"[{idx}] {str(item)}\n")
            f.write("==========================\n")
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR引擎报错: 记录日志时出错或识别出错 - {str(e)}")
    
    # 4. 解析字段
    parser = InvoiceParser(ocr_res)
    parsed_data = parser.parse()
    
    print("\n=== Parser 提取结果 ===")
    for k, v in parsed_data.items():
        print(f"{k}: {v}")
    print("=======================\n")
    
    parsed_data["file_path"] = img_path
    return {"status": "success", "data": parsed_data}

@router.post("/api/invoice")
def save_invoice(data: SaveInvoiceRequest, db: Session = Depends(get_db)):
    inv = InvoiceMain(
        file_path=data.file_path,
        invoice_no=data.invoice_no,
        date=data.date,
        buyer_name=data.buyer_name,
        seller_name=data.seller_name,
        project_name=data.project_name,
        total_amount=data.total_amount,
        remark=data.remark,
        issuer=data.issuer,
        status="confirmed"
    )
    db.add(inv)
    db.commit()
    return {"status": "success", "msg": "发票保存成功"}

@router.get("/api/invoices")
def get_invoices(db: Session = Depends(get_db)):
    invoices = db.query(InvoiceMain).order_by(InvoiceMain.created_at.desc()).all()
    return {"status": "success", "data": invoices}

@router.get("/api/export")
def export_invoices(db: Session = Depends(get_db), ids: Optional[str] = None):
    query = db.query(InvoiceMain)
    if ids:
        id_list = ids.split(",")
        query = query.filter(InvoiceMain.id.in_(id_list))
    
    invoices = query.order_by(InvoiceMain.created_at.desc()).all()
    
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "发票记录"
    
    # 写入表头
    headers = ["开票日期", "发票号码", "购买方名称", "销售方名称", "项目名称", "价税合计", "备注"]
    ws.append(headers)
    
    # 写入数据
    for inv in invoices:
        ws.append([
            inv.date or "",
            inv.invoice_no or "",
            inv.buyer_name or "",
            inv.seller_name or "",
            inv.project_name or "",
            inv.total_amount or 0.0,
            inv.remark or ""
        ])
    
    output = io.BytesIO()
    wb.save(output)
    output.seek(0)
    
    headers_dict = {
        'Content-Disposition': 'attachment; filename="invoices_export.xlsx"'
    }
    return StreamingResponse(output, headers=headers_dict, media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')

@router.post("/api/batch_upload")
async def batch_upload_invoice(files: List[UploadFile] = File(...), db: Session = Depends(get_db)):
    results = []
    try:
        ocr_engine = OCREngine()
    except Exception as e:
        return {"status": "error", "detail": f"OCR引擎初始化失败: {str(e)}"}
        
    for file in files:
        file_res = {"filename": file.filename, "status": "pending", "error": None}
        try:
            ext = file.filename.split('.')[-1].lower()
            save_filename = f"{uuid.uuid4().hex}.{ext}"
            save_path = os.path.join(UPLOAD_DIR, save_filename)
            
            with open(save_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
                
            img_path = save_path
            
            if ext == 'pdf':
                img_path = convert_pdf_to_img(save_path, UPLOAD_DIR)
                if not img_path:
                    raise Exception("PDF 转图失败")

            ocr_res = ocr_engine.extract_text(img_path)
            parser = InvoiceParser(ocr_res)
            parsed_data = parser.parse()
            
            inv = InvoiceMain(
                file_path=img_path.replace("\\", "/"),
                invoice_no=parsed_data.get("invoice_no"),
                date=parsed_data.get("date"),
                buyer_name=parsed_data.get("buyer_name"),
                seller_name=parsed_data.get("seller_name"),
                project_name=parsed_data.get("project_name"),
                total_amount=parsed_data.get("total_amount"),
                remark=parsed_data.get("remark"),
                issuer=parsed_data.get("issuer"),
                status="confirmed"
            )
            db.add(inv)
            db.commit()
            
            file_res["status"] = "success"
        except Exception as e:
            file_res["status"] = "error"
            file_res["error"] = str(e)
            
        results.append(file_res)
        
    return {"status": "success", "data": results}

@router.delete("/api/invoice/{invoice_id}")
def delete_invoice(invoice_id: str, db: Session = Depends(get_db)):
    inv = db.query(InvoiceMain).filter(InvoiceMain.id == invoice_id).first()
    if not inv:
        raise HTTPException(status_code=404, detail="发票不存在")
    
    # 尝试删除物理文件
    try:
        if inv.file_path and os.path.exists(inv.file_path):
            os.remove(inv.file_path)
    except Exception as e:
        print("清理文件失败:", str(e))
        
    db.delete(inv)
    db.commit()
    return {"status": "success", "msg": "发票已删除"}

@router.post("/api/invoices/batch_delete")
def batch_delete_invoices(request: BatchDeleteRequest, db: Session = Depends(get_db)):
    invoices = db.query(InvoiceMain).filter(InvoiceMain.id.in_(request.ids)).all()
    if not invoices:
        return {"status": "success", "msg": "选中的发票已被删除或不存在"}
    
    for inv in invoices:
        try:
            if inv.file_path and os.path.exists(inv.file_path):
                os.remove(inv.file_path)
        except Exception as e:
            print("清理文件失败:", str(e))
        db.delete(inv)
        
    db.commit()
    return {"status": "success", "msg": f"成功删除 {len(invoices)} 条记录"}
