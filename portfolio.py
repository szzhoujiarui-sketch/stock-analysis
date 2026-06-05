# 模拟组合引擎
"""
本地模拟组合模块 — 支持创建多个组合、虚拟买卖、持仓盈亏、绩效分析。
不依赖外部平台，断开东方财富桥接也能独立运行。
"""

import json
import os
import time
from datetime import datetime, timedelta
from typing import Optional


class Portfolio:
    """单个模拟组合"""

    def __init__(self, name: str, initial_cash: float = 100000, portfolio_id: str = None):
        self.id = portfolio_id or f"pf_{int(time.time() * 1000)}"
        self.name = name
        self.created_at = datetime.now().isoformat()
        self.initial_cash = initial_cash
        self.cash = initial_cash
        self.holdings = {}       # {code: {"shares": N, "avg_cost": X}}
        self.trades = []         # [{time, code, action, price, shares, amount, fee}]
        self.total_fees = 0.0

    def buy(self, code: str, price: float, shares: int, fee_rate: float = 0.00025) -> dict:
        """买入股票，fee_rate: 佣金费率（默认万2.5）"""
        amount = round(price * shares, 2)
        fee = max(round(amount * fee_rate, 2), 5.0)  # 最低5元
        total_cost = amount + fee

        if total_cost > self.cash:
            return {"success": False, "error": f"资金不足。需要 ¥{total_cost:.2f}，可用 ¥{self.cash:.2f}"}

        self.cash = round(self.cash - total_cost, 2)
        self.total_fees = round(self.total_fees + fee, 2)

        if code in self.holdings:
            old = self.holdings[code]
            total_shares = old["shares"] + shares
            total_cost_old = old["avg_cost"] * old["shares"]
            total_cost_new = total_cost_old + amount
            self.holdings[code] = {
                "shares": total_shares,
                "avg_cost": round(total_cost_new / total_shares, 3)
            }
        else:
            self.holdings[code] = {"shares": shares, "avg_cost": round(price, 3)}

        self.trades.append({
            "time": datetime.now().isoformat(),
            "code": code,
            "action": "buy",
            "price": price,
            "shares": shares,
            "amount": amount,
            "fee": fee
        })

        return {"success": True, "cash_remaining": self.cash}

    def sell(self, code: str, price: float, shares: int = None, fee_rate: float = 0.00025) -> dict:
        """卖出股票，shares=None 则全卖"""
        if code not in self.holdings:
            return {"success": False, "error": f"未持有 {code}"}

        holding = self.holdings[code]
        sell_shares = shares if shares is not None else holding["shares"]

        if sell_shares > holding["shares"]:
            return {"success": False, "error": f"持仓不足。持有 {holding['shares']} 股，想卖 {sell_shares} 股"}

        amount = round(price * sell_shares, 2)
        fee = max(round(amount * fee_rate, 2), 5.0)
        tax = round(amount * 0.001, 2)  # 印花税千1（仅卖出）
        net_received = round(amount - fee - tax, 2)

        self.cash = round(self.cash + net_received, 2)
        self.total_fees = round(self.total_fees + fee + tax, 2)

        remaining = holding["shares"] - sell_shares
        if remaining == 0:
            del self.holdings[code]
        else:
            self.holdings[code]["shares"] = remaining

        self.trades.append({
            "time": datetime.now().isoformat(),
            "code": code,
            "action": "sell",
            "price": price,
            "shares": sell_shares,
            "amount": amount,
            "fee": fee + tax
        })

        return {"success": True, "cash_remaining": self.cash}

    def total_value(self, current_prices: dict) -> float:
        """计算当前总资产 = 现金 + 持仓市值"""
        market_value = 0.0
        for code, holding in self.holdings.items():
            price = current_prices.get(code)
            if price:
                market_value += price * holding["shares"]
        return round(self.cash + market_value, 2)

    def pnl(self, current_prices: dict) -> dict:
        """盈亏概览"""
        total_value = self.total_value(current_prices)
        pnl_amount = round(total_value - self.initial_cash, 2)
        pnl_pct = round((pnl_amount / self.initial_cash) * 100, 2) if self.initial_cash > 0 else 0

        positions = []
        for code, holding in self.holdings.items():
            price = current_prices.get(code)
            if price:
                cost_total = holding["avg_cost"] * holding["shares"]
                market_total = price * holding["shares"]
                pos_pnl = round(market_total - cost_total, 2)
                pos_pnl_pct = round((pos_pnl / cost_total) * 100, 2) if cost_total > 0 else 0
                positions.append({
                    "code": code,
                    "shares": holding["shares"],
                    "avg_cost": holding["avg_cost"],
                    "current_price": price,
                    "market_value": round(market_total, 2),
                    "pnl": pos_pnl,
                    "pnl_pct": pos_pnl_pct
                })

        return {
            "initial_cash": self.initial_cash,
            "cash": self.cash,
            "total_value": total_value,
            "pnl_amount": pnl_amount,
            "pnl_pct": pnl_pct,
            "total_fees": self.total_fees,
            "trade_count": len(self.trades),
            "positions": positions
        }

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "created_at": self.created_at,
            "initial_cash": self.initial_cash,
            "cash": self.cash,
            "holdings": self.holdings,
            "trades": self.trades,
            "total_fees": self.total_fees
        }

    @classmethod
    def from_dict(cls, data: dict):
        pf = cls(data["name"], data["initial_cash"], data["id"])
        pf.created_at = data["created_at"]
        pf.cash = data["cash"]
        pf.holdings = data["holdings"]
        pf.trades = data["trades"]
        pf.total_fees = data.get("total_fees", 0)
        return pf


