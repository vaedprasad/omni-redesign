/* Branch map. Pins are Omni's branch offices; selecting one shows its details
   and draws lines to the military installations within 25 miles. */
(() => {
  const root = document.querySelector('[data-map]');
  if (!root || !window.L) return;

  const data = JSON.parse(root.querySelector('script').textContent);
  const CONTINENTAL_US = L.latLngBounds([
    [24.5, -125],
    [49.5, -66.5],
  ]);
  const BASE_STYLE = { opacity: 0.5, fillOpacity: 0.07 };
  const BASE_STYLE_ACTIVE = { opacity: 0.9, fillOpacity: 0.18 };

  const escapeHtml = (value) =>
    String(value || '')
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;');

  const map = L.map(root.querySelector('.f-map-canvas'), {
    zoomControl: false,
    attributionControl: true,
    scrollWheelZoom: false,
    worldCopyJump: false,
    minZoom: 3,
  });
  map.attributionControl.setPrefix(false);

  /* Dark CARTO tiles, with the labels on their own layer so they can be dimmed. */
  const tileKey = root.dataset.tileKey;
  const tiles = (style) =>
    `https://{s}.basemaps.cartocdn.com/${style}/{z}/{x}/{y}{r}.png` +
    (tileKey ? `?key=${encodeURIComponent(tileKey)}` : '');
  L.tileLayer(tiles('dark_nolabels'), {
    subdomains: 'abcd',
    maxZoom: 18,
    attribution: '© OpenStreetMap © CARTO · Installations: U.S. Census Bureau',
  }).addTo(map);
  L.tileLayer(tiles('dark_only_labels'), {
    subdomains: 'abcd',
    maxZoom: 18,
    opacity: 0.5,
    pane: 'shadowPane',
  }).addTo(map);

  root.querySelectorAll('[data-z]').forEach((button) => {
    button.addEventListener('click', () => map.setZoom(map.getZoom() + Number(button.dataset.z)));
  });

  /* Installations: an outline and a small pin each. */
  const baseLayer = L.layerGroup().addTo(map);
  const linkLayer = L.layerGroup().addTo(map);
  const basesByName = {};
  data.bases.forEach((base) => {
    const outline = L.polygon(base.outline, {
      color: '#9AA88A',
      weight: 1,
      fillColor: '#9AA88A',
      interactive: false,
      ...BASE_STYLE,
    });
    const pin = L.marker([base.lat, base.lng], {
      icon: L.divIcon({ className: 'fm-base', html: '<i></i>', iconSize: [14, 14] }),
      riseOnHover: true,
    });
    pin.bindTooltip(`<b>${escapeHtml(base.name)}</b>`, {
      direction: 'top',
      offset: [0, -8],
      className: 'fm-tip',
    });
    pin.on('mouseover', () => outline.setStyle(BASE_STYLE_ACTIVE));
    pin.on('mouseout', () => outline.setStyle(BASE_STYLE));
    basesByName[base.name] = { base, outline, pin };
    outline.addTo(baseLayer);
    pin.addTo(baseLayer);
  });

  /* Branches: a pin on the map and a button in the list. */
  const card = root.querySelector('.f-map-card');
  const listButtons = [...root.querySelectorAll('.f-map-list button')];
  const branchPins = data.branches.map((branch, index) => {
    const pin = L.marker([branch.lat, branch.lng], {
      icon: L.divIcon({ className: 'fm-branch', html: '<i></i><b></b>', iconSize: [22, 22] }),
      zIndexOffset: 1000,
    }).addTo(map);
    pin.bindTooltip(escapeHtml(branch.title || branch.address), {
      direction: 'top',
      offset: [0, -12],
      className: 'fm-tip fm-tip-br',
    });
    pin.on('click', () => selectBranch(index));
    return pin;
  });
  listButtons.forEach((button) => {
    button.addEventListener('click', () => selectBranch(Number(button.dataset.i)));
  });

  const detail = (label, value) =>
    value ? `<p><small>${label}</small>${escapeHtml(value)}</p>` : '';

  function selectBranch(index) {
    const branch = data.branches[index];
    const nearby = branch.near.map((name) => basesByName[name]).filter(Boolean);

    branchPins.forEach((pin, i) => {
      const el = pin.getElement();
      if (el) el.classList.toggle('on', i === index);
    });
    listButtons.forEach((button, i) => button.classList.toggle('on', i === index));

    linkLayer.clearLayers();
    nearby.forEach(({ base }) => {
      L.polyline(
        [
          [branch.lat, branch.lng],
          [base.lat, base.lng],
        ],
        { color: '#C8B88A', weight: 1.2, opacity: 0.8, dashArray: '3 6', interactive: false },
      ).addTo(linkLayer);
    });

    const heading = branch.title
      ? `<a class="fm-title" href="${escapeHtml(branch.url)}">${escapeHtml(branch.title)}</a>`
      : `<p>${escapeHtml(branch.address)}</p>`;
    const nearbyList = nearby.length
      ? `<ul>${nearby
          .map(({ base }) => `<li data-b="${escapeHtml(base.name)}">${escapeHtml(base.name)}</li>`)
          .join('')}</ul>`
      : '';
    card.innerHTML =
      heading +
      detail('Address', branch.address) +
      detail('Telephone', branch.phone) +
      detail('Hours', branch.hours) +
      nearbyList;
    card.hidden = false;

    /* Hovering an installation in the card highlights it on the map. */
    card.querySelectorAll('li').forEach((item) => {
      const { pin, outline } = basesByName[item.dataset.b];
      item.addEventListener('mouseenter', () => {
        pin.openTooltip();
        outline.setStyle(BASE_STYLE_ACTIVE);
      });
      item.addEventListener('mouseleave', () => {
        pin.closeTooltip();
        outline.setStyle(BASE_STYLE);
      });
    });

    const points = [[branch.lat, branch.lng], ...nearby.map(({ base }) => [base.lat, base.lng])];
    map.flyToBounds(L.latLngBounds(points).pad(0.35), {
      maxZoom: 11,
      duration: 0.9,
      paddingTopLeft: [320, 0],
    });
  }

  /* A branch page opens on its own branch; Find a Branch opens on the whole country. */
  const focused = data.focus ? data.branches.findIndex((branch) => branch.slug === data.focus) : -1;
  if (focused >= 0) {
    map.fitBounds(CONTINENTAL_US);
    setTimeout(() => selectBranch(focused), 300);
  } else {
    map.fitBounds(CONTINENTAL_US, { paddingTopLeft: [300, 0] });
  }
})();
