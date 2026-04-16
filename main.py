import os
# 关键：禁用 PaddleX 在启动时的联网检查，显著提升初始化速度
os.environ["PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK"] = "True"
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from database.db import engine, Base
from api.routes import router

# 自动创建表结构
Base.metadata.create_all(bind=engine)

app = FastAPI(title="轻量级发票识别系统(MVP)")

# 允许跨域（适用于开发阶段）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载业务路由
app.include_router(router)

# 挂载静态资源：映射uploads目录用来给前端渲染发票预览图
os.makedirs("uploads", exist_ok=True)
app.mount("/uploads", StaticFiles(directory="uploads"), name="uploads")

# 挂载静态资源：渲染单页应用程序HTML UI
os.makedirs("frontend", exist_ok=True)
app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")

if __name__ == "__main__":
    import uvicorn
    # 本地启动服务器 默认访问 http://127.0.0.1:8000 即可进入主页
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
