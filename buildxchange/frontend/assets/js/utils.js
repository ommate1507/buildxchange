/* ============================================
   BuildXchange — utils.js
   Toast, component loader, formatters,
   form helpers, renderProductCard
   ============================================ */

/* ── Toast ── */
const Toast = (() => {
  function ensureContainer() {
    let c = document.getElementById('toast-container');
    if (!c) {
      c = document.createElement('div');
      c.id = 'toast-container';
      document.body.appendChild(c);
    }
    return c;
  }

  function show(message, type = 'default', duration = 3000) {
    const container = ensureContainer();
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(() => {
      toast.style.opacity = '0';
      toast.style.transform = 'translateY(8px)';
      toast.style.transition = 'all 0.3s ease';
      setTimeout(() => toast.remove(), 300);
    }, duration);
  }

  return { show };
})();

/* ── Component Loader ──
   Pass the FULL path relative to the HTML file calling it.
   Examples:
     From index.html (root):     loadComponent('#nav', 'components/navbar.html')
     From pages/login.html:      loadComponent('#nav', '../components/navbar.html')
     From dashboards/seller.html: loadComponent('#nav', '../components/navbar.html')
   No prefix is added — what you pass is exactly what gets fetched.
── */
async function loadComponent(selector, fullPath) {
  try {
    const res  = await fetch(fullPath);
    if (!res.ok) throw new Error(`${res.status} ${fullPath}`);
    const html = await res.text();
    const el   = document.querySelector(selector);
    if (!el) return;
    el.innerHTML = html;
    // Re-execute any <script> tags inside the loaded HTML
    el.querySelectorAll('script').forEach(old => {
      const s = document.createElement('script');
      s.textContent = old.textContent;
      document.body.appendChild(s);
    });
  } catch (e) {
    console.warn('loadComponent failed:', e.message);
  }
}

/* ── URL Params ── */
const Params = {
  get:    (key)        => new URLSearchParams(window.location.search).get(key),
  getAll: ()           => Object.fromEntries(new URLSearchParams(window.location.search)),
  set:    (key, value) => {
    const p = new URLSearchParams(window.location.search);
    p.set(key, value);
    window.history.replaceState({}, '', `${window.location.pathname}?${p}`);
  },
  remove: (key) => {
    const p = new URLSearchParams(window.location.search);
    p.delete(key);
    window.history.replaceState({}, '', `${window.location.pathname}?${p}`);
  },
};

