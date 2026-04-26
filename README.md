# 设备维修日志 LLM 摘要生成器

## 项目简介

设备维修日志 LLM 摘要生成器 — 输入嘈杂的设备维修工单文本，LLM 提取结构化字段（故障设备、故障模式、根本原因、维修措施、配件、预防建议），生成可直接发给科室的摘要报告。

## 功能特性

- **LLM 结构化提取**：从嘈杂的维修日志中自动提取关键字段
- **多格式报告**：支持 HTML 彩色报告和 CSV 批量导出
- **CLI 交互工具**：支持单条查询、批量处理、verbose 模式
- **Dry-run 模式**：无需 API Key 即可体验完整功能
- **Schema 校验**：确保提取结果符合预期格式
- **并发处理**：支持异步批量处理，提升吞吐量

## 支持的设备类型

- 监护仪（心电监护）
- 输液泵
- 呼吸机
- 透析机
- 手术无影灯
- 内窥镜系统
- 消毒供应室灭菌器
- 检验分析仪
- 影像设备（超声/DR）
- 电动病床

## 技术栈

- **Python**：LLM API 调用、数据处理、报告生成
- **Node.js/TypeScript**：CLI 交互工具
- **Pydantic**：Schema 校验
- **Jinja2**：HTML 模板生成

## 快速开始

```bash
# 1. 安装 Python 依赖
pip install -r requirements.txt

# 2. 安装 Node.js 依赖（可选，用于 TypeScript CLI）
npm install

# 3.（可选）配置 API Key
cp .env.example .env
# 编辑 .env 填入您的 OPENAI_API_KEY，不配置则自动使用 dry-run 模式
```

## 使用方式

### Python 直接运行

```bash
python -m src.main --input data/sample_maintenance_logs.json --format all
```

### Node.js CLI 运行

```bash
npm install
npm run build
node dist/index.js --input data/sample_maintenance_logs.json --format all
```

或使用 dev 模式：

```bash
npm run dev -- --input data/sample_maintenance_logs.json --format all
```

### Dry-run 模式

无需设置 OPENAI_API_KEY，使用预设 mock 数据运行：

```bash
python -m src.main --input data/sample_maintenance_logs.json --format all --dry-run
```

### 本地预览 HTML 报告（Node.js CLI）

```bash
node dist/index.js --serve --port 8080
```

## 参数说明

| 参数 | 说明 | 默认值 |
|------|------|--------|
| `--input` | 输入 JSON 文件路径 | `data/sample_maintenance_logs.json` |
| `--output-dir` | 输出目录 | `report_output/` |
| `--format` | 输出格式：html/csv/all | `all` |
| `--single` | 处理单条工单，传入 log_id | - |
| `--verbose` | 显示完整详情 | - |
| `--dry-run` | 使用 mock 数据运行 | - |
| `--serve` | 启动本地 HTTP 服务器预览 HTML 报告（Node.js CLI） | - |
| `--port` | HTTP 服务器端口 | `8080` |
| `--concurrency` | 并发请求数 | `3` |
| `--log-level` | 日志级别 | `INFO` |

## 输出说明

- **HTML 报告**：`report_output/report_YYYYMMDD_HHMMSS.html`
- **CSV 导出**：`report_output/report_YYYYMMDD_HHMMSS.csv`

## 示例输出

运行 dry-run 模式生成的示例报告已保存在 `data/example_output/` 目录：

- `report_20260421_022109.html` — HTML 彩色摘要报告（可在浏览器中直接打开）
- `report_20260421_022109.csv` — CSV 结构化数据（可用 Excel 直接打开）

可直接查看 `data/example_output/` 了解输出格式。

## API Key 配置

可选配置 OPENAI_API_KEY 环境变量：

```bash
# .env 文件
OPENAI_API_KEY=sk-your-key-here
```

不设置则自动进入 dry-run mock 模式。

## 故障排除 / FAQ

**Q1: OPENAI_API_KEY 无效或额度用尽**
- 解决方案：检查 API Key 是否正确，访问 https://platform.openai.com 查看额度
- 提示：额度用尽后可使用 `--dry-run` 模式继续使用 mock 数据运行

**Q2: ModuleNotFoundError: No module openai**
- 解决方案：运行 `pip install -r requirements.txt` 安装所有 Python 依赖
- 确认当前在项目根目录（equipment-maintenance-log-summarizer/）下执行

**Q3: HTML 报告打不开**
- 解决方案：使用现代浏览器（Chrome、Edge、Firefox）打开
- 避免使用老旧 IE 或某些第三方浏览器
- 报告为纯静态 HTML，无外部依赖，可离线查看

**Q4: dry-run 和真实调用有什么区别**
- dry-run：使用预设 mock 结果，不消耗 API 额度，适合测试流程、查看输出格式
- 真实调用：调用 OpenAI API 提取真实维修信息，结果更准确但消耗 API 额度

**Q5: Node.js CLI 提示 "Python 后端未找到"**
- 解决方案：确保 Python 3.8+ 已安装，且在 Python 环境中运行过 `pip install -r requirements.txt`
- 验证 Python 可用：`python --version`

**Q6: 并发处理时报错 "timeout"**
- 原因：LLM API 调用超时（默认 30 秒）
- 解决方案：减少 `--concurrency` 并发数（如设为 1），或检查网络连接
- 超时记录会保存到 `failed_logs.json`，可使用 `--resume` 参数继续

## License

MIT License

---

## 支持作者

如果您觉得这个项目对您有帮助，欢迎打赏支持！
Wechat:gdgdmp
![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| 币种 | 地址 |
|------|------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |