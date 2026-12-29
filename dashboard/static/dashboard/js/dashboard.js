// Ambil statistik dari API lalu render chart di halaman ringkasan.
(function () {
  const endpoint = document.body.dataset.statistikUrl;
  if (!endpoint || typeof Chart === 'undefined' || !window.DashboardChart) return;

  fetch(endpoint, { headers: { 'X-Requested-With': 'fetch' } })
    .then((res) => (res.ok ? res.json() : Promise.reject(new Error(`HTTP ${res.status}`))))
    .then((data) => {
      const tren = document.getElementById('chartTren');
      const status = document.getElementById('chartStatus');
      const prov = document.getElementById('chartProvinsi');
      if (tren) DashboardChart.tren(tren, data.tren || []);
      if (status) DashboardChart.status(status, data.status || {});
      if (prov) DashboardChart.provinsi(prov, data.per_provinsi || []);
    })
    .catch((err) => console.warn('Statistik gagal dimuat:', err.message));
})();
