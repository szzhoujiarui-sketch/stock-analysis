/* ECharts 图表助手 */

function renderKLine(containerId, klineData) {
  const el = document.getElementById(containerId);
  if (!el || !klineData || klineData.length === 0) return;

  const chart = echarts.init(el, 'dark');
  const dates = klineData.map(d => d.date);
  const prices = klineData.map(d => [d.open, d.close, d.low, d.high]);
  const volumes = klineData.map(d => d.volume);

  // 计算 MA5/MA10
  const ma5 = calcMA(klineData, 5);
  const ma10 = calcMA(klineData, 10);

  chart.setOption({
    tooltip: {
      trigger: 'axis',
      axisPointer: { type: 'cross' }
    },
    grid: [
      { left: '8%', right: '8%', top: '8%', height: '58%' },
      { left: '8%', right: '8%', top: '72%', height: '18%' }
    ],
    xAxis: [{
      type: 'category',
      data: dates,
      axisLine: { lineStyle: { color: '#30363d' } },
      splitLine: { show: false }
    }, {
      type: 'category',
      gridIndex: 1,
      data: dates,
      axisLine: { lineStyle: { color: '#30363d' } },
      splitLine: { show: false }
    }],
    yAxis: [{
      scale: true,
      splitLine: { lineStyle: { color: '#21262d' } }
    }, {
      scale: true,
      gridIndex: 1,
      splitLine: { show: false },
      axisLabel: { show: false }
    }],
    series: [{
      type: 'candlestick',
      data: prices,
      itemStyle: {
        color: '#f85149',
        color0: '#3fb950',
        borderColor: '#f85149',
        borderColor0: '#3fb950'
      }
    }, {
      type: 'line',
      data: ma5,
      smooth: true,
      lineStyle: { width: 1, color: '#58a6ff' },
      symbol: 'none'
    }, {
      type: 'line',
      data: ma10,
      smooth: true,
      lineStyle: { width: 1, color: '#d29922' },
      symbol: 'none'
    }, {
      type: 'bar',
      xAxisIndex: 1,
      yAxisIndex: 1,
      data: volumes.map((v, i) => ({
        value: v,
        itemStyle: {
          color: prices[i][1] >= prices[i][0] ? '#3fb950' : '#f85149'
        }
      }))
    }]
  });

  window.addEventListener('resize', () => chart.resize());
}

function renderLine(containerId, labels, values, color) {
  const el = document.getElementById(containerId);
  if (!el || !labels || !values) return;

  const chart = echarts.init(el, 'dark');
  chart.setOption({
    tooltip: { trigger: 'axis' },
    grid: { left: '8%', right: '8%', top: '12%', bottom: '8%' },
    xAxis: {
      type: 'category',
      data: labels,
      axisLine: { lineStyle: { color: '#30363d' } },
      splitLine: { show: false }
    },
    yAxis: {
      scale: true,
      splitLine: { lineStyle: { color: '#21262d' } }
    },
    series: [{
      type: 'line',
      data: values,
      smooth: true,
      lineStyle: { width: 2, color: color || '#58a6ff' },
      areaStyle: {
        color: {
          type: 'linear', x: 0, y: 0, x2: 0, y2: 1,
          colorStops: [
            { offset: 0, color: (color || '#58a6ff') + '40' },
            { offset: 1, color: (color || '#58a6ff') + '05' }
          ]
        }
      },
      symbol: 'none'
    }]
  });

  window.addEventListener('resize', () => chart.resize());
}

function renderPie(containerId, data) {
  const el = document.getElementById(containerId);
  if (!el || !data) return;

  const chart = echarts.init(el, 'dark');
  chart.setOption({
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    series: [{
      type: 'pie',
      radius: ['40%', '70%'],
      center: ['50%', '50%'],
      data: data,
      label: { color: '#8b949e', fontSize: 12 },
      itemStyle: {
        borderRadius: 4,
        borderColor: '#0d1117',
        borderWidth: 2
      }
    }]
  });

  window.addEventListener('resize', () => chart.resize());
}

function calcMA(klineData, period) {
  const result = [];
  for (let i = 0; i < klineData.length; i++) {
    if (i < period - 1) {
      result.push('-');
      continue;
    }
    let sum = 0;
    for (let j = i - period + 1; j <= i; j++) {
      sum += klineData[j].close;
    }
    result.push(+(sum / period).toFixed(2));
  }
  return result;
}
