/* 主应用 - 标签切换与初始化 */

document.addEventListener('DOMContentLoaded', () => {
  // 标签切换
  document.querySelectorAll('.tab-btn').forEach(btn => {
    btn.addEventListener('click', (e) => {
      e.preventDefault();
      const tab = btn.dataset.tab;
      switchTab(tab);
    });
  });

  // Enter 搜索
  document.addEventListener('keydown', (e) => {
    if (e.key === 'Enter' && document.activeElement?.id === 'stock-code') {
      STOCK.search();
    }
  });

  // 默认加载股票分析页
  switchTab('stock');
});

function switchTab(tab) {
  // 更新标签状态
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  document.querySelector(`.tab-btn[data-tab="${tab}"]`)?.classList.add('active');

  const container = document.getElementById('main-content');

  if (tab === 'stock') {
    container.innerHTML = `
      <div class="card">
        <div class="card-title">股票查询</div>
        <div style="position:relative;">
          <div class="search-row">
            <input type="text" id="stock-code" placeholder="输入股票代码或名称搜索..." autocomplete="off">
            <button class="btn btn-primary" onclick="STOCK.search()">查询</button>
          </div>
          <ul id="stock-suggest" style="display:none;position:absolute;top:100%;left:0;right:0;z-index:1000;
            background:var(--bg-card);border:1px solid var(--border-color);border-radius:6px;
            max-height:200px;overflow-y:auto;list-style:none;padding:0;margin:2px 0 0 0;box-shadow:0 4px 12px rgba(0,0,0,0.3);"></ul>
        </div>
        <div class="quick-btns">
          <button class="quick-btn" onclick="document.getElementById('stock-code').value='600519';STOCK.search()">贵州茅台</button>
          <button class="quick-btn" onclick="document.getElementById('stock-code').value='000333';STOCK.search()">美的集团</button>
          <button class="quick-btn" onclick="document.getElementById('stock-code').value='300750';STOCK.search()">宁德时代</button>
          <button class="quick-btn" onclick="document.getElementById('stock-code').value='000858';STOCK.search()">五粮液</button>
          <button class="quick-btn" onclick="document.getElementById('stock-code').value='601318';STOCK.search()">中国平安</button>
          <button class="quick-btn" onclick="document.getElementById('stock-code').value='600036';STOCK.search()">招商银行</button>
        </div>
      </div>
      <div id="stock-result">
        <div class="card">
          <div class="empty-state" style="padding:20px;">
            <p style="color:#8b949e;">输入股票代码开始查询</p>
          </div>
        </div>
      </div>
    `;

    // 绑定搜索联想
    const scInput = document.getElementById('stock-code');
    const scSuggest = document.getElementById('stock-suggest');
    let scTimer;

    scInput.addEventListener('input', () => {
      clearTimeout(scTimer);
      const val = scInput.value.trim();
      if (val.length < 1) {
        scSuggest.style.display = 'none';
        return;
      }
      scTimer = setTimeout(async () => {
        try {
          const res = await fetch(`/api/search?q=${encodeURIComponent(val)}`);
          const data = await res.json();
          const items = data.data || [];
          if (items.length === 0) { scSuggest.style.display = 'none'; return; }
          scSuggest.innerHTML = items.map(s => `
            <li style="padding:8px 12px;cursor:pointer;border-bottom:1px solid var(--border-color);"
                onmousedown="document.getElementById('stock-code').value='${s.code}';document.getElementById('stock-suggest').style.display='none';STOCK.search()">
              <span style="font-weight:600;">${s.code}</span>
              <span style="color:#8b949e;margin-left:8px;">${s.name}</span>
            </li>`).join('');
          scSuggest.style.display = 'block';
        } catch (e) { scSuggest.style.display = 'none'; }
      }, 300);
    });

    // 点击外部关闭
    document.addEventListener('click', (e) => {
      if (!scSuggest.contains(e.target) && e.target !== scInput) {
        scSuggest.style.display = 'none';
      }
    });

    // 如果之前查过股票，自动填入
    if (STOCK.currentCode) {
      scInput.value = STOCK.currentCode;
      STOCK.search();
    }

  } else if (tab === 'portfolio') {
    container.innerHTML = `
      <div id="portfolio-result">
        <div class="loading">加载组合列表...</div>
      </div>
    `;
    PF.loadList();
  }
}
