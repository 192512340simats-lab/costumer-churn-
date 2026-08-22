// Shared UI behavior: mobile sidebar toggle + Chart.js theme defaults

document.addEventListener('DOMContentLoaded', () => {
  const toggle = document.getElementById('menuToggle');
  const sidebar = document.querySelector('.sidebar');
  if (toggle && sidebar) {
    toggle.addEventListener('click', () => sidebar.classList.toggle('open'));
    document.addEventListener('click', (e) => {
      if (sidebar.classList.contains('open') && !sidebar.contains(e.target) && !toggle.contains(e.target)) {
        sidebar.classList.remove('open');
      }
    });
  }
});

if (window.Chart) {
  Chart.defaults.color = '#8B98A9';
  Chart.defaults.font.family = "'Inter', sans-serif";
  Chart.defaults.borderColor = 'rgba(255,255,255,0.06)';
}

const CHURN_COLORS = {
  blue: '#5B8DEF',
  teal: '#35C79A',
  amber: '#FF6B4A',
  yellow: '#F2B33D',
  grid: 'rgba(255,255,255,0.06)',
};

function baseGridOptions() {
  return {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: {
      x: { grid: { display: false }, ticks: { font: { size: 11 } } },
      y: { grid: { color: CHURN_COLORS.grid }, ticks: { font: { size: 11 } }, beginAtZero: true },
    },
  };
}
