// Renders the Analytics page charts from window.__DASHBOARD_STATS__

document.addEventListener('DOMContentLoaded', () => {
  const stats = window.__DASHBOARD_STATS__;
  if (!stats) return;

  const internetLabels = Object.keys(stats.churn_by_internet_service);
  new Chart(document.getElementById('chartInternet'), {
    type: 'bar',
    data: {
      labels: internetLabels,
      datasets: [{
        data: internetLabels.map(l => stats.churn_by_internet_service[l]),
        backgroundColor: [CHURN_COLORS.blue, CHURN_COLORS.amber, CHURN_COLORS.teal],
        borderRadius: 6,
        maxBarThickness: 56,
      }],
    },
    options: { ...baseGridOptions(),
      plugins: { tooltip: { callbacks: { label: (c) => c.parsed.y + '% churn rate' } } },
      scales: { ...baseGridOptions().scales, y: { ...baseGridOptions().scales.y, ticks: { callback: (v) => v + '%' } } },
    },
  });

  const contractSizeLabels = Object.keys(stats.customers_by_contract);
  new Chart(document.getElementById('chartContractSize'), {
    type: 'pie',
    data: {
      labels: contractSizeLabels,
      datasets: [{
        data: contractSizeLabels.map(l => stats.customers_by_contract[l]),
        backgroundColor: [CHURN_COLORS.blue, CHURN_COLORS.teal, CHURN_COLORS.yellow],
        borderWidth: 0,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false,
      plugins: { legend: { position: 'bottom', labels: { boxWidth: 10, padding: 16 } } },
    },
  });

  const tenureOrder = ['0-12', '13-24', '25-36', '37-48', '49-60', '60+'];
  const tenureLabels = tenureOrder.filter(k => k in stats.churn_by_tenure_group);
  new Chart(document.getElementById('chartTenureGroup'), {
    type: 'bar',
    data: {
      labels: tenureLabels,
      datasets: [{
        data: tenureLabels.map(l => stats.churn_by_tenure_group[l]),
        backgroundColor: CHURN_COLORS.amber,
        borderRadius: 6,
        maxBarThickness: 46,
      }],
    },
    options: { ...baseGridOptions(),
      plugins: { tooltip: { callbacks: { label: (c) => c.parsed.y + '% churn rate' } } },
      scales: { ...baseGridOptions().scales, y: { ...baseGridOptions().scales.y, ticks: { callback: (v) => v + '%' } } },
    },
  });

  const chargeLabels = Object.keys(stats.churn_by_monthly_charges_group);
  new Chart(document.getElementById('chartChargesGroup'), {
    type: 'line',
    data: {
      labels: chargeLabels,
      datasets: [{
        data: chargeLabels.map(l => stats.churn_by_monthly_charges_group[l]),
        borderColor: CHURN_COLORS.yellow,
        backgroundColor: 'rgba(242,179,61,0.12)',
        fill: true,
        tension: 0.3,
        pointBackgroundColor: CHURN_COLORS.yellow,
        pointRadius: 4,
      }],
    },
    options: { ...baseGridOptions(),
      plugins: { tooltip: { callbacks: { label: (c) => c.parsed.y + '% churn rate' } } },
      scales: { ...baseGridOptions().scales, y: { ...baseGridOptions().scales.y, ticks: { callback: (v) => v + '%' } } },
    },
  });

  new Chart(document.getElementById('chartOverviewSmall'), {
    type: 'doughnut',
    data: {
      labels: ['No Churn', 'Churn'],
      datasets: [{
        data: [stats.churn_vs_no_churn['No Churn'], stats.churn_vs_no_churn['Churn']],
        backgroundColor: [CHURN_COLORS.teal, CHURN_COLORS.amber],
        borderWidth: 0,
      }],
    },
    options: {
      responsive: true, maintainAspectRatio: false, cutout: '68%',
      plugins: { legend: { position: 'bottom', labels: { boxWidth: 10, padding: 16 } } },
    },
  });
});
