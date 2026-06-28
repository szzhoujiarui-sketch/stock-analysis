Based on the provided code map, I have enough information to create a comprehensive README for this stock analysis project. Let me compose it:

# Stock Analysis

A comprehensive stock analysis and portfolio management system with real-time quote fetching, technical analysis, and portfolio tracking capabilities.

## 功能特性

### 后端功能 (stock_server.py)
- **RESTful API**: 基于 Flask 的 Web 服务器
- **股票数据接口**: 实时行情获取、技术分析
- **投资组合管理**: 完整的买卖交易、盈亏计算

### 核心模块

#### portfolio.py - 投资组合管理
- **Portfolio 类**: 
  - 买入/卖出股票
  - 计算总市值和盈亏
  - 序列化和反序列化
- **PortfolioManager 类**:
  - 创建、获取、删除投资组合
  - 执行交易操作
  - 持久化存储

#### stock.py - 股票数据与分析
- **StockFetcher**: 股票行情获取
  - 支持新浪财经 API
  - 支持东方财富 API
  - 自动识别股票代码格式
  
- **KLineFetcher**: K线数据获取
  - 获取历史K线数据
  - 支持自定义天数
  
- **TechAnalyzer**: 技术分析工具
  - 移动平均线 (MA)
  - 指数移动平均线 (EMA)
  - MACD 指标
  - RSI 相对强弱指标
  - 支撑位/阻力位分析
  - 缺口分析
  - 趋势分析

### 前端功能 (stock_frontend/)
- 现代化 Web 界面
- 实时股票行情展示
- K线图和指标图表
- 投资组合管理界面
- 交易操作记录

## 安装依赖

```bash
pip install flask pandas numpy requests
```

## 启动服务

```bash
# 方式1: 使用启动脚本
./start_server.sh

# 方式2: 直接运行
python stock_server.py
```

服务启动后访问: `http://localhost:5000`

## API 接口

### 股票接口
| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/stock/<code>` | GET | 获取股票技术分析 |
| `/api/stock/<code>/quote` | GET | 获取实时行情 |
| `/api/search` | GET | 搜索股票 |

### 投资组合接口
| 接口 | 方法 | 说明 |
|------|------|------|
| `/api/portfolios` | GET | 列出所有投资组合 |
| `/api/portfolios` | POST | 创建投资组合 |
| `/api/portfolios/<pf_id>` | GET | 获取投资组合详情 |
| `/api/portfolios/<pf_id>` | DELETE | 删除投资组合 |
| `/api/portfolios/<pf_id>/buy` | POST | 买入股票 |
| `/api/portfolios/<pf_id>/sell` | POST | 卖出股票 |
| `/api/portfolios/<pf_id>/trades` | GET | 获取交易记录 |

## 使用示例

### Python 调用

```python
from stock import StockFetcher, TechAnalyzer

# 获取股票数据
fetcher = StockFetcher()
quote = fetcher.fetch('600000')  # 浦发银行

# 技术分析
klines = fetcher.fetch_kline('600000', days=60)
analyzer = TechAnalyzer(klines)

ma5 = analyzer.ma(5)
rsi = analyzer.rsi(14)
macd = analyzer.macd()
```

### 投资组合管理

```python
from portfolio import Portfolio, PortfolioManager

pm = PortfolioManager()

# 创建投资组合
pf = pm.create('我的组合', initial_cash=100000)

# 买入股票
pm.buy('pf_id', '600000', price=10.5, shares=1000)

# 查看盈亏
pnl = pm.pnl('pf_id', current_prices={'600000': 11.0})
```

## 项目结构

```
stock-analysis/
├── portfolio.py          # 投资组合管理模块
├── stock.py             # 股票数据与分析模块
├── stock_server.py     # Flask Web 服务器
├── start_server.sh    # 启动脚本
├── LICENSE            # 许可证
└── stock_frontend/    # 前端资源
    ├── index.html
    ├── css/styles.css
    └── js/
        ├── api.js
        ├── app.js
        ├── charts.js
        ├── portfolio.js
        └── stock.js
```

## 技术栈

- **后端**: Python, Flask
- **前端**: HTML5, CSS3, JavaScript
- **图表**: ECharts (K线图绘制)
- **数据源**: 新浪财经、东方财富

## License

MIT License