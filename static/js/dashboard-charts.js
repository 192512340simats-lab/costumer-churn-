// Renders the Dashboard charts using stats computed server-side from the
// actual dataset (window.__DASHBOARD_STATS__, injected by index.html).

document.addEventListener('DOMContentLoaded', () => {
  const stats = window.__DASHBOARD_STATS__;
  if (!stats) return;

  // Churn vs No Churn (doughnut)
  new Chart(document.getElementById('chartChurnOverview'), {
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
      responsive: true,
      maintainAspectRatio: false,
      cutout: '68%',
      plugins: { legend: { position: 'bottom', labels: { boxWidth: 10, padding: 16 } } },
    },
  });

  // Churn rate by contract type
  const contractLabels = Object.keys(stats.churn_by_contract);
  new Chart(document.getElementById('chartByContract'), {
    type: 'bar',
    data: {
      labels: contractLabels,
      datasets: [{
        data: contractLabels.map(l => stats.churn_by_contract[l]),
        backgroundColor: CHURN_COLORS.blue,
        borderRadius: 6,
        maxBarThickness: 56,
      }],
    },
    options: { ...baseGridOptions(),
      plugins: { legend: { display: false }, tooltip: { callbacks: { label: (c) => c.parsed.y + '% churn rate' } } },
      scales: { ...baseGridOptions().scales, y: { ...baseGridOptions().scales.y, ticks: { callback: (v) => v + '%' } } },
    },
  });

  // Churn rate by tenure group
  const tenureOrder = ['0-12', '13-24', '25-36', '37-48', '49-60', '60+'];
  const tenureLabels = tenureOrder.filter(k => k in stats.churn_by_tenure_group);
  new Chart(document.getElementById('chartByTenure'), {
    type: 'line',
    data: {
      labels: tenureLabels,
      datasets: [{
        data: tenureLabels.map(l => stats.churn_by_tenure_group[l]),
        borderColor: CHURN_COLORS.amber,
        backgroundColor: 'rgba(255,107,74,0.12)',
        fill: true,
        tension: 0.35,
        pointBackgroundColor: CHURN_COLORS.amber,
        pointRadius: 4,
      }],
    },
    options: { ...baseGridOptions(),
      plugins: { legend: { display: false }, tooltip: { callbacks: { label: (c) => c.parsed.y + '% churn rate' } } },
      scales: { ...baseGridOptions().scales, y: { ...baseGridOptions().scales.y, ticks: { callback: (v) => v + '%' } } },
    },
  });

  // Churn rate by monthly charges group
  const chargeLabels = Object.keys(stats.churn_by_monthly_charges_group);
  new Chart(document.getElementById('chartByCharges'), {
    type: 'bar',
    data: {
      labels: chargeLabels,
      datasets: [{
        data: chargeLabels.map(l => stats.churn_by_monthly_charges_group[l]),
        backgroundColor: CHURN_COLORS.yellow,
        borderRadius: 6,
        maxBarThickness: 56,
      }],
    },
    options: { ...baseGridOptions(),
      plugins: { legend: { display: false }, tooltip: { callbacks: { label: (c) => c.parsed.y + '% churn rate' } } },
      scales: { ...baseGridOptions().scales, y: { ...baseGridOptions().scales.y, ticks: { callback: (v) => v + '%' } } },
    },
  });
});
