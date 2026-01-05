# WeChat Article Crawler (CSV + TXT)

一个基于 **uv Python** 的微信公众号文章爬取工具  
👉 输入文章链接 → 自动渲染页面 → 同时生成 **CSV（结构化）** 和 **TXT（可阅读）** 两份文件

---

## ✨ 功能特性

- ✅ 支持 `mp.weixin.qq.com` 文章（Playwright 渲染，稳定）
- ✅ 自动提取：
  - 标题 / 作者 / 发布时间 / 原文链接
  - 段落、标题、引用、列表、图片
- ✅ 输出两种格式：
  - **CSV**：适合数据处理 / 二次分析
  - **TXT**：按原文结构聚合，方便直接阅读
- ✅ 使用 **uv** 管理 Python 依赖（快速、干净、可复现）

---

## 📦 项目结构

```text
.
├── wechat_to_csv_and_txt.py   # 主程序（一键生成 CSV + TXT）
├── README.md
├── .gitignore
└── pyproject.toml             # uv / Python 依赖配置
```

## 🔧 环境要求

- 操作系统：Windows / macOS / Linux
- Python：**3.9+**（推荐 3.10 / 3.11）
- 包管理器：**uv**
- 网络：可正常访问 `mp.weixin.qq.com`

---

## 🚀 安装步骤（基于 uv）

### 1️⃣ 安装 uv

#### macOS / Linux
```bash
curl -LsSf https://astral.sh/uv/install.sh | sh
```

#### Windows（PowerShell）
```bash
powershell -c "irm https://astral.sh/uv/install.ps1 | iex"
```

### 2️⃣ 克隆项目
```bash
git clone https://github.com/yourname/wechat-article-crawler.git
cd wechat-article-crawler
```

### 3️⃣ 创建并激活 uv 虚拟环境
```bash
uv venv
```

#### Windows
```bash
.venv\Scripts\activate
```

#### macOS / Linux
```bash
source .venv/bin/activate
```

### 4️⃣ 安装 Python 依赖（通过 uv）\
```bash
uv pip install playwright beautifulsoup4 lxml pandas
```

### 5️⃣ 安装 Playwright 浏览器内核（必须）
```bash
uv run python -m playwright install chromium
```

### ▶️ 使用方法
#### 方法一：修改脚本内的 URL（最简单）

在 wechat_to_csv_and_txt.py 中修改：
```bash
URL = "https://mp.weixin.qq.com/s/xxxxxxxx"
OUT_BASENAME = "wechat_article"
```

运行：
```bash
uv python wechat_to_csv_and_txt.py
```

生成文件：
```bash
wechat_article.csv
wechat_article.txt
```

#### 方法二：命令行传参（推荐）
```bash
uv run python wechat_to_csv_and_txt.py \
  "https://mp.weixin.qq.com/s/xxxxxxxx" \
  "my_article"
```

生成文件：
```bash
my_article.csv
my_article.txt
```


---

### 📜 License & Disclaimer

本项目仅用于 学习 / 研究 / 个人使用

请遵守微信公众号平台相关使用规范

请勿用于任何违反平台条款或法律法规的用途


