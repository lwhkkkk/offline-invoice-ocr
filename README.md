<div align="center">

# 🧾 轻量级本地离线发票识别系统 (Offline Invoice OCR)

基于 Python + FastAPI + PaddleOCR + SQLite 构建的纯离线发票识别系统。支持对增值税发票（含最新数电票）的自动化解析、大批量入库、历史查询及 Excel 导出。

[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-green.svg)](https://fastapi.tiangolo.com)
[![PaddleOCR](https://img.shields.io/badge/PaddleOCR-Latest-red.svg)](https://github.com/PaddlePaddle/PaddleOCR)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

</div>

---

## 🌟 核心特性 (Features)

*   🔒 **纯离线运行**: 数据不出本地，彻底保护企业隐私，无需连接任何外部 API。
*   ⚡ **高性能识别**: 深度集成 PaddleOCR，并已支持 Intel MKLDNN 硬件加速，13 代及以上 CPU 单张识别仅需 **1~2 秒**。
*   🧠 **智能字段提取**: 基于定制 Parser 自动提取**发票号码、开票日期、购销双方名称、项目名称、总金额、备注**及**开票人**信息。
*   🗂️ **多格式兼容**: 原生支持图片与 PDF 格式发票。上传 PDF 会自动转为高分辨率图像进行高精度识别。
*   🛠️ **便捷的业务流**:
    *   **单张质检**: 支持手动上传单张发票，在前端页面实时查看 OCR 结果并可二次确认录入。
    *   **静默批处理**: 支持多张发票/PDF同时拖拽上传，后台自动排队执行解析入库。
*   📊 **数据导出**: 一键过滤、勾选发票数据，以 Excel (`.xlsx`) 格式无缝导出。



---

## 🚀 快速开始 (Quick Start)

### 1. 环境准备 (推荐使用 Conda)
请确保您的系统安装了 Python 3.8 或 3.9 版本。
```bash
# 创建并激活虚拟环境
conda create -n fapiao_ocr python=3.9
conda activate fapiao_ocr
```

### 2. 一键安装依赖
在项目根目录下，您可以直接双击运行 `setup_env.bat`，或在命令行执行：
```bash
pip install -r requirements.txt
```

> **🔔 重要提示🔔**：
> 首次安装后启动时，系统会自动下载百度 PaddleOCR 的 AI 模型文件 (约 100MB+)，请确保此时有网络连接。模型下载完成后，即可**永久断网运行**。

### 3. 如何启动
有两种方式可以启动项目：

**方式一：脚本启动 (Windows 推荐)**
双击项目根目录下的 `run_app.bat` 即可一键启动后端服务。

**方式二：终端启动**
```bash
# 运行 FastAPI 服务器
python main.py
```

### 4. 访问系统
服务启动后，本地服务器默认运行在 HTTP 8000 端口。
请在浏览器直接输入地址访问：👉 [http://127.0.0.1:8000](http://127.0.0.1:8000)

---

## 📂 项目结构 (Project Structure)

```text
├── api/                # 后端路由接口 (上传、批量上传、导出、删除等)
├── database/           # SQLite 数据库模型配置定义 (data.db 存储于此)
├── frontend/           # 网页前端 UI 代码 (HTML/CSS/JS 单页应用)
├── ocr/                # OCR 识别引擎封装与 PDF 转图工具
├── parsers/            # 核心业务逻辑：结构化信息抽取 (包含项目名称、备注等解析清洗)
├── uploads/            # (运行时自动维护) 发票原图及 PDF 缓存目录
├── main.py             # FastAPI 项目入口程序
├── requirements.txt    # 核心依赖清单
├── setup_env.bat       # 环境配置脚本
└── run_app.bat         # 快捷启动脚本
```

---

## ⚙️ 核心技术栈 (Tech Stack)

*   **后端**: [FastAPI](https://fastapi.tiangolo.com/), Python 3
*   **前端**: Vanilla JS, HTML5, CSS3 
*   **AI/OCR 模型**: [PaddleOCR (PP-OCRv4)](https://github.com/PaddlePaddle/PaddleOCR)
*   **数据库**: [SQLite](https://www.sqlite.org/index.html) + [SQLAlchemy](https://www.sqlalchemy.org/) ORM
*   **其他核心库**: `openpyxl` (Excel 导出), `uvicorn` (ASGI 服务器)

---

## 🏎️ 性能与优化建议
- 默认环境在配合 **13 代 i7 测试下，识别速度约为 1-2秒/张**。
- **显卡加速**：如果您的电脑配有 NVIDIA 显卡，可以手动修改依赖，安装带有 CUDA 支持的 `paddlepaddle-gpu` 包，从而获得更快的**毫秒级**识别响应。
- **日志排查**：程序会在根目录生成并更新 `ocr_result_log.txt`。对于版式特殊、识别失败的罕见发票，可查阅该文件获取 OCR 原始识别块坐标及置信度信息。

---

## 🤝 参与贡献 (Contributing)
欢迎提交 Pull Requests 或发布 Issues 讨论改进计划。
如果您觉得此项目有帮助，请给个 ⭐️ Star！

## 📄 许可证 (License)
本项目基于 [MIT License](LICENSE) 协议开源。
