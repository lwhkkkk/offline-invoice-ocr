import uuid
import datetime
from sqlalchemy import Column, String, Float, Integer, ForeignKey, Text, DateTime
from sqlalchemy.orm import relationship
from .db import Base

class InvoiceMain(Base):
    __tablename__ = "invoice_main"

    id = Column(String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    file_path = Column(String(500), nullable=True) # 发票文件本地路径
    invoice_type = Column(String(100), nullable=True) # 发票类型
    invoice_no = Column(String(100), index=True, nullable=True) # 发票号码
    date = Column(String(50), nullable=True) # 开票日期
    
    buyer_name = Column(String(200), nullable=True) # 购买方名称
    seller_name = Column(String(200), nullable=True) # 销售方名称
    
    project_name = Column(String(500), nullable=True) # 项目名称
    total_amount = Column(Float, nullable=True) # 价税合计金额
    
    remark = Column(Text, nullable=True) # 备注
    issuer = Column(String(100), nullable=True) # 开票人
    
    status = Column(String(50), default="draft") # draft: 待核对; confirmed: 已确认入库
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    items = relationship("InvoiceItem", back_populates="invoice")

class InvoiceItem(Base):
    __tablename__ = "invoice_items"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(String(36), ForeignKey("invoice_main.id"))
    
    item_name = Column(String(200), nullable=True) # 项目名称
    spec = Column(String(200), nullable=True) # 规格型号
    unit = Column(String(50), nullable=True) # 单位
    qty = Column(Float, nullable=True) # 数量
    price = Column(Float, nullable=True) # 单价
    amount = Column(Float, nullable=True) # 金额
    tax_rate = Column(String(50), nullable=True) # 税率
    tax = Column(Float, nullable=True) # 税额
    
    invoice = relationship("InvoiceMain", back_populates="items")
