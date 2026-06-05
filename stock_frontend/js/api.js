/* API 客户端 */
const API = {
  async get(path) {
    const r = await fetch(path);
    return r.json();
  },
  async post(path, body) {
    const r = await fetch(path, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    });
    return r.json();
  },
  async del(path) {
    const r = await fetch(path, { method: 'DELETE' });
    return r.json();
  },

  // 股票
  stockQuote(code) { return this.get(`/api/stock/${code}/quote`); },
  stockAnalysis(code) { return this.get(`/api/stock/${code}`); },

  // 组合
  listPortfolios() { return this.get('/api/portfolios'); },
  createPortfolio(name, cash) { return this.post('/api/portfolios', { name, initial_cash: cash }); },
  getPortfolio(id) { return this.get(`/api/portfolios/${id}`); },
  deletePortfolio(id) { return this.del(`/api/portfolios/${id}`); },
  buy(id, code, price, shares) { return this.post(`/api/portfolios/${id}/buy`, { code, price, shares }); },
  sell(id, code, price, shares) { return this.post(`/api/portfolios/${id}/sell`, { code, price, shares }); },
  getTrades(id) { return this.get(`/api/portfolios/${id}/trades`); },
};
