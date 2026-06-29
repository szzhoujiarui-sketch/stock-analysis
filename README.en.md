# Stock Analysis

A comprehensive stock analysis and portfolio management system with real-time quote fetching, technical analysis, and portfolio tracking capabilities.

## Features

### Backend Features (stock_server.py)
- **RESTful API**: Web server based on Flask
- **Stock Data Interface**: Real-time quote retrieval and technical analysis
- **Portfolio Management**: Full buy/sell transaction handling and P&L calculation

### Core Modules

#### portfolio.py - Portfolio Management
- **Portfolio Class**:
  - Buy/sell stocks
  - Calculate total market value and profit/loss
  - Serialization and deserialization
- **PortfolioManager Class**:
  - Create, retrieve, and delete portfolios
  - Execute trading operations
  - Persistent storage

#### stock.py - Stock Data and Analysis
- **StockFetcher**: Stock quote retrieval
  - Supports Sina Finance API
  - Supports East Money API
  - Automatic stock code format recognition
  
- **KLineFetcher**: K-line data retrieval
  - Fetch historical K-line data
  - Supports customizable number of days
  
- **TechAnalyzer**: Technical analysis tools
  - Moving Average (MA)
  - Exponential Moving Average (EMA)
  - MACD indicator
  - RSI (Relative Strength Index)
  - Support/resistance level analysis
  - Gap analysis
  - Trend analysis

### Frontend Features (stock_frontend/)
- Modern web interface
- Real-time stock quote display
- K-line and indicator charts
- Portfolio management interface
- Transaction history

## Installation Dependencies

```bash
pip install flask pandas numpy requests
```

## Start the Service

```bash
# Method 1: Use startup script
./start_server.sh

# Method 2: Run directly
python stock_server.py
```

After starting the service, access it at: `http://localhost:5000`

## API Endpoints

### Stock Endpoints
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/stock/<code>` | GET | Fetch technical analysis for a stock |
| `/api/stock/<code>/quote` | GET | Fetch real-time quote data |
| `/api/search` | GET | Search for stocks |

### Portfolio Endpoints
| Endpoint | Method | Description |
|----------|--------|-------------|
| `/api/portfolios` | GET | List all portfolios |
| `/api/portfolios` | POST | Create a new portfolio |
| `/api/portfolios/<pf_id>` | GET | Retrieve portfolio details |
| `/api/portfolios/<pf_id>` | DELETE | Delete a portfolio |
| `/api/portfolios/<pf_id>/buy` | POST | Buy stocks |
| `/api/portfolios/<pf_id>/sell` | POST | Sell stocks |
| `/api/portfolios/<pf_id>/trades` | GET | Retrieve trade history |

## Usage Examples

### Python Usage

```python
from stock import StockFetcher, TechAnalyzer

# Fetch stock data
fetcher = StockFetcher()
quote = fetcher.fetch('600000')  # Shanghai Pudong Development Bank

# Technical analysis
klines = fetcher.fetch_kline('600000', days=60)
analyzer = TechAnalyzer(klines)

ma5 = analyzer.ma(5)
rsi = analyzer.rsi(14)
macd = analyzer.macd()
```

### Portfolio Management

```python
from portfolio import Portfolio, PortfolioManager

pm = PortfolioManager()

# Create a portfolio
pf = pm.create('My Portfolio', initial_cash=100000)

# Buy stocks
pm.buy('pf_id', '600000', price=10.5, shares=1000)

# Check profit/loss
pnl = pm.pnl('pf_id', current_prices={'600000': 11.0})
```

## Project Structure

```
stock-analysis/
├── portfolio.py          # Portfolio management module
├── stock.py             # Stock data and analysis module
├── stock_server.py     # Flask web server
├── start_server.sh    # Startup script
├── LICENSE            # License
└── stock_frontend/    # Frontend assets
    ├── index.html
    ├── css/styles.css
    └── js/
        ├── api.js
        ├── app.js
        ├── charts.js
        ├── portfolio.js
        └── stock.js
```

## Technology Stack

- **Backend**: Python, Flask
- **Frontend**: HTML5, CSS3, JavaScript
- **Charts**: ECharts (for K-line visualization)
- **Data Sources**: Sina Finance, East Money

## License

MIT License