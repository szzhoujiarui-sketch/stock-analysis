#!/usr/bin/env python3
"""
股票个股分析工具
功能：实时行情获取、技术指标计算（MA/MACD/RSI）、
      支撑位压力位识别、缺口分析、走势预测
数据源：新浪财经（主）、东方财富（备）
依赖：requests（纯 Python，无需编译）
"""

import argparse
import json
import math
import re
import sys
from datetime import datetime, timedelta
from typing import Optional

try:
    import requests
except ImportError:
    print("请先安装 requests: pip install requests")
    sys.exit(1)


# ==================== 数据获取 ====================

class StockFetcher:
    """多数据源股票数据获取，自动切换"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36",
            "Referer": "https://finance.sina.com.cn",
        })

    def normalize_code(self, code: str) -> tuple:
        """统一股票代码格式，返回 (sina_code, display_code)"""
        code = code.strip().upper()
        # 移除常见后缀
        code_clean = re.sub(r'\.(SZ|SH|HK)$', '', code)

        # 判断市场
        if code_clean.startswith(('6', '9')):  # 上海
            sina_code = f"sh{code_clean}"
        elif code_clean.startswith(('0', '2', '3')):  # 深圳（含深B 200xxx）
            sina_code = f"sz{code_clean}"
        elif code.startswith(('SH', 'SH')):  # 已带前缀
            sina_code = code.lower()
        elif 'HK' in code or code.endswith('HK'):
            hk_code = re.sub(r'\.?HK$', '', code_clean)
            sina_code = f"hk{hk_code}"
        else:  # 美股或未知
            sina_code = code_clean

        return sina_code, code_clean

    def fetch_sina(self, sina_code: str) -> Optional[dict]:
        """从新浪财经获取实时行情"""
        url = f"https://hq.sinajs.cn/list={sina_code}"
        try:
            r = self.session.get(url, timeout=10)
            r.encoding = "gbk"
            text = r.text.strip()
            if not text or 'hq_str' not in text:
                return None

            # 解析新浪返回格式
            match = re.search(r'hq_str_\w+="(.*?)"', text)
            if not match:
                return None

            parts = match.group(1).split(",")
            if len(parts) < 32:
                return None

            name = parts[0]
            open_price = float(parts[1]) if parts[1] else 0
            close_price = float(parts[2]) if parts[2] else 0  # 昨收
            current_price = float(parts[3]) if parts[3] else 0
            high_price = float(parts[4]) if parts[4] else 0
            low_price = float(parts[5]) if parts[5] else 0
            volume = int(parts[8]) if parts[8] else 0  # 手
            amount = float(parts[9]) if parts[9] else 0  # 成交额

            change = current_price - close_price
            change_pct = (change / close_price * 100) if close_price else 0

            return {
                "source": "新浪财经",
                "name": name,
                "code": sina_code,
                "current": current_price,
                "open": open_price,
                "high": high_price,
                "low": low_price,
                "close": close_price,
                "volume": volume,
                "amount": amount,
                "change": round(change, 2),
                "change_pct": round(change_pct, 2),
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        except Exception as e:
            return None

    def fetch_eastmoney(self, code: str) -> Optional[dict]:
        """从东方财富获取实时行情（备选）"""
        # 东方财富使用 secid 格式
        if code.startswith(('6', '9')):
            secid = f"1.{code}"
        else:
            secid = f"0.{code}"

        url = f"https://push2.eastmoney.com/api/qt/stock/get"
        params = {
            "secid": secid,
            "fields": "f43,f44,f45,f46,f47,f48,f50,f57,f58,f170,f171",
            "invt": 2,
            "fltt": 2,
        }
        try:
            r = self.session.get(url, params=params, timeout=10)
            data = r.json()
            if not data.get("data"):
                return None
            d = data["data"]
            return {
                "source": "东方财富",
                "name": d.get("f58", ""),
                "code": code,
                "current": d.get("f43", 0),
                "open": d.get("f46", 0),
                "high": d.get("f44", 0),
                "low": d.get("f45", 0),
                "close": d.get("f60", d.get("f43", 0)),
                "volume": d.get("f47", 0),
                "amount": d.get("f48", 0),
                "change": d.get("f170", 0),
                "change_pct": d.get("f170", 0),
                "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            }
        except Exception:
            return None

    def fetch(self, code: str) -> dict:
        """多数据源自动切换获取行情"""
        sina_code, display_code = self.normalize_code(code)

        # 主数据源：新浪
        result = self.fetch_sina(sina_code)
        if result:
            return result

        # 备选：东方财富
        result = self.fetch_eastmoney(display_code)
        if result:
            return result

        return {"error": f"所有数据源均无法获取股票 {code} 的数据", "code": code}


# ==================== K 线数据获取 ====================

class KLineFetcher:
    """获取历史 K 线数据"""

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0",
            "Referer": "https://finance.sina.com.cn",
        })

    def fetch_sina_kline(self, code: str, days: int = 60) -> list:
        """
        从新浪财经获取日 K 线数据
        返回 [(date, open, close, high, low, volume), ...]
        """
        sina_code, display_code = StockFetcher().normalize_code(code)[0:2]

        # 新浪 K 线 API
        url = "https://money.finance.sina.com.cn/quotes_service/api/json_v2.php/CN_MarketData.getKLineData"
        params = {
            "symbol": sina_code,
            "scale": 240,  # 日线
            "ma": "no",
            "datalen": min(days, 120),  # 最多 120 天
        }
        try:
            r = self.session.get(url, params=params, timeout=10)
            r.encoding = "utf-8"
            data = r.json()
            if not data or not isinstance(data, list):
                return self.fetch_eastmoney_kline(display_code, days)

            klines = []
            for item in data:
                klines.append((
                    item.get("date", ""),
                    float(item.get("open", 0)),
                    float(item.get("close", 0)),
                    float(item.get("high", 0)),
                    float(item.get("low", 0)),
                    float(item.get("volume", 0)),
                ))
            return klines
        except Exception:
            return self.fetch_eastmoney_kline(display_code, days)

    def fetch_eastmoney_kline(self, code: str, days: int = 60) -> list:
        """从东方财富获取日 K 线"""
        if code.startswith(('6', '9')):
            secid = f"1.{code}"
        else:
            secid = f"0.{code}"

        url = "https://push2his.eastmoney.com/api/qt/stock/kline/get"
        params = {
            "secid": secid,
            "fields1": "f1,f2,f3,f4,f5,f6",
            "fields2": "f51,f52,f53,f54,f55,f56,f57,f58,f59,f60,f61",
            "klt": 101,  # 日线
            "fqt": 1,    # 前复权
            "end": "20500101",
            "lmt": min(days, 120),
        }
        try:
            r = self.session.get(url, params=params, timeout=10)
            data = r.json()
            if not data.get("data") or not data["data"].get("klines"):
                return []

            klines = []
            for line in data["data"]["klines"]:
                parts = line.split(",")
                if len(parts) >= 6:
                    klines.append((
                        parts[0][:10],  # date
                        float(parts[1]),  # open
                        float(parts[2]),  # close
                        float(parts[3]),  # high
                        float(parts[4]),  # low
                        float(parts[5]),  # volume
                    ))
            return klines
        except Exception:
            return []

    def fetch(self, code: str, days: int = 60) -> list:
        """获取 K 线数据"""
        klines = self.fetch_sina_kline(code, days)
        if klines:
            return klines
        return []


# ==================== 技术指标计算 ====================

class TechAnalyzer:
    """技术指标计算"""

    def __init__(self, klines: list):
        """
        klines: [(date, open, close, high, low, volume), ...]
        要求按时间升序排列（最早的在前面）
        """
        self.klines = klines
        self.dates = [k[0] for k in klines]
        self.opens = [k[1] for k in klines]
        self.closes = [k[2] for k in klines]
        self.highs = [k[3] for k in klines]
        self.lows = [k[4] for k in klines]
        self.volumes = [k[5] for k in klines]

    def ma(self, period: int) -> list:
        """移动平均线"""
        result = []
        for i in range(len(self.closes)):
            if i + 1 < period:
                result.append(None)
            else:
                result.append(sum(self.closes[i + 1 - period:i + 1]) / period)
        return result

    def ema(self, period: int) -> list:
        """指数移动平均"""
        result = []
        multiplier = 2 / (period + 1)
        for i in range(len(self.closes)):
            if i == 0:
                result.append(self.closes[i])
            else:
                result.append(
                    (self.closes[i] - result[-1]) * multiplier + result[-1]
                )
        return result

    def macd(self) -> dict:
        """MACD 指标"""
        ema12 = self.ema(12)
        ema26 = self.ema(26)
        dif = [e12 - e26 if e12 and e26 else None
               for e12, e26 in zip(ema12, ema26)]

        # DEA (9日EMA of DIF)
        dea = []
        multiplier = 2 / (9 + 1)
        for i in range(len(dif)):
            if dif[i] is None:
                dea.append(None)
            elif i == 0:
                dea.append(dif[i] if dif[i] else 0)
            else:
                prev = dea[-1] if dea[-1] is not None else 0
                curr = dif[i] if dif[i] is not None else 0
                dea.append((curr - prev) * multiplier + prev)

        macd_hist = []
        for d, dd in zip(dif, dea):
            if d is not None and dd is not None:
                macd_hist.append(2 * (d - dd))
            else:
                macd_hist.append(None)

        # 判断金叉/死叉
        cross = "无信号"
        for i in range(len(dif) - 1, 0, -1):
            if dif[i] is None or dif[i - 1] is None:
                continue
            if dif[i - 1] <= dea[i - 1] and dif[i] > dea[i]:
                cross = "金叉 ↑"
                break
            elif dif[i - 1] >= dea[i - 1] and dif[i] < dea[i]:
                cross = "死叉 ↓"
                break

        return {
            "dif": dif[-1] if dif and dif[-1] is not None else 0,
            "dea": dea[-1] if dea and dea[-1] is not None else 0,
            "histogram": macd_hist[-1] if macd_hist and macd_hist[-1] is not None else 0,
            "cross": cross,
        }

    def rsi(self, period: int = 14) -> float:
        """RSI 指标"""
        if len(self.closes) < period + 1:
            return 50.0

        gains = []
        losses = []
        for i in range(1, len(self.closes)):
            diff = self.closes[i] - self.closes[i - 1]
            gains.append(max(diff, 0))
            losses.append(max(-diff, 0))

        avg_gain = sum(gains[-period:]) / period
        avg_loss = sum(losses[-period:]) / period

        if avg_loss == 0:
            return 100.0

        rs = avg_gain / avg_loss
        rsi = 100 - (100 / (1 + rs))
        return round(rsi, 2)

    def support_resistance(self) -> dict:
        """支撑位和压力位"""
        if len(self.klines) < 20:
            return {"support": [], "resistance": []}

        recent = self.klines[-20:]
        highs = [k[3] for k in recent]
        lows = [k[4] for k in recent]

        # 箱体法找支撑和压力
        high_mean = sum(highs) / len(highs)
        low_mean = sum(lows) / len(lows)

        # 用聚类找密集成交区
        return {
            "resistance": [
                round(high_mean * 1.02, 2),
                round(max(highs), 2),
            ],
            "support": [
                round(low_mean * 0.98, 2),
                round(min(lows), 2),
            ],
        }

    def gap_analysis(self) -> list:
        """缺口分析"""
        gaps = []
        for i in range(1, len(self.klines)):
            prev_close = self.klines[i - 1][2]  # 昨收
            curr_open = self.klines[i][1]       # 今开
            curr_low = self.klines[i][4]        # 今低
            curr_high = self.klines[i][3]        # 今高

            if curr_open > prev_close * 1.005:  # 向上缺口（>0.5%）
                gaps.append({
                    "date": self.klines[i][0],
                    "type": "向上缺口",
                    "gap_size": round((curr_open - prev_close) / prev_close * 100, 2),
                    "top": curr_open if curr_low > prev_close else curr_low,
                    "bottom": prev_close,
                    "filled": curr_low <= prev_close,
                })
            elif curr_open < prev_close * 0.995:  # 向下缺口
                gaps.append({
                    "date": self.klines[i][0],
                    "type": "向下缺口",
                    "gap_size": round((prev_close - curr_open) / prev_close * 100, 2),
                    "top": prev_close,
                    "bottom": curr_open if curr_high < prev_close else curr_high,
                    "filled": curr_high >= prev_close,
                })

        # 只取最近的 5 个缺口
        return gaps[-5:]

    def trend_analysis(self) -> dict:
        """趋势分析"""
        if len(self.closes) < 20:
            return {"trend": "数据不足", "ma_alignment": "未知"}

        ma5 = self.ma(5)
        ma10 = self.ma(10)
        ma20 = self.ma(20)
        ma60 = self.ma(60)

        # 获取最新的有效值
        def last_valid(arr):
            for v in reversed(arr):
                if v is not None:
                    return v
            return 0

        l5 = last_valid(ma5)
        l10 = last_valid(ma10)
        l20 = last_valid(ma20)
        l60 = last_valid(ma60)
        cur = self.closes[-1] if self.closes else 0

        # 均线排列判断
        if l5 > l10 > l20:
            alignment = "多头排列 ↑"
            strength = "强势"
        elif l5 < l10 < l20:
            alignment = "空头排列 ↓"
            strength = "弱势"
        elif l5 > l10 and l10 < l20:
            alignment = "5日线上穿10日线，潜在反转"
            strength = "中性偏多"
        elif l5 < l10 and l10 > l20:
            alignment = "5日线下穿10日线，潜在回调"
            strength = "中性偏空"
        else:
            alignment = "均线缠绕"
            strength = "震荡"

        # 简单趋势方向
        short_trend = "上涨" if l5 > l10 else "下跌" if l5 < l10 else "横盘"
        mid_trend = "上涨" if l10 > l20 else "下跌" if l10 < l20 else "横盘"

        # 相对位置
        position = "在均线上方" if cur > l20 else "在均线下方" if cur < l20 else "在均线附近"

        return {
            "current_price": cur,
            "ma5": round(l5, 2),
            "ma10": round(l10, 2),
            "ma20": round(l20, 2),
            "ma60": round(l60, 2),
            "ma_alignment": alignment,
            "strength": strength,
            "short_trend": short_trend,
            "mid_trend": mid_trend,
            "position": position,
        }


# ==================== 走势预测 ====================

def predict_trend(analyzer: TechAnalyzer) -> dict:
    """预测未来 3 天走势"""
    trend = analyzer.trend_analysis()
    rsi_val = analyzer.rsi()
    macd = analyzer.macd()
    sr = analyzer.support_resistance()

    # 综合评分（-5 ~ +5）
    score = 0
    reasons = []

    # 均线贡献
    if "多头" in trend.get("ma_alignment", ""):
        score += 2
        reasons.append("均线多头排列")
    elif "空头" in trend.get("ma_alignment", ""):
        score -= 2
        reasons.append("均线空头排列")

    # RSI 贡献
    if rsi_val > 80:
        score -= 1
        reasons.append(f"RSI={rsi_val} 超买区")
    elif rsi_val < 30:
        score += 1
        reasons.append(f"RSI={rsi_val} 超卖区")
    elif 40 <= rsi_val <= 60:
        score += 0.5
        reasons.append(f"RSI={rsi_val} 中性偏多")
    else:
        reasons.append(f"RSI={rsi_val}")

    # MACD 贡献
    if "金叉" in macd.get("cross", ""):
        score += 1.5
        reasons.append("MACD 金叉信号")
    elif "死叉" in macd.get("cross", ""):
        score -= 1.5
        reasons.append("MACD 死叉信号")

    # 靠近支撑位则偏多，靠近压力位则偏空
    current = trend.get("current_price", 0)
    if sr.get("support") and current <= sr["support"][0] * 1.02:
        score += 1
        reasons.append(f"接近支撑位 {sr['support'][0]}")
    if sr.get("resistance") and current >= sr["resistance"][0] * 0.98:
        score -= 1
        reasons.append(f"接近压力位 {sr['resistance'][0]}")

    # 判断方向
    if score >= 2:
        direction = "看涨 ↑"
        probability = min(50 + score * 8, 85)
    elif score <= -2:
        direction = "看跌 ↓"
        probability = min(50 + abs(score) * 8, 85)
    else:
        direction = "横盘震荡 →"
        probability = 50

    suggestions = {
        "看涨 ↑": "可考虑逢低介入，注意上方压力位",
        "看跌 ↓": "建议观望或减仓，等待企稳信号",
        "横盘震荡 →": "建议观望，等待趋势明朗",
    }

    return {
        "forecast": f"未来3天趋势：{direction} （信心指数 {probability}%）",
        "score": score,
        "probability": probability,
        "reasons": reasons,
        "suggestion": suggestions.get(direction, "谨慎操作"),
        "rsi_status": (
            "超买" if rsi_val > 70 else
            "超卖" if rsi_val < 30 else
            "正常"
        ),
        "macd_signal": macd.get("cross", "无信号"),
    }


# ==================== 输出格式化 ====================

def format_output(data: dict) -> str:
    """格式化输出分析报告"""
    lines = []
    lines.append("=" * 50)
    lines.append(f"股票分析报告")
    lines.append("=" * 50)

    # 实时行情
    if "error" in data.get("realtime", {}):
        lines.append(f"\n❌ 错误：{data['realtime']['error']}")
        return "\n".join(lines)

    rt = data.get("realtime", {})
    lines.append(f"\n📊 实时行情（数据源：{rt.get('source', '?')}）")
    lines.append(f"   名称：{rt.get('name', '?')}（{rt.get('code', '?')}）")
    lines.append(f"   当前：{rt.get('current', 0):.2f}")
    chg = rt.get("change", 0)
    pct = rt.get("change_pct", 0)
    arrow = "🟢" if chg >= 0 else "🔴"
    lines.append(f"   涨跌：{arrow} {chg:.2f}（{pct:+.2f}%）")
    lines.append(f"   开盘：{rt.get('open', 0):.2f}")
    lines.append(f"   最高：{rt.get('high', 0):.2f}")
    lines.append(f"   最低：{rt.get('low', 0):.2f}")
    lines.append(f"   昨收：{rt.get('close', 0):.2f}")
    lines.append(f"   成交量：{rt.get('volume', 0):,}")
    lines.append(f"   时间：{rt.get('time', '?')}")

    # K 线摘要
    klines = data.get("klines", [])
    lines.append(f"\n📈 K 线数据：共 {len(klines)} 个交易日")

    # 技术指标
    ta = data.get("tech_analysis", {})
    if ta:
        lines.append(f"\n🔧 技术指标")
        trend = ta.get("trend", {})
        if trend:
            lines.append(f"   均线：MA5={trend.get('ma5', 0):.2f} "
                         f"MA10={trend.get('ma10', 0):.2f} "
                         f"MA20={trend.get('ma20', 0):.2f}")
            lines.append(f"   排列：{trend.get('ma_alignment', '?')}（{trend.get('strength', '?')}）")
            lines.append(f"   短期趋势：{trend.get('short_trend', '?')}")
            lines.append(f"   位置：{trend.get('position', '?')}")

        lines.append(f"   RSI(14)：{ta.get('rsi', 0):.1f}（{ta.get('rsi_status', '?')}）")
        macd = ta.get("macd", {})
        lines.append(f"   MACD：DIF={macd.get('dif', 0):.2f} "
                     f"DEA={macd.get('dea', 0):.2f} "
                     f"Hist={macd.get('histogram', 0):.2f}")
        lines.append(f"   MACD 信号：{macd.get('cross', '?')}")

        sr = ta.get("support_resistance", {})
        if sr.get("support"):
            lines.append(f"   支撑位：{', '.join(str(s) for s in sr['support'])}")
        if sr.get("resistance"):
            lines.append(f"   压力位：{', '.join(str(s) for s in sr['resistance'])}")

        gaps = ta.get("gaps", [])
        if gaps:
            lines.append(f"   缺口分析（最近 {len(gaps)} 个）：")
            for g in gaps:
                status = "已回补" if g.get("filled") else "未回补"
                lines.append(f"     - {g['date']} {g['type']} "
                             f"（{g['gap_size']:.1f}%）{status}")

    # 预测
    pred = data.get("prediction", {})
    if pred:
        lines.append(f"\n🔮 未来3天预测")
        lines.append(f"   {pred.get('forecast', '?')}")
        lines.append(f"   依据：{'；'.join(pred.get('reasons', []))}")
        lines.append(f"   建议：{pred.get('suggestion', '?')}")

    lines.append("\n" + "=" * 50)
    lines.append("⚠️  以上分析仅供参考，不构成投资建议。")
    lines.append("=" * 50)

    return "\n".join(lines)


# ==================== 主入口 ====================

def analyze_stock(code: str, days: int = 60) -> dict:
    """完整的股票分析流程"""
    # 1. 获取实时行情
    fetcher = StockFetcher()
    realtime = fetcher.fetch(code)
    result = {"realtime": realtime}

    if "error" in realtime:
        return result

    # 2. 获取 K 线
    kline_fetcher = KLineFetcher()
    klines = kline_fetcher.fetch(code, days)
    result["klines"] = klines

    if len(klines) < 10:
        return result

    # 3. 技术分析
    analyzer = TechAnalyzer(klines)

    tech = {
        "rsi": analyzer.rsi(),
        "macd": analyzer.macd(),
        "support_resistance": analyzer.support_resistance(),
        "gaps": analyzer.gap_analysis(),
        "trend": analyzer.trend_analysis(),
    }
    result["tech_analysis"] = tech

    # 4. 走势预测
    result["prediction"] = predict_trend(analyzer)

    # 补充 rsi_status
    tech["rsi_status"] = result["prediction"]["rsi_status"]

    return result


def main():
    parser = argparse.ArgumentParser(description="股票个股分析工具")
    parser.add_argument("code", help="股票代码（如 600519、000001、AAPL）")
    parser.add_argument("--days", "-d", type=int, default=60,
                        help="历史数据天数（默认 60，最大 120）")
    parser.add_argument("--json", "-j", action="store_true",
                        help="以 JSON 格式输出")
    args = parser.parse_args()

    result = analyze_stock(args.code, args.days)

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(format_output(result))

    # 退出码：数据正常 0，出错 1
    if "error" in result.get("realtime", {}):
        sys.exit(1)


if __name__ == "__main__":
    main()
