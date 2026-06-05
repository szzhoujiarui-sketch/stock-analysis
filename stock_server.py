#!/usr/bin/env python3
"""
股票分析 + 模拟组合 Web 服务器 (Flask + SPA)
提供 REST API + 静态 SPA 前端
启动: python stock_server.py [端口]
访问: http://localhost:8080
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import requests
from flask import Flask, jsonify, request, send_from_directory
from flask_cors import CORS
from stock import analyze_stock, StockFetcher
from portfolio import PortfolioManager

app = Flask(__name__, static_folder="stock_frontend")
CORS(app)

# 端口
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8080

# 组合管理器
pf_manager = PortfolioManager()

# 股票数据获取器
fetcher = StockFetcher()


# ==================== API: 股票分析 ====================

@app.route("/api/stock/<code>")
def api_stock_analysis(code):
    """股票技术分析"""
    raw = analyze_stock(code)
    if raw is None:
        return jsonify({"success": False, "error": "无法获取股票数据"})

    # 转换数据格式供前端使用
    transformed = {}
    tech = raw.get("tech_analysis", {})
    pred = raw.get("prediction", {})
    klines = raw.get("klines", [])

    # 技术指标扁平化
    if tech:
        macd = tech.get("macd", {}) or {}
        sr = tech.get("support_resistance", {}) or {}
        trend = tech.get("trend", {}) or {}
        gaps = tech.get("gaps", []) or []
        closes = [k[2] for k in klines if len(k) > 2] if klines else []
        ma5 = sum(closes[-5:]) / 5 if len(closes) >= 5 else None
        ma10 = sum(closes[-10:]) / 10 if len(closes) >= 10 else None
        ma20 = sum(closes[-20:]) / 20 if len(closes) >= 20 else None

        transformed["tech"] = {
            "ma5": ma5,
            "ma10": ma10,
            "ma20": ma20,
            "macd_dif": macd.get("dif"),
            "macd_dea": macd.get("dea"),
            "macd_hist": macd.get("histogram"),
            "rsi": tech.get("rsi"),
            "support": sr.get("support"),
            "resistance": sr.get("resistance"),
            "gap_info": "; ".join([
                f"{g.get('type','')} {g.get('gap_size',0)}%{'（已回补）' if g.get('filled') else ''}"
                for g in (gaps or [])
            ]) if gaps else "无缺口",
            "trend": trend.get("short_trend") if isinstance(trend, dict) else "--"
        }

    # 预测数据
    if pred:
        direction_map = {"看涨": "涨", "看跌": "跌", "横盘震荡": "震荡"}
        transformed["predict"] = {
            "direction": direction_map.get(
                pred.get("forecast", "").split("：")[-1].split("（")[0].strip().rstrip("→↑↓ "),
                "--"
            ),
            "change_pct": pred.get("score"),
            "confidence": pred.get("probability", 0) / 100 if pred.get("probability") else None,
            "reason": "；".join(pred.get("reasons", [])) + (f"。建议：{pred['suggestion']}" if pred.get("suggestion") else "")
        }

    # K线数据
    if klines:
        transformed["kline"] = [
            {"date": k[0], "open": k[1], "close": k[2],
             "high": k[3], "low": k[4], "volume": k[5]}
            for k in klines[-30:]
        ]

    return jsonify({"success": True, "data": transformed})


@app.route("/api/stock/<code>/quote")
def api_stock_quote(code):
    """实时行情"""
    try:
        quote = fetcher.fetch(code)
        if quote and "error" not in quote:
            return jsonify({"success": True, "data": quote})
    except Exception:
        pass
    return jsonify({"success": False, "error": "获取行情失败"})


# ==================== API: 股票搜索 ====================

@app.route("/api/search")
def api_search():
    """股票代码/名称模糊搜索"""
    q = request.args.get("q", "").strip()
    if len(q) < 1:
        return jsonify({"success": True, "data": []})

    try:
        url = "https://searchadapter.eastmoney.com/api/suggest/get"
        params = {
            "input": q,
            "type": 14,
            "token": "D43BF722C8E33BDC906FB84D85E326E8",
            "count": 10,
        }
        r = requests.get(url, params=params, timeout=5)
        r.encoding = "utf-8"
        body = r.json()
        results = body.get("QuotationCodeTable", {}).get("Data", []) or []
        items = [{"code": item["Code"], "name": item["Name"]} for item in results if item.get("Code") and item.get("Name")]
        return jsonify({"success": True, "data": items})
    except Exception:
        return jsonify({"success": True, "data": []})


# ==================== API: 模拟组合 ====================

@app.route("/api/portfolios", methods=["GET"])
def api_list_portfolios():
    """列出所有组合"""
    return jsonify({"success": True, "data": pf_manager.list_all()})


@app.route("/api/portfolios", methods=["POST"])
def api_create_portfolio():
    """创建新组合"""
    data = request.get_json()
    name = data.get("name", "未命名组合")
    cash = float(data.get("initial_cash", 100000))
    pf = pf_manager.create(name, cash)
    return jsonify({"success": True, "data": {"id": pf.id, "name": pf.name}})


@app.route("/api/portfolios/<pf_id>", methods=["GET"])
def api_get_portfolio(pf_id):
    """组合详情 + 最新市值"""
    pf = pf_manager.get(pf_id)
    if not pf:
        return jsonify({"success": False, "error": "组合不存在"}), 404

    # 获取持仓股票的最新价
    prices = {}
    for code in pf.holdings:
        try:
            # 尝试获取实时行情，失败则跳过
            sina_code, _ = fetcher.normalize_code(code)
            data = fetcher.fetch_sina(sina_code)
            if data:
                prices[code] = data["current"]
        except Exception:
            pass

    pnl_data = pf.pnl(prices)
    return jsonify({
        "success": True,
        "data": {
            "portfolio": pf.to_dict(),
            "pnl": pnl_data
        }
    })


@app.route("/api/portfolios/<pf_id>", methods=["DELETE"])
def api_delete_portfolio(pf_id):
    """删除组合"""
    pf_manager.delete(pf_id)
    return jsonify({"success": True})


@app.route("/api/portfolios/<pf_id>/buy", methods=["POST"])
def api_buy(pf_id):
    """买入"""
    data = request.get_json()
    code = data.get("code")
    price = float(data.get("price", 0))
    shares = int(data.get("shares", 0))

    if not code or price <= 0 or shares <= 0:
        return jsonify({"success": False, "error": "参数错误：需要 code、price、shares"})

    result = pf_manager.buy(pf_id, code, price, shares)
    return jsonify(result)


@app.route("/api/portfolios/<pf_id>/sell", methods=["POST"])
def api_sell(pf_id):
    """卖出"""
    data = request.get_json()
    code = data.get("code")
    price = float(data.get("price", 0))
    shares = data.get("shares")

    if not code or price <= 0:
        return jsonify({"success": False, "error": "参数错误：需要 code、price"})

    shares = int(shares) if shares is not None else None
    result = pf_manager.sell(pf_id, code, price, shares)
    return jsonify(result)


@app.route("/api/portfolios/<pf_id>/trades")
def api_get_trades(pf_id):
    """交易记录"""
    pf = pf_manager.get(pf_id)
    if not pf:
        return jsonify({"success": False, "error": "组合不存在"}), 404
    return jsonify({"success": True, "data": pf.trades})


# ==================== 前端静态文件 ====================

@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


@app.route("/<path:path>")
def static_files(path):
    return send_from_directory(app.static_folder, path)


# ==================== 启动 ====================

if __name__ == "__main__":
    print(f"\n  股票分析 + 模拟组合系统")
    print(f"  ─────────────────────────")
    print(f"  启动地址: http://localhost:{PORT}")
    print(f"  退出: Ctrl+C\n")
    app.run(host="0.0.0.0", port=PORT, debug=False)
