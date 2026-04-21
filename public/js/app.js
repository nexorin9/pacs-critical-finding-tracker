/**
 * 放射科影像危急值追踪看板 - 前端逻辑
 */

const API_BASE = '/api';
let allEscalations = [];
let filteredEscalations = [];
let currentPage = 1;
const pageSize = 20;
let autoRefreshTimer = null;
let trendChart = null;
let deptChart = null;

// DOM elements
const els = {
  totalCount: document.getElementById('totalCount'),
  highCount: document.getElementById('highCount'),
  mediumCount: document.getElementById('mediumCount'),
  lowCount: document.getElementById('lowCount'),
  deptFilter: document.getElementById('deptFilter'),
  riskFilter: document.getElementById('riskFilter'),
  escalationBody: document.getElementById('escalationBody'),
  pagination: document.getElementById('pagination'),
  autoRefresh: document.getElementById('autoRefresh'),
  refreshBtn: document.getElementById('refreshBtn'),
  exportPdfBtn: document.getElementById('exportPdfBtn'),
  modal: document.getElementById('detailModal'),
  modalBody: document.getElementById('modalBody'),
  trendChart: document.getElementById('trendChart'),
  deptChart: document.getElementById('deptChart')
};

// Initialize
document.addEventListener('DOMContentLoaded', () => {
  loadData();
  setupEventListeners();
});

function setupEventListeners() {
  els.refreshBtn.addEventListener('click', loadData);
  els.autoRefresh.addEventListener('change', toggleAutoRefresh);
  els.deptFilter.addEventListener('change', applyFilters);
  els.riskFilter.addEventListener('change', applyFilters);
  els.exportPdfBtn.addEventListener('click', exportToPdf);

  // Modal close
  els.modal.querySelector('.close').addEventListener('click', () => {
    els.modal.style.display = 'none';
  });
  els.modal.addEventListener('click', (e) => {
    if (e.target === els.modal) {
      els.modal.style.display = 'none';
    }
  });
}

async function loadData() {
  try {
    const [statsRes, escalationsRes, deptRes] = await Promise.all([
      fetch(`${API_BASE}/stats`),
      fetch(`${API_BASE}/escalations`),
      fetch(`${API_BASE}/by-dept`)
    ]);

    if (!statsRes.ok || !escalationsRes.ok) {
      throw new Error('API request failed');
    }

    const stats = await statsRes.json();
    const escalationsData = await escalationsRes.json();
    const deptData = await deptRes.json();

    // Update stats cards
    els.totalCount.textContent = stats.total_escalations || 0;
    els.highCount.textContent = stats.high_risk || 0;
    els.mediumCount.textContent = stats.medium_risk || 0;
    els.lowCount.textContent = stats.low_risk || 0;

    // Populate department filter
    populateDeptFilter(deptData);

    // Store escalations
    allEscalations = escalationsData.escalations || [];
    applyFilters();

    // Render time trend chart
    renderTrendChart();

  } catch (err) {
    console.error('Failed to load data:', err);
    els.escalationBody.innerHTML = `<tr><td colspan="8" class="loading">数据加载失败: ${err.message}</td></tr>`;
  }
}

function populateDeptFilter(deptData) {
  // Keep first option (All)
  while (els.deptFilter.options.length > 1) {
    els.deptFilter.remove(1);
  }

  deptData.forEach(dept => {
    const opt = document.createElement('option');
    opt.value = dept.department;
    opt.textContent = `${dept.department} (${dept.count})`;
    els.deptFilter.appendChild(opt);
  });
}

function applyFilters() {
  const dept = els.deptFilter.value;
  const risk = els.riskFilter.value;

  filteredEscalations = allEscalations.filter(e => {
    if (dept && e.department !== dept) return false;
    if (risk && e.risk_level !== risk) return false;
    return true;
  });

  currentPage = 1;
  renderTable();
  renderPagination();
  renderTrendChart();
  renderDeptChart();
}

function renderTable() {
  const start = (currentPage - 1) * pageSize;
  const end = start + pageSize;
  const pageData = filteredEscalations.slice(start, end);

  if (pageData.length === 0) {
    els.escalationBody.innerHTML = '<tr><td colspan="8" class="loading">暂无数据</td></tr>';
    return;
  }

  els.escalationBody.innerHTML = pageData.map(e => `
    <tr>
      <td>${escapeHtml(e.report_id)}</td>
      <td>${escapeHtml(e.patient_id)}</td>
      <td>${formatDateTime(e.report_time)}</td>
      <td>${escapeHtml(e.critical_type)}</td>
      <td>${e.time_diff_minutes} min</td>
      <td><span class="risk-badge risk-${e.risk_level}">${riskLabel(e.risk_level)}</span></td>
      <td>${escapeHtml(e.department || '未知')}</td>
      <td><button class="btn-detail" data-id="${e.report_id}">详情</button></td>
    </tr>
  `).join('');

  // Bind detail buttons
  els.escalationBody.querySelectorAll('.btn-detail').forEach(btn => {
    btn.addEventListener('click', () => showDetail(btn.dataset.id));
  });
}

