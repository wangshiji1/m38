# 专利分析系统 (Patent Analysis System)

基于大模型和向量数据库搭建的专利分析系统，支持批量导入专利PDF文档，抽取核心权利要求，比对多篇专利技术方案相似度，生成侵权风险报告。

## 系统架构

```
┌─────────────────────────────────────────────────────────┐
│                        前端界面                          │
│  专利上传 | 专利管理 | 侵权比对 | 智能检索 | 报告管理   │
└──────────────────────────┬──────────────────────────────┘
                           │
┌──────────────────────────▼──────────────────────────────┐
│                     FastAPI 后端服务                     │
├─────────────────────────────────────────────────────────┤
│  ┌────────────┐  ┌────────────┐  ┌─────────────────┐   │
│  │ PDF解析器  │  │ 权利要求   │  │   语义向量化    │   │
│  │            │  │   抽取器   │  │   Vectorizer    │   │
│  └────────────┘  └────────────┘  └─────────────────┘   │
│  ┌──────────────────────┐  ┌─────────────────────────┐  │
│  │   ChromaDB向量数据库  │  │   侵权比对分析器        │  │
│  │                      │  │   InfringementAnalyzer   │  │
│  └──────────────────────┘  └─────────────────────────┘  │
│  ┌───────────────────────────────────────────────────┐  │
│  │              报告生成器 ReportGenerator           │  │
│  └───────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

## 核心模块

### 1. 文本解析模块 (text_parser.py)
- 支持批量解析PDF专利文档
- 自动提取专利号、元数据
- 识别专利各章节（摘要、背景、技术方案、权利要求）

### 2. 权利要求抽取模块 (claim_extractor.py)
- 自动识别独立权利要求和从属权利要求
- 提取权利要求中的关键技术要素
- 识别核心权利要求
- 自动分类技术领域

### 3. 语义向量化模块 (vectorizer.py)
- 基于 Sentence-Transformers 生成语义向量
- 支持单文本和批量向量化
- 计算余弦相似度

### 4. 向量数据库模块 (vector_db.py)
- 基于 ChromaDB 的持久化向量存储
- 支持专利和权利要求的语义检索
- 支持元数据过滤

### 5. 侵权比对模块 (infringement_analyzer.py)
- 多专利相似度比对
- 权利要求级别的匹配分析
- 高/中/低风险等级评估
- 技术要素重叠分析

### 6. 报告生成模块 (report_generator.py)
- 支持 JSON、HTML、Markdown 格式
- 自动生成风险评估报告
- 可视化数据支持

## 快速开始

### 环境要求
- Python 3.8+
- Node.js 16+

### 启动方式

#### Windows
```bash
start.bat
```

#### Linux/Mac
```bash
chmod +x start.sh
./start.sh
```

### 手动启动

#### 1. 启动后端服务
```bash
cd backend
pip install -r requirements.txt
python main.py
```

#### 2. 启动前端服务
```bash
cd frontend
npm install
npm run dev
```

### 访问地址
- 前端界面: http://localhost:3000
- 后端API: http://localhost:8000
- API文档: http://localhost:8000/docs

## 功能特性

### 专利上传
- 支持批量上传PDF文档
- 自动解析和向量化
- 实时处理进度展示

### 专利管理
- 查看已入库专利列表
- 查看专利详情和权利要求
- 支持删除操作

### 侵权比对
- 选择目标专利进行比对
- 自定义对比专利范围
- 可视化相似度展示
- 风险等级评估
- 详细匹配分析

### 智能检索
- 基于语义的专利检索
- 基于语义的权利要求检索
- 相似度排序
- 关键词和自然语言查询

### 报告管理
- 生成侵权风险分析报告
- 支持多种格式导出
- 报告预览和下载

## API接口

### 专利管理
- `POST /api/upload` - 上传专利PDF
- `GET /api/patents` - 获取专利列表
- `GET /api/patents/{id}` - 获取专利详情
- `DELETE /api/patents/{id}` - 删除专利
- `GET /api/patents/{id}/claims` - 获取权利要求

### 分析功能
- `POST /api/analyze/infringement` - 侵权分析
- `POST /api/analyze/comparison` - 多专利比对
- `POST /api/search` - 语义检索

### 报告功能
- `POST /api/reports/infringement` - 生成侵权报告
- `POST /api/reports/comparison` - 生成比对报告
- `GET /api/reports` - 获取报告列表
- `GET /api/reports/download/{filename}` - 下载报告

## 技术栈

### 后端
- **FastAPI** - 高性能Web框架
- **ChromaDB** - 向量数据库
- **Sentence-Transformers** - 语义向量化
- **pdfplumber / pypdf** - PDF解析
- **scikit-learn** - 机器学习

### 前端
- **React 18** - UI框架
- **Ant Design** - 组件库
- **React Router** - 路由管理
- **Axios** - HTTP客户端
- **Recharts** - 数据可视化

## 配置说明

### 后端配置 (backend/.env)
```env
OPENAI_API_KEY=your_openai_api_key_here
OPENAI_BASE_URL=https://api.openai.com/v1
EMBEDDING_MODEL=all-MiniLM-L6-v2
CHROMA_DB_PATH=./chroma_db
MAX_PDF_SIZE=10485760
```

## 使用流程

1. **上传专利** - 在"专利上传"页面批量导入PDF文档
2. **查看专利** - 在"专利管理"页面查看已解析的专利详情
3. **侵权比对** - 选择目标专利进行侵权风险分析
4. **智能检索** - 使用关键词或技术描述搜索相关专利
5. **生成报告** - 根据分析结果生成侵权风险报告

## 项目结构

```
m38/
├── backend/
│   ├── main.py              # FastAPI主服务
│   ├── config.py            # 配置文件
│   ├── requirements.txt     # Python依赖
│   ├── modules/
│   │   ├── text_parser.py       # PDF文本解析
│   │   ├── claim_extractor.py   # 权利要求抽取
│   │   ├── vectorizer.py        # 语义向量化
│   │   ├── vector_db.py         # 向量数据库
│   │   ├── infringement_analyzer.py  # 侵权比对
│   │   └── report_generator.py      # 报告生成
│   ├── uploads/             # 上传文件临时目录
│   ├── outputs/             # 报告输出目录
│   └── chroma_db/           # 向量数据库
├── frontend/
│   ├── src/
│   │   ├── main.jsx         # 入口文件
│   │   ├── App.jsx          # 主应用
│   │   ├── index.css        # 样式
│   │   ├── services/
│   │   │   └── api.js       # API服务
│   │   └── pages/
│   │       ├── Dashboard.jsx    # 概览
│   │       ├── Upload.jsx       # 上传
│   │       ├── Patents.jsx      # 专利管理
│   │       ├── PatentDetail.jsx # 专利详情
│   │       ├── Comparison.jsx   # 侵权比对
│   │       ├── Search.jsx       # 智能检索
│   │       └── Reports.jsx      # 报告管理
│   ├── package.json
│   └── vite.config.js
├── start.bat              # Windows启动脚本
├── start.sh               # Linux/Mac启动脚本
└── README.md
```

## 注意事项

1. 首次启动会下载 Sentence-Transformers 模型，需要联网
2. 向量数据库默认存储在 `backend/chroma_db` 目录
3. PDF文件大小限制默认为10MB，可在配置中修改
4. 建议使用高质量的专利PDF文档以获得最佳解析效果
