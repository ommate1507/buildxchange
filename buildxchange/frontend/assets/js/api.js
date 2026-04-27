/* ============================================================
   BuildXchange — api.js  (v3 — FIXED)
   All API calls go through Auth.apiFetch which:
   - Always adds Authorization: Bearer <token>
   - Handles 401 → redirects to login automatically
   - Throws meaningful errors on failure

   FIXES:
   1. Header merging bug — custom headers now properly override
   2. Payment methods updated: Razorpay → Cashfree
   3. Removed redundant BACKEND const (uses Auth's BACKEND)
   ============================================================ */

const API = (() => {

  const host = window.location.hostname === '127.0.0.1' ? '127.0.0.1' : 'localhost';
  const BASE = `http://${host}:8000/api`;

  /* ── Generic request (public — no auth needed) ── */
  async function publicRequest(path, options = {}) {
    // Build headers: start with defaults, then merge custom
    const defaultHeaders = {
      'Content-Type': 'application/json',
      'Accept':       'application/json',
    };

    // Custom headers override defaults
    const mergedHeaders = { ...defaultHeaders, ...(options.headers || {}) };

    let response;
    try {
      response = await fetch(`${BASE}${path}`, {
        ...options,
        headers: mergedHeaders,  // merged headers always win
      });
    } catch(e) {
      throw new Error('Cannot reach server on port 8000. Is the backend running?');
    }

    const text = await response.text();
    let data;
    try { data = JSON.parse(text); } catch { data = { detail: text }; }

    if (!response.ok) {
      let errorMsg = `Error ${response.status}`;
      if (data?.detail) {
        if (Array.isArray(data.detail)) {
          errorMsg = data.detail.map(d => d.msg).join(', ');
        } else {
          errorMsg = data.detail;
        }
      } else if (data?.message) {
        errorMsg = data.message;
      }
      throw new Error(errorMsg);
    }
    return data;
  }

  /* ── Authenticated request (uses Auth.apiFetch) ── */
  function authRequest(path, options = {}) {
    return Auth.apiFetch(path, options);
  }

  /* ── Auth endpoints ── */
  const auth = {
    login: (email, password) => {
      const form = new URLSearchParams();
      form.append('username', email);
      form.append('password', password);
      // IMPORTANT: We pass Content-Type as custom header —
      // publicRequest will merge it to override the default application/json
      return publicRequest('/auth/login', {
        method:  'POST',
        headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
        body:    form,
      });
    },

    register: (payload) => publicRequest('/auth/register', {
      method: 'POST',
      body:   JSON.stringify(payload),
    }),

    sendEmailOTP: (email) => publicRequest('/auth/email-otp/send', {
      method: 'POST',
      body:   JSON.stringify({ email }),
    }),

    verifyEmailOTP: (email, otp) => publicRequest('/auth/email-otp/verify', {
      method: 'POST',
      body:   JSON.stringify({ email, otp }),
    }),

    me:       ()        => authRequest('/auth/me'),
    updateMe: (payload) => authRequest('/auth/me', {
      method: 'PUT',
      body:   JSON.stringify(payload),
    }),

    changePassword: (current_password, new_password) => authRequest('/auth/change-password', {
      method: 'POST',
      body:   JSON.stringify({ current_password, new_password }),
    }),

    forgotPassword: (email) => publicRequest('/auth/forgot-password', {
      method: 'POST',
      body:   JSON.stringify({ email }),
    }),

    resetPassword: (email, otp, password) => publicRequest('/auth/reset-password', {
      method: 'POST',
      body:   JSON.stringify({ email, otp, password }),
    }),
  };

  /* ── Listings ── */
  const listings = {
    getAll: (params = {}) => {
      const qs = new URLSearchParams(
        Object.fromEntries(Object.entries(params).filter(([,v]) => v != null))
      ).toString();
      return publicRequest('/listings' + (qs ? '?' + qs : ''));
    },

    getMine: () => authRequest('/listings/mine'),

    getOne: (id, lat, lng) => {
      const qs = [lat && `lat=${lat}`, lng && `lng=${lng}`].filter(Boolean).join('&');
      return publicRequest('/listings/' + id + (qs ? '?' + qs : ''));
    },

    create: (payload) => authRequest('/listings', {
      method: 'POST',
      body:   JSON.stringify(payload),
    }),

    update: (id, payload) => authRequest('/listings/' + id, {
      method: 'PUT',
      body:   JSON.stringify(payload),
    }),

    delete: (id) => authRequest('/listings/' + id, { method: 'DELETE' }),

    uploadImages: async (id, files) => {
      const token = Auth.getToken();
      const form  = new FormData();
      files.forEach(f => form.append('images', f));
      let response;
      try {
        response = await fetch(`${BASE}/listings/${id}/images`, {
          method:  'POST',
          headers: token ? { Authorization: `Bearer ${token}` } : {},
          body:    form,
          // NOTE: Don't set Content-Type — browser sets it with boundary for FormData
        });
      } catch(e) {
        throw new Error('Cannot reach server.');
      }
      if (response.status === 401) { Auth.clearSession(); Auth.logout(); }
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data?.detail || 'Upload failed');
      return data;
    },
  };

  /* ── Orders ── */
  const orders = {
    getMine:      ()       => authRequest('/orders/mine'),
    getForSeller: ()       => authRequest('/orders/seller'),
    getOne:       (id)     => authRequest('/orders/' + id),
    track:        (id)     => authRequest('/orders/' + id + '/track'),
    create:       (p)      => authRequest('/orders', { method: 'POST', body: JSON.stringify(p) }),
    updateStatus: (id, st) => authRequest('/orders/' + id + '/status', {
      method: 'PUT',
      body:   JSON.stringify({ status: st }),
    }),
  };

  /* ── Sites ── */
  const sites = {
    getMine:  ()     => authRequest('/sites/mine'),
    create:   (p)    => authRequest('/sites', { method: 'POST', body: JSON.stringify(p) }),
    update:   (id,p) => authRequest('/sites/' + id, { method: 'PUT', body: JSON.stringify(p) }),
    delete:   (id)   => authRequest('/sites/' + id, { method: 'DELETE' }),
  };

  /* ── Categories ── */
  const categories = {
    getAll: () => publicRequest('/categories'),
  };

  /* ── Analytics ── */
  const analytics = {
    getSummary:    () => authRequest('/analytics/summary'),
    getTopProducts:() => authRequest('/analytics/top-products'),
    getRevenue:    (period) => authRequest('/analytics/revenue?period=' + (period || 'monthly')),
  };

  /* ── Transport ── */
  const transport = {
    getRequests:      ()     => authRequest('/transport/requests'),
    acceptDelivery:   (id)   => authRequest('/transport/deliveries/' + id + '/accept', { method: 'POST' }),
    getMyDeliveries:  ()     => authRequest('/transport/deliveries/mine'),
    updateStatus:     (id,s) => authRequest('/transport/deliveries/' + id + '/status', {
      method: 'PUT',
      body:   JSON.stringify({ status: s }),
    }),
    getQuote:         (p)    => publicRequest('/transport/quote', { method: 'POST', body: JSON.stringify(p) }),
    setAvailability:  (av)   => authRequest('/transport/availability', {
      method: 'PUT',
      body:   JSON.stringify({ available: av }),
    }),
  };

  /* ── Payments (Cashfree) ── */
  const payments = {
    createCashfreeOrder: (order_id) => authRequest('/payments/cashfree/create', {
      method: 'POST',
      body:   JSON.stringify({ order_id }),
    }),
    verifyCashfreePayment: (order_id, cf_order_id) => authRequest('/payments/cashfree/verify', {
      method: 'POST',
      body:   JSON.stringify({ order_id, cf_order_id }),
    }),
    // Legacy aliases
    verify: (p) => authRequest('/payments/verify', {
      method: 'POST',
      body:   JSON.stringify(p),
    }),
  };

  /* ── AI ── */
  const ai = {
    recommend:       (listing_id, lat, lng) => publicRequest(
      `/ai/recommend?listing_id=${listing_id}&buyer_lat=${lat||18.52}&buyer_lng=${lng||73.85}`
    ),
    smartSearch:     (q, lat, lng) => publicRequest(
      `/ai/smart-search?q=${encodeURIComponent(q)}&lat=${lat||18.52}&lng=${lng||73.85}`
    ),
    priceSuggestion: (category, condition) => publicRequest(
      `/ai/price-suggestion?category=${category}&condition=${condition||'new'}`
    ),
  };

  return { auth, listings, orders, sites, categories, analytics, transport, payments, ai };

})();
