// Pabrik chart Chart.js untuk halaman ringkasan.
window.DashboardChart = (function () {
  const WARNA_STATUS = {
    rencana: '#6c757d',
    proses: '#0d6efd',
    selesai: '#198754',
    gagal: '#dc3545',
  };

  const LABEL_STATUS = {
    rencana: 'Rencana',
    proses: 'Dalam Proses',
    selesai: 'Selesai',
    gagal: 'Belum Tindak Lanjut',
  };

  function kosong(canvas, pesan) {
    const ctx = canvas.getContext('2d');
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    ctx.font = '13px system-ui, sans-serif';
    ctx.fillStyle = '#9ca3af';
    ctx.fillText(pesan, 12, canvas.height / 2);
  }

  function tren(canvas, data) {
    if (!data.length) return kosong(canvas, 'Belum ada data bulanan.');
    return new Chart(canvas, {
      type: 'line',
      data: {
        labels: data.map((row) => row.bulan),
        datasets: [{
          label: 'Jumlah lokasi',
          data: data.map((row) => row.total),
          borderColor: '#0d6efd',
          backgroundColor: 'rgba(13, 110, 253, .12)',
          fill: true,
          tension: .3,
        }],
      },
      options: { plugins: { legend: { display: false } } },
    });
  }

  function status(canvas, data) {
    const entries = Object.entries(data || {});
    if (!entries.some(([, total]) => total > 0)) {
      return kosong(canvas, 'Belum ada data status.');
    }
    return new Chart(canvas, {
      type: 'doughnut',
      data: {
        labels: entries.map(([key]) => LABEL_STATUS[key] || key),
        datasets: [{
          data: entries.map(([, total]) => total),
          backgroundColor: entries.map(([key]) => WARNA_STATUS[key] || '#adb5bd'),
        }],
      },
      options: { plugins: { legend: { position: 'bottom' } } },
    });
  }

  function provinsi(canvas, data) {
    if (!data.length) return kosong(canvas, 'Belum ada data provinsi.');
    return new Chart(canvas, {
      type: 'bar',
      data: {
        labels: data.map((row) => row.nama),
        datasets: [{
          label: 'Jumlah lokasi',
          data: data.map((row) => row.total),
          backgroundColor: '#0dcaf0',
        }],
      },
      options: {
        indexAxis: 'y',
        plugins: { legend: { display: false } },
        scales: { x: { beginAtZero: true, ticks: { precision: 0 } } },
      },
    });
  }

  return { tren, status, provinsi, WARNA_STATUS, LABEL_STATUS };
})();
