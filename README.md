# Stock Analysis

一个基于 Python 的股票分析与模拟投资组合管理项目，包含实时行情获取、K 线数据处理、技术指标计算、趋势分析、Flask API 和前端展示页面。

本项目定位为股票数据处理和量化分析方向的技术示例，重点展示 Python 后端开发、第三方数据接口接入、指标计算、异常处理和 Web API 封装能力。项目仅用于技术研究和学习演示，不构成投资建议，也不承诺任何交易收益。

## 功能概览

### 股票数据与分析

- 支持股票代码格式归一化，自动识别常见 A 股代码格式。
- 支持新浪财经实时行情接口，东方财富作为备选数据源。
- 支持历史 K 线数据获取，用于后续技术指标计算。
- 支持 MA、EMA、MACD、RSI 等基础技术指标。
- 支持支撑位、阻力位、缺口和短期趋势分析。
- 提供命令行分析入口，可直接查看单只股票分析结果。

### 模拟投资组合

- 支持创建多个本地模拟组合。
- 支持买入、卖出、持仓、现金余额和交易记录管理。
- 支持组合市值、总盈亏、持仓盈亏和交易费用统计。
- 使用本地 JSON 文件持久化组合数据，便于离线演示和调试。

### Web 服务与前端

- 基于 Flask 提供 REST API。
- 前端页面由 `stock_frontend/` 提供，支持股票查询、K 线展示和模拟组合管理。
- API 可用于对接其他前端、自动化脚本或数据分析流程。

## 技术栈

- 后端：Python、Flask、Flask-CORS
- 数据处理：Python 标准库、数学计算逻辑
- 数据源：新浪财经、东方财富
- 前端：HTML、CSS、JavaScript
- 图表：ECharts
- 存储：本地 JSON 文件

## 项目结构

```text
stock-analysis/
├── portfolio.py          # 模拟投资组合管理
├── stock.py              # 股票行情、K 线和技术指标分析
├── stock_server.py       # Flask API 与静态前端服务
├── start_server.sh       # 服务启动脚本
├── stock_frontend/       # 前端页面与静态资源
│   ├── index.html
│   ├── css/
│   └── js/
├── README.en.md
├── README.md
└── LICENSE
```

## 快速开始

### 1. 安装依赖

```bash
pip install flask flask-cors requests
```

### 2. 启动 Web 服务

```bash
./start_server.sh
```

也可以直接运行：

```bash
python stock_server.py
```

默认访问地址：

```text
http://localhost:8080
```

如需指定端口：

```bash
python stock_server.py 5000
```

### 3. 命令行分析股票

```bash
python stock.py 600000
```

## API 接口

### 股票接口

| 接口 | 方法 | 说明 |
| --- | --- | --- |
| `/api/stock/<code>` | GET | 获取股票技术分析结果 |
| `/api/stock/<code>/quote` | GET | 获取实时行情 |
| `/api/search?q=<keyword>` | GET | 搜索股票代码或名称 |

### 模拟组合接口

| 接口 | 方法 | 说明 |
| --- | --- | --- |
| `/api/portfolios` | GET | 获取组合列表 |
| `/api/portfolios` | POST | 创建新组合 |
| `/api/portfolios/<pf_id>` | GET | 获取组合详情和盈亏数据 |
| `/api/portfolios/<pf_id>` | DELETE | 删除组合 |
| `/api/portfolios/<pf_id>/buy` | POST | 模拟买入 |
| `/api/portfolios/<pf_id>/sell` | POST | 模拟卖出 |
| `/api/portfolios/<pf_id>/trades` | GET | 获取交易记录 |

## Python 使用示例

### 获取实时行情

```python
from stock import StockFetcher

fetcher = StockFetcher()
quote = fetcher.fetch("600000")
print(quote)
```

### 获取完整分析结果

```python
from stock import analyze_stock

result = analyze_stock("600000", days=60)
print(result["tech_analysis"])
```

### 管理模拟组合

```python
from portfolio import PortfolioManager

manager = PortfolioManager()
portfolio = manager.create("demo", initial_cash=100000)

manager.buy(portfolio.id, "600000", price=10.5, shares=1000)
manager.sell(portfolio.id, "600000", price=11.0, shares=500)

pnl = manager.pnl(portfolio.id, current_prices={"600000": 11.2})
print(pnl)
```

## 可展示的工程能力

这个项目适合作为 Python 数据处理和量化程序维护方向的作品集，能体现以下能力：

- 接入第三方行情数据源，并处理接口失败、空数据和格式差异。
- 将股票分析逻辑封装为可复用的 Python 模块。
- 使用 Flask 将数据分析能力封装为 REST API。
- 处理模拟交易中的资金、持仓、手续费和盈亏计算。
- 将后端 API 与前端图表页面组合成可运行的完整 demo。

## 注意事项

- 数据接口依赖第三方公开服务，返回格式和可用性可能随时间变化。
- 项目中的趋势分析和指标计算仅用于技术演示。
- 本项目不提供投资建议，不承诺任何收益结果。

## License

MIT License
