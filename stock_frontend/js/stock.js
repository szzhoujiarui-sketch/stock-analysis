/* 股票分析模块 */

const STOCK = {
  currentCode: '',
  currentData: null,

  async search() {
    const input = document.getElementById('stock-code');
    const code = input.value.trim();
    if (!code) return;
    STOCK.currentCode = code;
    await STOCK.load(code);
  },

  async load(code) {
    const container = document.getElementById('stock-result');
    container.innerHTML = '<div class="loading">加载中...</div>';

    // 并行获取行情和分析
    const [quoteRes, analysisRes] = await Promise.all([
      API.stockQuote(code),
      API.stockAnalysis(code)
    ]);

    if (!quoteRes.success) {
      container.innerHTML = `<div class="error-msg">❌ ${quoteRes.error || '获取行情失败'}</div>`;
      return;
    }

    const q = quoteRes.data;
    const a = analysisRes.data || {};
    STOCK.currentData = { quote: q, analysis: a };
    STOCK.render(q, a);
  },

  render(quote, analysis) {
    const container = document.getElementById('stock-result');
    const changeClass = (quote.change || 0) >= 0 ? 'up' : 'down';
    const changeSign = (quote.change || 0) >= 0 ? '+' : '';

    let html = `
      <div class="card">
        <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;flex-wrap:wrap;gap:8px;">
          <div>
            <div style="font-size:13px;color:#8b949e;">${quote.name || quote.code} · ${quote.code}</div>
            <div class="quote-row" style="margin-bottom:0;">
              <span class="quote-price">${quote.current?.toFixed(2) || '--'}</span>
              <span class="quote-change ${changeClass}">${changeSign}${quote.change?.toFixed(2)} (${changeSign}${quote.change_pct?.toFixed(2)}%)</span>
            </div>
          </div>
          <div style="text-align:right;font-size:12px;color:#8b949e;">
            ${quote.time || ''}
          </div>
        </div>
        <div class="grid-3">
          <div class="stat-item"><div class="stat-label">今开</div><div class="stat-value">${quote.open?.toFixed(2) || '--'}</div></div>
          <div class="stat-item"><div class="stat-label">昨收</div><div class="stat-value">${quote.close?.toFixed(2) || '--'}</div></div>
          <div class="stat-item"><div class="stat-label">最高</div><div class="stat-value">${quote.high?.toFixed(2) || '--'}</div></div>
          <div class="stat-item"><div class="stat-label">最低</div><div class="stat-value">${quote.low?.toFixed(2) || '--'}</div></div>
          <div class="stat-item"><div class="stat-label">成交量</div><div class="stat-value">${quote.volume ? (quote.volume / 10000).toFixed(1) + '万手' : '--'}</div></div>
          <div class="stat-item"><div class="stat-label">成交额</div><div class="stat-value">${quote.amount ? '¥' + (quote.amount / 100000000).toFixed(2) + '亿' : '--'}</div></div>
        </div>
      </div>
    `;

    // 技术指标
    if (analysis.tech) {
      const t = analysis.tech;
      html += `
      <div class="card">
        <div class="card-title">技术指标</div>
        <div class="indicator-grid">
          <div class="indicator-box">
            <h4>MA5 / MA10 / MA20</h4>
            <div class="val">${formatNum(t.ma5)} / ${formatNum(t.ma10)} / ${formatNum(t.ma20)}</div>
          </div>
          <div class="indicator-box">
            <h4>MACD · DIF/DEA/柱</h4>
            <div class="val">${formatNum(t.macd_dif)}</div>
            <div class="sub">DEA: ${formatNum(t.macd_dea)} · 柱: ${formatNum(t.macd_hist)}</div>
          </div>
          <div class="indicator-box">
            <h4>RSI(14)</h4>
            <div class="val">${formatNum(t.rsi)}</div>
            <div class="sub">${rsiLabel(t.rsi)}</div>
          </div>
          <div class="indicator-box">
            <h4>支撑 / 压力位</h4>
            <div class="val" style="color:var(--green);">${formatNum(t.support)}</div>
            <div class="sub">↑ 压力: ${formatNum(t.resistance)}</div>
          </div>
          <div class="indicator-box">
            <h4>缺口</h4>
            <div class="val" style="font-size:14px;">${t.gap_info || '无缺口'}</div>
          </div>
          <div class="indicator-box">
            <h4>趋势</h4>
            <div class="val" style="font-size:14px;">${t.trend || '--'}</div>
          </div>
        </div>
      </div>
      `;
    }

    // 走势预测
    if (analysis.predict) {
      const p = analysis.predict;
      html += `
      <div class="card">
        <div class="card-title">走势预测（3天）</div>
        <div class="grid-3">
          <div class="stat-item"><div class="stat-label">预测方向</div><div class="stat-value" style="color:${p.direction === '涨' ? 'var(--green)' : p.direction === '跌' ? 'var(--red)' : 'var(--orange)'}">${p.direction || '--'}</div></div>
          <div class="stat-item"><div class="stat-label">预计涨幅</div><div class="stat-value">${p.change_pct ? p.change_pct.toFixed(1) + '%' : '--'}</div></div>
          <div class="stat-item"><div class="stat-label">置信度</div><div class="stat-value">${p.confidence ? (p.confidence * 100).toFixed(0) + '%' : '--'}</div></div>
        </div>
        ${p.reason ? `<div style="margin-top:8px;font-size:13px;color:#8b949e;">${p.reason}</div>` : ''}
      </div>
      `;
    }

    // K线图
    if (analysis.kline && analysis.kline.length > 0) {
      html += `
      <div class="card">
        <div class="card-title">K线走势</div>
        <div class="chart-box" id="kline-chart"></div>
      </div>`;
    }

    container.innerHTML = html;

    // 渲染K线
    if (analysis.kline && analysis.kline.length > 0) {
      setTimeout(() => {
        renderKLine('kline-chart', analysis.kline);
      }, 100);
    }
  }
};

function formatNum(v) {
  if (v === undefined || v === null || v === '--') return '--';
  if (typeof v === 'number') return v.toFixed(2);
  return v;
}

function rsiLabel(v) {
  if (v === undefined || v === null) return '';
  if (v > 70) return '超买';
  if (v < 30) return '超卖';
  return '中性';
}
