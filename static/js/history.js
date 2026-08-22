document.addEventListener('DOMContentLoaded', () => {
  const btn = document.getElementById('clearHistoryBtn');
  if (!btn) return;
  btn.addEventListener('click', async () => {
    if (!confirm('Clear all prediction history? This cannot be undone.')) return;
    btn.disabled = true;
    try {
      const res = await fetch('/api/history/clear', { method: 'POST' });
      const data = await res.json();
      if (data.success) {
        window.location.reload();
      }
    } catch (err) {
      alert('Failed to clear history: ' + err.message);
      btn.disabled = false;
    }
  });
});