function renderPagination() {
  const totalPages = Math.ceil(filteredEscalations.length / pageSize);
  if (totalPages <= 1) {
    els.pagination.innerHTML = '';
    return;
  }

  let html = '';

  // Previous button
  html += `<button ${currentPage === 1 ? 'disabled' : ''} data-page="${currentPage - 1}">上一页</button>`;

  // Page numbers
  for (let i = 1; i <= totalPages; i++) {
    if (i === 1 || i === totalPages || (i >= currentPage - 2 && i <= currentPage + 2)) {
      html += `<button class="${i === currentPage ? 'active' : ''}" data-page="${i}">${i}</button>`;
    } else if (i === currentPage - 3 || i === currentPage + 3) {
      html += '<span>...</span>';
    }
  }

  // Next button
  html += `<button ${currentPage === totalPages ? 'disabled' : ''} data-page="${currentPage + 1}">下一页</button>`;

  html += `<span> 第 ${currentPage}/${totalPages} 页，共 ${filteredEscalations.length} 条 </span>`;

  els.pagination.innerHTML = html;

  // Bind pagination buttons
  els.pagination.querySelectorAll('button[data-page]').forEach(btn => {
    btn.addEventListener('click', () => {
      currentPage = parseInt(btn.dataset.page);
      renderTable();
      renderPagination();
    });
  });
}

function showDetail(reportId) {
  const e = allEscalations.find(e => e.report_id === reportId);
  if (!e) return;

  const timeWindow = getTimeWindowThreshold(e.critical_type);
  const inferenceBasis = buildInferenceBasis(e, timeWindow);

  els.modalBody.innerHTML = `
    <div class="detail-row">
      <div class="detail-label">报告ID</div>
      <div class="detail-value">${escapeHtml(e.report_id)}</div>
    </div>
    <div class="detail-row">
      <div class="detail-label">患者ID</div>
      <div class="detail-value">${escapeHtml(e.patient_id)}</div>
    </div>
    <div class="detail-row">
      <div class="detail-label">患者姓名</div>
      <div class="detail-value">${escapeHtml(e.patient_name || '未知')}</div>
    </div>
    <div class="detail-row">
      <div class="detail-label">报告时间</div>
      <div class="detail-value">${formatDateTime(e.report_time)}</div>
    </div>
    <div class="detail-row">
      <div class="detail-label">危急类型</div>
      <div class="detail-value">${escapeHtml(e.critical_type)}</div>
    </div>
    <div class="detail-row">
      <div class="detail-label">风险等级</div>
      <div class="detail-value"><span class="risk-badge risk-${e.risk_level}">${riskLabel(e.risk_level)}</span></div>
    </div>
    <div class="detail-row">
      <div class="detail-label">超时时长</div>
      <div class="detail-value">${e.time_diff_minutes} 分钟（阈值：${timeWindow} 分钟）</div>
    </div>
    <div class="detail-row">
      <div class="detail-label">处理科室</div>
      <div class="detail-value">${escapeHtml(e.department || '未知')}</div>
    </div>
    <h3>报告原文</h3>
    <p>${escapeHtml(e.findings || e.critical_description || '无')}</p>
    <h3>处理时间线</h3>
    <p>报告时间: ${formatDateTime(e.report_time)}</p>
    <p>处理时间: ${e.processing_time ? formatDateTime(e.processing_time) : '未处理'}</p>
    <p>间隔: ${e.time_diff_minutes} 分钟</p>
    <h3>推断依据</h3>
    <p>${inferenceBasis}</p>
  `;

  els.modal.style.display = 'block';
}

function getTimeWindowThreshold(criticalType) {
  const thresholds = {
    '肺栓塞': 30,
    '主动脉夹层': 30,
    '气胸': 30,
    '张力性气胸': 30,
    '脑疝': 30,
    '心包填塞': 30,
    '肺梗死': 30,
    '腹腔出血': 30,
    '椎管内出血': 30,
  };
  return thresholds[criticalType] || 30;
}

function buildInferenceBasis(e, timeWindow) {
  const parts = [];

  // Critical finding detection
  parts.push(`放射科报告检测到「${escapeHtml(e.critical_type)}」危急表述。`);

  // Time analysis
  if (e.processing_time) {
    const excess = e.time_diff_minutes - timeWindow;
    parts.push(`系统已有处理记录（${formatDateTime(e.processing_time)}），但处理间隔为 ${e.time_diff_minutes} 分钟，超过 ${timeWindow} 分钟阈值 ${excess} 分钟，仍属超时未闭环。`);
  } else {
    parts.push(`系统中未查到对应处理记录，报告发出后 ${e.time_diff_minutes} 分钟内无处理确认，判定为疑似漏传。`);
  }

  // Risk level rationale
  if (e.risk_level === 'high') {
    parts.push(`风险等级判定为高危：超时 ${e.time_diff_minutes} 分钟 > ${timeWindow} 分钟阈值。`);
  } else if (e.risk_level === 'medium') {
    parts.push(`风险等级判定为中危：超时 ${e.time_diff_minutes} 分钟，处于 ${Math.floor(timeWindow * 0.5)}-${timeWindow} 分钟区间。`);
  } else {
    parts.push(`风险等级判定为低危：超时 ${e.time_diff_minutes} 分钟，在 ${Math.floor(timeWindow * 0.5)} 分钟阈值以内。`);
  }

  // Department info
  parts.push(`当前分派科室：${escapeHtml(e.department || '未知')}。建议优先联系该科室确认处理情况。`);

  return parts.join(' ');
}

