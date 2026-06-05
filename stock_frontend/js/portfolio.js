/* 模拟组合模块 */

const PF = {
  currentPfId: null,
  data: null,

  async loadList() {
    const res = await API.listPortfolios();
    PF.renderList(res.success ? res.data : []);
  },

  renderList(list) {
    const container = document.getElementById('portfolio-result');
    if (!container) return;

    let html = `
      <div class="card">
        <div class="card-title" style="display:flex;justify-content:space-between;align-items:center;">
          <span>我的组合</span>
          <button class="btn btn-primary btn-sm" onclick="PF.showCreateModal()">+ 新建组合</button>
        </div>
    `;

    if (!list || list.length === 0) {
      html += `
        <div class="empty-state">
          <i>📊</i>
          <p>还没有模拟组合，点击上方按钮创建一个</p>
        </div>`;
    } else {
      html += `<div class="pf-list">`;
      for (const pf of list) {
        html += `
          <div class="pf-item" onclick="PF.openPortfolio('${pf.id}')">
            <div class="pf-item-info">
              <div class="pf-item-name">${escHtml(pf.name)}</div>
              <div class="pf-item-meta">初始 ¥${pf.initial_cash.toLocaleString()} · 持仓 ${pf.holdings_count} 只 · 交易 ${pf.trades_count} 笔</div>
            </div>
            <span style="color:var(--text-dim);font-size:13px;">→</span>
          </div>`;
      }
      html += `</div>`;
    }

    html += `</div>`;
    container.innerHTML = html;
  },

  showCreateModal() {
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    overlay.id = 'create-pf-modal';
    overlay.innerHTML = `
      <div class="modal">
        <h3>新建模拟组合</h3>
        <div class="form-group">
          <label>组合名称</label>
          <input type="text" id="pf-name" value="AI策略组合" placeholder="给组合起个名字">
        </div>
        <div class="form-group">
          <label>初始资金 (¥)</label>
          <input type="number" id="pf-cash" value="100000" min="1000" step="10000">
        </div>
        <div class="modal-actions">
          <button class="btn btn-primary" onclick="PF.createPortfolio()">创建</button>
          <button class="btn btn-outline" onclick="document.getElementById('create-pf-modal').remove()">取消</button>
        </div>
      </div>`;
    document.body.appendChild(overlay);
  },

  async createPortfolio() {
    const name = document.getElementById('pf-name').value.trim() || '未命名组合';
    const cash = parseFloat(document.getElementById('pf-cash').value) || 100000;
    const res = await API.createPortfolio(name, cash);
    document.getElementById('create-pf-modal').remove();
    if (res.success) {
      PF.loadList();
    }
  },

  async openPortfolio(id) {
    PF.currentPfId = id;
    const container = document.getElementById('portfolio-result');
    container.innerHTML = '<div class="loading">加载中...</div>';

    const res = await API.getPortfolio(id);
    if (!res.success) {
      container.innerHTML = `<div class="error-msg">${res.error}</div>`;
      return;
    }

    PF.data = res.data;
    PF.renderDetail(res.data);
  },

  renderDetail(data) {
    const container = document.getElementById('portfolio-result');
    const pf = data.portfolio;
    const pnl = data.pnl;
    const pnlClass = pnl.pnl_amount >= 0 ? 'up' : 'down';
    const pnlSign = pnl.pnl_amount >= 0 ? '+' : '';

    let html = `
      <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;flex-wrap:wrap;gap:8px;">
        <div>
          <button class="btn btn-outline btn-sm" onclick="PF.loadList()">← 返回列表</button>
          <span style="margin-left:10px;font-size:16px;font-weight:600;">${escHtml(pf.name)}</span>
        </div>
        <button class="btn btn-danger btn-sm" onclick="PF.confirmDelete('${pf.id}')">删除组合</button>
      </div>

      <div class="card">
        <div class="card-title">总资产概览</div>
        <div class="grid-3">
          <div class="stat-item">
            <div class="stat-label">总资产</div>
            <div class="stat-value" style="font-size:24px;">¥${pnl.total_value.toLocaleString()}</div>
          </div>
          <div class="stat-item">
            <div class="stat-label">可用资金</div>
            <div class="stat-value">¥${pnl.cash.toLocaleString()}</div>
          </div>
          <div class="stat-item">
            <div class="stat-label">总盈亏</div>
            <div class="stat-value ${pnlClass}">${pnlSign}¥${pnl.pnl_amount.toLocaleString()} (${pnlSign}${pnl.pnl_pct}%)</div>
          </div>
        </div>
        <div style="margin-top:12px;font-size:12px;color:#8b949e;">
          初始资金: ¥${pnl.initial_cash.toLocaleString()} · 交易: ${pnl.trade_count} 笔 · 总费用: ¥${pnl.total_fees.toFixed(2)}
        </div>
      </div>
    `;

    // 持仓列表
    html += `
      <div class="card">
        <div class="card-title" style="display:flex;justify-content:space-between;align-items:center;">
          <span>持仓明细</span>
          <div style="display:flex;gap:6px;">
            <button class="btn btn-green btn-sm" onclick="PF.showTradeModal('buy')">买入</button>
            <button class="btn btn-red btn-sm" onclick="PF.showTradeModal('sell')">卖出</button>
          </div>
        </div>`;

    if (!pnl.positions || pnl.positions.length === 0) {
      html += `<div style="text-align:center;padding:20px;color:#8b949e;">暂无持仓</div>`;
    } else {
      html += `
        <table>
          <thead>
            <tr>
              <th>代码</th>
              <th>持股</th>
              <th>均价</th>
              <th>现价</th>
              <th>市值</th>
              <th>盈亏</th>
              <th>操作</th>
            </tr>
          </thead>
          <tbody>
      `;
      for (const pos of pnl.positions) {
        const posClass = pos.pnl >= 0 ? 'up' : 'down';
        const posSign = pos.pnl >= 0 ? '+' : '';
        html += `
          <tr>
            <td><strong>${pos.code}</strong></td>
            <td>${pos.shares}</td>
            <td>¥${pos.avg_cost.toFixed(2)}</td>
            <td>¥${pos.current_price.toFixed(2)}</td>
            <td>¥${pos.market_value.toLocaleString()}</td>
            <td class="${posClass}">${posSign}¥${pos.pnl.toFixed(2)} (${posSign}${pos.pnl_pct}%)</td>
            <td>
              <button class="btn btn-green btn-sm" style="padding:3px 8px;font-size:11px;" onclick="PF.quickSell('${pos.code}')">卖</button>
            </td>
          </tr>`;
      }
      html += `</tbody></table>`;
    }

    // 持仓分布饼图
    if (pnl.positions && pnl.positions.length > 0) {
      html += `<div class="chart-box" id="pf-pie-chart" style="height:200px;margin-top:12px;"></div>`;
    }

    html += `</div>`;

    // 交易记录
    html += `
      <div class="card">
        <div class="card-title" style="display:flex;justify-content:space-between;align-items:center;">
          <span>交易记录</span>
          <button class="btn btn-outline btn-sm" onclick="PF.loadTrades('${pf.id}')">刷新</button>
        </div>
        <div class="trade-log" id="trade-log">
          <div style="text-align:center;color:#8b949e;padding:10px;">加载中...</div>
        </div>
      </div>
    `;

    container.innerHTML = html;
    PF.loadTrades(pf.id);

    // 渲染饼图
    if (pnl.positions && pnl.positions.length > 0) {
      setTimeout(() => {
        const pieData = pnl.positions.map(p => ({
          name: p.code,
          value: p.market_value
        }));
        renderPie('pf-pie-chart', pieData);
      }, 200);
    }
  },

  async loadTrades(pfId) {
    const res = await API.getTrades(pfId);
    const log = document.getElementById('trade-log');
    if (!log) return;

    if (!res.success || !res.data || res.data.length === 0) {
      log.innerHTML = '<div style="text-align:center;color:#8b949e;padding:10px;">暂无交易记录</div>';
      return;
    }

    // 按时间倒序显示最近20条
    const trades = res.data.slice(-20).reverse();
    log.innerHTML = trades.map(t => {
      const cls = t.action === 'buy' ? 'buy' : 'sell';
      const label = t.action === 'buy' ? '买入' : '卖出';
      const time = new Date(t.time).toLocaleString('zh-CN');
      return `<div class="${cls}">[${time}] ${label} ${t.code} · ${t.shares}股 @ ¥${t.price.toFixed(2)} · 金额 ¥${t.amount.toFixed(2)} · 费用 ¥${t.fee.toFixed(2)}</div>`;
    }).join('');
  },

  showTradeModal(action) {
    const isBuy = action === 'buy';
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    overlay.id = 'trade-modal';
    overlay.innerHTML = `
      <div class="modal">
        <h3>${isBuy ? '买入' : '卖出'}股票</h3>
        <div class="form-group" style="position:relative;">
          <label>股票代码 (如 600519 或输入名称)</label>
          <input type="text" id="trade-code" placeholder="输入代码或名称搜索..." autocomplete="off">
          <ul id="trade-suggest" style="display:none;position:absolute;top:100%;left:0;right:0;z-index:1000;
            background:var(--bg-card);border:1px solid var(--border-color);border-radius:6px;
            max-height:200px;overflow-y:auto;list-style:none;padding:0;margin:2px 0 0 0;box-shadow:0 4px 12px rgba(0,0,0,0.3);"></ul>
        </div>
        <div class="form-group">
          <label>价格 (¥)</label>
          <input type="number" id="trade-price" step="0.01" placeholder="输入现价，或热搜联想后自动填入">
        </div>
        <div class="form-group">
          <label>数量 (股)</label>
          <input type="number" id="trade-shares" step="100" min="100" value="100">
        </div>
        <div class="modal-actions">
          <button class="btn ${isBuy ? 'btn-green' : 'btn-red'}" id="trade-submit-btn" onclick="PF.submitTrade('${action}')">确认${isBuy ? '买入' : '卖出'}</button>
          <button class="btn btn-outline" onclick="document.getElementById('trade-modal').remove()">取消</button>
        </div>
      </div>`;
    document.body.appendChild(overlay);

    // 绑定搜索联想
    const codeInput = document.getElementById('trade-code');
    const suggestBox = document.getElementById('trade-suggest');
    let searchTimer;

    codeInput.addEventListener('input', () => {
      clearTimeout(searchTimer);
      const val = codeInput.value.trim();
      if (val.length < 1) {
        suggestBox.style.display = 'none';
        return;
      }
      searchTimer = setTimeout(() => PF.searchStocks(val, suggestBox), 300);
    });

    // 点击外部关闭下拉
    document.addEventListener('click', (e) => {
      if (e.target !== codeInput && !suggestBox.contains(e.target)) {
        suggestBox.style.display = 'none';
      }
    });

    codeInput.focus();
  },

  async submitTrade(action) {
    const btn = document.getElementById('trade-submit-btn');
    const codeInput = document.getElementById('trade-code');
    const code = (codeInput && codeInput.getAttribute('data-code')) || codeInput.value.trim().split(' - ')[0];
    const price = parseFloat(document.getElementById('trade-price').value);
    const shares = parseInt(document.getElementById('trade-shares').value);
    const pfId = PF.currentPfId;

    if (!code || !price || !shares) {
      alert('请填写完整信息（代码、价格、数量）');
      return;
    }
    if (!pfId) {
      alert('组合信息丢失，请返回列表重新进入组合');
      return;
    }

    btn.disabled = true;
    btn.textContent = '处理中...';

    try {
      const res = action === 'buy'
        ? await API.buy(pfId, code, price, shares)
        : await API.sell(pfId, code, price, shares);
      document.getElementById('trade-modal')?.remove();

      if (res.success) {
        PF.openPortfolio(PF.currentPfId);
      } else {
        alert(res.error || '操作失败');
        btn.disabled = false;
        btn.textContent = action === 'buy' ? '确认买入' : '确认卖出';
      }
    } catch (e) {
      console.error('交易提交失败:', e);
      alert('网络错误: ' + (e.message || JSON.stringify(e)) + '\n\n请按 F12 查看 Console 完整错误');
      btn.disabled = false;
      btn.textContent = action === 'buy' ? '确认买入' : '确认卖出';
    }
  },

  async quickSell(code) {
    const overlay = document.createElement('div');
    overlay.className = 'modal-overlay';
    overlay.id = 'quick-sell-modal';
    overlay.innerHTML = `
      <div class="modal">
        <h3>卖出 ${code}</h3>
        <div class="form-group">
          <label>卖出价格 (¥)</label>
          <input type="number" id="qs-price" step="0.01" placeholder="当前价">
        </div>
        <div class="form-group">
          <label>数量 (留空则全卖)</label>
          <input type="number" id="qs-shares" step="100" placeholder="输入股数或留空全卖">
        </div>
        <div class="modal-actions">
          <button class="btn btn-red" onclick="PF.doQuickSell('${code}')">确认卖出</button>
          <button class="btn btn-outline" onclick="document.getElementById('quick-sell-modal').remove()">取消</button>
        </div>
      </div>`;
    document.body.appendChild(overlay);
  },

  async doQuickSell(code) {
    const price = parseFloat(document.getElementById('qs-price').value);
    const shares = document.getElementById('qs-shares').value.trim();
    const shareVal = shares ? parseInt(shares) : null;

    if (!price) { alert('请输入卖出价格'); return; }

    const res = await API.sell(PF.currentPfId, code, price, shareVal);
    document.getElementById('quick-sell-modal').remove();

    if (res.success) {
      PF.openPortfolio(PF.currentPfId);
    } else {
      alert(res.error || '卖出失败');
    }
  },

  confirmDelete(id) {
    if (confirm('确认删除此组合？操作不可恢复。')) {
      API.deletePortfolio(id).then(() => PF.loadList());
    }
  },

  async searchStocks(query, suggestBox) {
    try {
      const res = await API.get(`/api/search?q=${encodeURIComponent(query)}`);
      const items = res.data || [];
      if (items.length === 0) {
        suggestBox.style.display = 'none';
        return;
      }
      suggestBox.innerHTML = items.map(s => `
        <li style="padding:8px 12px;cursor:pointer;border-bottom:1px solid var(--border-color);" 
            onmousedown="PF.selectStock('${s.code}','${s.name}')"
            onmouseover="this.style.background='var(--bg-highlight, #2d3748)'"
            onmouseout="this.style.background=''">
          <span style="font-weight:600;">${s.code}</span>
          <span style="color:#8b949e;margin-left:8px;">${s.name}</span>
        </li>`).join('');
      suggestBox.style.display = 'block';
    } catch (e) {
      suggestBox.style.display = 'none';
    }
  },

  async selectStock(code, name) {
    const codeInput = document.getElementById('trade-code');
    const suggestBox = document.getElementById('trade-suggest');
    const priceInput = document.getElementById('trade-price');

    if (codeInput) {
      codeInput.value = code + ' - ' + name;
      codeInput.setAttribute('data-code', code);
    }
    suggestBox.style.display = 'none';

    // 自动获取现价
    try {
      const res = await API.stockQuote(code);
      if (res.success && res.data && res.data.current) {
        if (priceInput) {
          priceInput.value = res.data.current.toFixed(2);
          priceInput.focus();
        }
      }
    } catch (e) {
      console.error('获取价格失败:', e);
    }
  }
};

function escHtml(s) {
  const d = document.createElement('div');
  d.textContent = s;
  return d.innerHTML;
}
