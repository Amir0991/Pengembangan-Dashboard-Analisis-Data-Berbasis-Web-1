// Peta sebaran Leaflet: batas wilayah dari GeoJSON statis + marker lokasi dari API.
(function () {
  const WARNA = {
    rencana: '#6c757d',
    proses: '#0d6efd',
    selesai: '#198754',
    gagal: '#dc3545',
  };

  const PUSAT_INDONESIA = [-2.5, 118.0];

  function titikLokasi(item) {
    return L.circleMarker([item.lat, item.lng], {
      radius: 7,
      color: WARNA[item.status] || '#495057',
      fillColor: WARNA[item.status] || '#495057',
      fillOpacity: .85,
      weight: 1,
    }).bindTooltip(item.nama, { className: 'lokasi-label' }).bindPopup(
      `<strong>${item.nama}</strong><br>${item.kabupaten || '-'}<br>` +
      `<a href="${item.url}">Buka detail</a>`
    );
  }

  function isiDaftarTitik(daftar) {
    const wadah = document.getElementById('daftar-titik');
    if (!wadah) return;
    wadah.innerHTML = '';
    if (!daftar.length) {
      wadah.innerHTML = '<li class="list-group-item text-muted small">Tidak ada titik dengan koordinat.</li>';
      return;
    }
    daftar.forEach((item) => {
      const li = document.createElement('li');
      li.className = 'list-group-item d-flex justify-content-between align-items-center';
      li.innerHTML = `<span class="text-truncate me-2">${item.nama}</span>` +
        `<span class="badge status-${item.status}">${item.status_label}</span>`;
      li.addEventListener('click', () => {
        const peta = window.__peta;
        if (peta) peta.flyTo([item.lat, item.lng], 12);
        window.location = item.url;
      });
      wadah.appendChild(li);
    });
  }

  function muatBatasWilayah(map) {
    const url = document.body.dataset.geojsonUrl;
    if (!url) return Promise.resolve(null);
    return fetch(url)
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(`HTTP ${res.status}`))))
      .then((geojson) => {
        const layer = L.geoJSON(geojson, {
          style: { color: '#1f77b4', weight: 1, fillColor: '#4ea3d0', fillOpacity: .12 },
          onEachFeature: (feature, lyr) => {
            const nama = feature.properties && (feature.properties.nama_wilayah || feature.properties.Propinsi || feature.properties.name);
            if (nama) lyr.bindTooltip(nama, { sticky: true });
          },
        }).addTo(map);
        try {
          map.fitBounds(layer.getBounds(), { padding: [16, 16] });
        } catch (_) {
          /* geojson tanpa bbox, biarkan pandangan awal */
        }
        return layer;
      })
      .catch((err) => {
        console.warn('GeoJSON gagal dimuat:', err.message);
        return null;
      });
  }

  function inisialisasiPeta() {
    const el = document.getElementById('peta');
    if (!el || typeof L === 'undefined') return;

    const map = L.map(el, { zoomControl: true }).setView(PUSAT_INDONESIA, 5);
    window.__peta = map;

    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
      maxZoom: 18,
      attribution: '&copy; Kontributor OpenStreetMap',
    }).addTo(map);

    muatBatasWilayah(map);

    const lokasiUrl = document.body.dataset.lokasiUrl + window.location.search;
    const penandaStatus = document.getElementById('peta-status');

    fetch(lokasiUrl, { headers: { 'X-Requested-With': 'fetch' } })
      .then((res) => (res.ok ? res.json() : Promise.reject(new Error(`HTTP ${res.status}`))))
      .then((data) => {
        const group = L.layerGroup().addTo(map);
        data.results.forEach((item) => titikLokasi(item).addTo(group));
        isiDaftarTitik(data.results);
        if (penandaStatus) {
          penandaStatus.textContent = `${data.count} titik ditampilkan`;
        }
        if (data.count) {
          const bounds = L.latLngBounds(data.results.map((i) => [i.lat, i.lng]));
          map.fitBounds(bounds.pad(0.2));
        }
      })
      .catch((err) => {
        if (penandaStatus) penandaStatus.textContent = 'Data titik gagal dimuat.';
        console.warn(err);
      });
  }

  function inisialisasiPetaDetail() {
    const el = document.getElementById('peta-detail');
    if (!el || typeof L === 'undefined') return;
    const lat = parseFloat(el.dataset.lat);
    const lng = parseFloat(el.dataset.lng);
    if (Number.isNaN(lat) || Number.isNaN(lng)) return;

    const map = L.map(el, { zoomControl: false, dragging: false, scrollWheelZoom: false }).setView([lat, lng], 12);
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 18 }).addTo(map);
    L.marker([lat, lng]).addTo(map).bindPopup(el.dataset.nama).openPopup();
  }

  document.addEventListener('DOMContentLoaded', () => {
    inisialisasiPeta();
    inisialisasiPetaDetail();
  });
})();