function toggleAutoRefresh() {
  if (els.autoRefresh.checked) {
    autoRefreshTimer = setInterval(loadData, 30000);
  } else {
    clearInterval(autoRefreshTimer);
    autoRefreshTimer = null;
  }
}

function exportToPdf() {
  window.print();
}

// Utilities
function escapeHtml(str) {
  if (!str) return '';
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function formatDateTime(str) {
  if (!str) return '未知';
  const d = new Date(str);
  if (isNaN(d.getTime())) return str;
  return d.toLocaleString('zh-CN', { hour12: false });
}

function riskLabel(level) {
  const map = { high: '高危', medium: '中危', low: '低危' };
  return map[level] || level;
}

function renderTrendChart() {
  if (!els.trendChart) return;

  // Aggregate data by date (last 30 days)
  const dateMap = {};
  const today = new Date();

  // Initialize last 30 days with 0
  for (let i = 29; i >= 0; i--) {
    const d = new Date(today);
    d.setDate(d.getDate() - i);
    const key = d.toISOString().split('T')[0];
    dateMap[key] = { total: 0, high: 0, medium: 0, low: 0 };
  }

  // Count escalations by date
  for (const e of filteredEscalations) {
    if (e.report_time) {
      const key = e.report_time.split('T')[0];
      if (dateMap[key]) {
        dateMap[key].total++;
        if (e.risk_level === 'high') dateMap[key].high++;
        else if (e.risk_level === 'medium') dateMap[key].medium++;
        else if (e.risk_level === 'low') dateMap[key].low++;
      }
    }
  }

  const labels = Object.keys(dateMap).map(k => {
    const d = new Date(k);
    return `${d.getMonth() + 1}/${d.getDate()}`;
  });
  const totalData = Object.values(dateMap).map(v => v.total);
  const highData = Object.values(dateMap).map(v => v.high);
  const mediumData = Object.values(dateMap).map(v => v.medium);
  const lowData = Object.values(dateMap).map(v => v.low);

  if (trendChart) {
    trendChart.destroy();
  }

  const ctx = els.trendChart.getContext('2d');
  trendChart = new Chart(ctx, {
    type: 'line',
    data: {
      labels: labels,
      datasets: [
        {
          label: '高危',
          data: highData,
          borderColor: '#d32f2f',
          backgroundColor: 'rgba(211, 47, 47, 0.1)',
          tension: 0.3,
          fill: true
        },
        {
          label: '中危',
          data: mediumData,
          borderColor: '#f57c00',
          backgroundColor: 'rgba(245, 124, 0, 0.1)',
          tension: 0.3,
          fill: true
        },
        {
          label: '低危',
          data: lowData,
          borderColor: '#388e3c',
          backgroundColor: 'rgba(56, 142, 60, 0.1)',
          tension: 0.3,
          fill: true
        }
      ]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'top',
        },
        tooltip: {
          mode: 'index',
          intersect: false
        }
      },
      scales: {
        x: {
          grid: {
            display: false
          }
        },
        y: {
          beginAtZero: true,
          ticks: {
            stepSize: 1
          }
        }
      },
      interaction: {
        mode: 'nearest',
        axis: 'x',
        intersect: false
      }
    }
  });
}

function renderDeptChart() {
  if (!els.deptChart) return;

  // Aggregate by department
  const deptMap = {};
  for (const e of filteredEscalations) {
    const dept = e.department || '未知';
    if (!deptMap[dept]) deptMap[dept] = 0;
    deptMap[dept]++;
  }

  const labels = Object.keys(deptMap);
  const data = Object.values(deptMap);

  if (deptChart) {
    deptChart.destroy();
  }

  const colors = [
    '#1a73e8', '#d32f2f', '#f57c00', '#388e3c', '#7b1fa2',
    '#c62828', '#1565c0', '#00838f', '#ad1457', '#4527a0'
  ];

  const ctx = els.deptChart.getContext('2d');
  deptChart = new Chart(ctx, {
    type: 'doughnut',
    data: {
      labels: labels,
      datasets: [{
        data: data,
        backgroundColor: colors.slice(0, labels.length),
        borderWidth: 0
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: {
          position: 'right',
          labels: {
            boxWidth: 12,
            padding: 15,
            font: {
              size: 12
            }
          }
        },
        tooltip: {
          callbacks: {
            label: function(context) {
              const total = context.dataset.data.reduce((a, b) => a + b, 0);
              const pct = ((context.raw / total) * 100).toFixed(1);
              return `${context.label}: ${context.raw} (${pct}%)`;
            }
          }
        }
      }
    }
  });
}