/* ── Formatters ── */
const Fmt = {
  currency: (n)  => '₹' + Number(n).toLocaleString('en-IN'),
  number:   (n)  => Number(n).toLocaleString('en-IN'),
  date:     (d)  => new Date(d).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' }),
  dateTime: (d)  => new Date(d).toLocaleString('en-IN', { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' }),
  distance: (km) => km < 1 ? `${Math.round(km * 1000)}m` : `${Number(km).toFixed(1)}km`,
  weight:   (kg) => kg >= 1000 ? `${(kg / 1000).toFixed(1)} ton` : `${kg} kg`,
};

/* ── Form Helpers ── */
const Form = {
  collect: (formEl) => {
    const data = {};
    new FormData(formEl).forEach((v, k) => {
      if (data[k] !== undefined) {
        data[k] = Array.isArray(data[k]) ? [...data[k], v] : [data[k], v];
      } else {
        data[k] = v;
      }
    });
    return data;
  },

  setError: (inputId, message) => {
    const input = document.getElementById(inputId);
    if (!input) return;
    input.classList.add('error');
    let hint = input.parentNode.querySelector('.form-error');
    if (!hint) {
      hint = document.createElement('span');
      hint.className = 'form-error';
      input.parentNode.appendChild(hint);
    }
    hint.textContent = message;
  },

  clearErrors: (formEl) => {
    formEl.querySelectorAll('.error').forEach(el => el.classList.remove('error'));
    formEl.querySelectorAll('.form-error').forEach(el => el.remove());
  },

  setLoading: (btnId, loading) => {
    const btn = document.getElementById(btnId);
    if (!btn) return;
    btn.classList.toggle('loading', loading);
    btn.disabled = loading;
  },
};

/* ── Google Maps Helper ── */
const Maps = {
  initPicker: (containerId, onLocationSelect, defaultLat = 18.5204, defaultLng = 73.8567) => {
    if (typeof google === 'undefined') {
      document.getElementById(containerId).innerHTML =
        '<p class="map-placeholder">Google Maps not loaded — set API key first</p>';
      return;
    }
    const el     = document.getElementById(containerId);
    const latLng = { lat: defaultLat, lng: defaultLng };
    const map    = new google.maps.Map(el, { zoom: 14, center: latLng });
    const marker = new google.maps.Marker({ position: latLng, map, draggable: true });
    marker.addListener('dragend', e => {
      if (onLocationSelect) onLocationSelect({ lat: e.latLng.lat(), lng: e.latLng.lng() });
    });
    map.addListener('click', e => {
      marker.setPosition(e.latLng);
      if (onLocationSelect) onLocationSelect({ lat: e.latLng.lat(), lng: e.latLng.lng() });
    });
  },

  showRoute: (containerId, origin, destination) => {
    if (typeof google === 'undefined') return;
    const el  = document.getElementById(containerId);
    const map = new google.maps.Map(el, { zoom: 13, center: origin });
    const svc = new google.maps.DirectionsService();
    const rdr = new google.maps.DirectionsRenderer({ map });
    svc.route({ origin, destination, travelMode: google.maps.TravelMode.DRIVING },
      (result, status) => { if (status === 'OK') rdr.setDirections(result); });
  },

  geocode: (address) => new Promise((resolve, reject) => {
    if (typeof google === 'undefined') { reject(new Error('Maps not loaded')); return; }
    new google.maps.Geocoder().geocode({ address }, (results, status) => {
      if (status === 'OK') {
        const loc = results[0].geometry.location;
        resolve({ lat: loc.lat(), lng: loc.lng(), formatted: results[0].formatted_address });
      } else {
        reject(new Error(status));
      }
    });
  }),
};

/* ── Debounce ── */
function debounce(fn, delay = 300) {
  let t;
  return (...args) => { clearTimeout(t); t = setTimeout(() => fn(...args), delay); };
}

/* ── Wishlist ── */
function toggleWishlist(id) {
  const wl  = JSON.parse(localStorage.getItem('bx_wishlist') || '[]');
  const idx = wl.indexOf(id);
  if (idx > -1) wl.splice(idx, 1); else wl.push(id);
  localStorage.setItem('bx_wishlist', JSON.stringify(wl));
  Toast.show(idx > -1 ? 'Removed from wishlist' : 'Added to wishlist');
}

/* ── Render Product Card ── */
function renderProductCard(listing) {
  const isSurplus   = listing.condition === 'surplus';
  const badgeClass  = isSurplus ? 'badge-surplus' : 'badge-new';
  const badgeText   = isSurplus ? 'Surplus' : 'New';
  const savePercent = listing.market_price && listing.market_price > listing.price
    ? Math.round((1 - listing.price / listing.market_price) * 100)
    : null;

  return `
    <div class="product-card card-hover" onclick="window.location.href='product.html?id=${listing.id}'">
      <div class="img-wrap">
        <span class="qty-tag">${Fmt.number(listing.quantity)} ${listing.unit} avail.</span>
        <button class="wishlist-btn" onclick="event.stopPropagation(); toggleWishlist('${listing.id}')">♡</button>
        ${listing.image_urls?.[0]
          ? `<img src="${listing.image_urls[0]}" alt="${listing.name}">`
          : `<span class="cat-emoji">${listing.category_icon || '🏗️'}</span>`}
      </div>
      <div class="body">
        <div class="prod-header">
          <div class="prod-name">${listing.name}</div>
          <span class="badge ${badgeClass}">${badgeText}</span>
        </div>
        <div class="seller-name">${listing.seller_name || ''}</div>
        <div class="meta-row">
          <span class="meta-pill">📍 ${Fmt.distance(listing.distance_km || 0)}</span>
          <span class="meta-pill">🚛 ${Fmt.currency(listing.delivery_cost || 0)}</span>
        </div>
        <div class="price-row">
          <span class="price">${Fmt.currency(listing.price)}</span>
          <span class="unit">/${listing.unit}</span>
          ${savePercent > 0 ? `<span class="save">↓ ${savePercent}% off</span>` : ''}
        </div>
        <div class="card-actions">
          <button class="btn btn-outline btn-sm" onclick="event.stopPropagation(); addToCartFromCard('${listing.id}')">+ Cart</button>
          <button class="btn btn-primary btn-sm" onclick="event.stopPropagation(); window.location.href='product.html?id=${listing.id}'">View</button>
        </div>
      </div>
    </div>`;
}

/* ── Add to cart (quick, from card) ── */
function addToCartFromCard(id) {
  const cart = JSON.parse(localStorage.getItem('bx_cart') || '[]');
  const ex   = cart.find(i => i.listing_id === id);
  if (ex) ex.qty++; else cart.push({ listing_id: id, qty: 1, price: 0, name: 'Item', unit: 'unit' });
  localStorage.setItem('bx_cart', JSON.stringify(cart));
  if (typeof Cart !== 'undefined') Cart.updateBadge();
  Toast.show('Added to cart!', 'success');
}