class PortfolioManager:
    """管理多个模拟组合"""

    def __init__(self, data_dir: str = None):
        self.data_dir = data_dir or os.path.join(os.path.dirname(__file__), "portfolio_data")
        os.makedirs(self.data_dir, exist_ok=True)
        self.portfolios = {}  # {pf_id: Portfolio}
        self._load_all()

    def _path(self, pf_id: str) -> str:
        return os.path.join(self.data_dir, f"{pf_id}.json")

    def _load_all(self):
        if not os.path.isdir(self.data_dir):
            return
        for fname in os.listdir(self.data_dir):
            if fname.endswith(".json"):
                try:
                    with open(os.path.join(self.data_dir, fname), "r") as f:
                        data = json.load(f)
                    pf = Portfolio.from_dict(data)
                    self.portfolios[pf.id] = pf
                except Exception:
                    continue

    def _save(self, pf: Portfolio):
        with open(self._path(pf.id), "w") as f:
            json.dump(pf.to_dict(), f, ensure_ascii=False, indent=2)

    def create(self, name: str, initial_cash: float = 100000) -> Portfolio:
        pf = Portfolio(name, initial_cash)
        self.portfolios[pf.id] = pf
        self._save(pf)
        return pf

    def get(self, pf_id: str) -> Optional[Portfolio]:
        return self.portfolios.get(pf_id)

    def delete(self, pf_id: str):
        if pf_id in self.portfolios:
            del self.portfolios[pf_id]
            path = self._path(pf_id)
            if os.path.exists(path):
                os.remove(path)

    def list_all(self) -> list:
        return [{"id": pf.id, "name": pf.name, "cash": pf.cash,
                 "initial_cash": pf.initial_cash, "created_at": pf.created_at,
                 "holdings_count": len(pf.holdings), "trades_count": len(pf.trades)}
                for pf in self.portfolios.values()]

    def buy(self, pf_id: str, code: str, price: float, shares: int) -> dict:
        pf = self.get(pf_id)
        if not pf:
            return {"success": False, "error": "组合不存在"}
        result = pf.buy(code, price, shares)
        if result["success"]:
            self._save(pf)
        return result

    def sell(self, pf_id: str, code: str, price: float, shares: int = None) -> dict:
        pf = self.get(pf_id)
        if not pf:
            return {"success": False, "error": "组合不存在"}
        result = pf.sell(code, price, shares)
        if result["success"]:
            self._save(pf)
        return result

    def pnl(self, pf_id: str, current_prices: dict) -> dict:
        pf = self.get(pf_id)
        if not pf:
            return {"success": False, "error": "组合不存在"}
        return {"success": True, "data": pf.pnl(current_prices)}
