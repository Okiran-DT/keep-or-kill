function duration(seconds) {
  const m = Math.floor(seconds / 60);
  const s = seconds % 60;
  return m + ':' + String(s).padStart(2, '0');
}
if (typeof module !== 'undefined') module.exports = duration;
if (typeof document !== 'undefined') {
  document.querySelectorAll('[data-seconds]').forEach(el => {
    el.textContent = duration(Number(el.dataset.seconds));
  });
}
