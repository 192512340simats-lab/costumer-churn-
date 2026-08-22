// Handles the Customer Prediction form: submits to /api/predict (Flask ->
// trained Decision Tree model) and renders the real result. No client-side
// hard-coded outcomes — everything shown comes from the JSON response.

let gaugeChart = null;

function renderResultCard(data) {
  const card = document.getElementById('resultCard');
  const riskClass = data.risk_level.toLowerCase(); // high | medium | low

  card.className = `result-card risk-${riskClass}`;
  card.innerHTML = `
    <span class="result-badge ${riskClass}">${data.risk_level} CHURN RISK</span>
    <h2 class="result-title ${riskClass}">${data.prediction}</h2>
    <div class="gauge-wrap">
      <canvas id="gaugeCanvas"></canvas>
      <div class="gauge-value">${data.churn_probability}%</div>
    </div>
    <p class="result-explanation">
      ${data.churn
        ? 'This customer has a higher probability of leaving based on the learned patterns in the historical customer dataset.'
        : 'This customer has a lower probability of leaving based on the learned patterns in the historical customer dataset.'}
    </p>
    <div class="result-meta">
      <span>Model: Decision Tree</span>
      <span>Churn Probability: ${data.churn_probability}%</span>
    </div>
  `;

  const riskColor = riskClass === 'high' ? CHURN_COLORS.amber : (riskClass === 'medium' ? CHURN_COLORS.yellow : CHURN_COLORS.teal);
  const ctx = document.getElementById('gaugeCanvas');
  if (gaugeChart) gaugeChart.destroy();
  gaugeChart = new Chart(ctx, {
    type: 'doughnut',
    data: {
      datasets: [{
        data: [data.churn_probability, 100 - data.churn_probability],
        backgroundColor: [riskColor, 'rgba(255,255,255,0.06)'],
        borderWidth: 0,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      circumference: 180,
      rotation: -90,
      cutout: '75%',
      plugins: { legend: { display: false }, tooltip: { enabled: false } },
    },
  });
}

document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('predictForm');
  if (!form) return;

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = document.getElementById('predictBtn');
    btn.disabled = true;
    btn.innerHTML = '<span>⏳</span> Running Decision Tree model…';

    const formData = new FormData(form);
    const payload = Object.fromEntries(formData.entries());

    try {
      const res = await fetch('/api/predict', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      });
      const data = await res.json();

      if (!data.success) {
        throw new Error(data.error || 'Prediction failed');
      }
      renderResultCard(data);
    } catch (err) {
      const card = document.getElementById('resultCard');
      card.className = 'result-card empty';
      card.innerHTML = `<p class="result-explanation" style="color:var(--accent-amber);">Prediction failed: ${err.message}</p>`;
    } finally {
      btn.disabled = false;
      btn.innerHTML = '<span>⚡</span> PREDICT CUSTOMER CHURN';
    }
  });
});
