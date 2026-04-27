/* ============================================================
   BuildXchange — auth.js
   Centralized authentication + session management.
   ============================================================ */

const host = window.location.hostname === '127.0.0.1' ? '127.0.0.1' : 'localhost';
const BACKEND = `http://${host}:8000/api`;

const Auth = (() => {

  const TOKEN_KEY = 'bx_token';
  const USER_KEY  = 'bx_user';

  function getToken() {
    return localStorage.getItem(TOKEN_KEY) || null;
  }

  function getUser() {
    try {
      const raw = localStorage.getItem(USER_KEY);
      return raw ? JSON.parse(raw) : null;
    } catch {
      return null;
    }
  }

  function setSession(token, user) {
    if (token) localStorage.setItem(TOKEN_KEY, token);
    if (user)  localStorage.setItem(USER_KEY, JSON.stringify(user));
  }

  function clearSession() {
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(USER_KEY);
  }

  function isLoggedIn() {
    const token = getToken();
    const user  = getUser();
    if (!token || !user) return false;
    try {
      const parts = token.split('.');
      if (parts.length !== 3) return false;
      const payload = JSON.parse(atob(parts[1]));
      const now = Math.floor(Date.now() / 1000);
      if (payload.exp && payload.exp < now) {
        clearSession();
        return false;
      }
      return true;
    } catch {
      return !!token;
    }
  }

  function redirectIfLoggedIn() {
    if (!isLoggedIn()) return;
    const user = getUser();
    if (user) goToDashboard(user.role);
  }

  function requireAuth(allowedRoles) {
    if (!isLoggedIn()) { _goToLogin(); return null; }
    const user = getUser();
    if (!user) { _goToLogin(); return null; }
    if (allowedRoles && allowedRoles.length > 0) {
      if (!allowedRoles.includes(user.role) && user.role !== 'admin') {
        goToDashboard(user.role);
        return null;
      }
    }
    return user;
  }

  function goToDashboard(role) {
    const base = _isSubpage() ? '../dashboards/' : 'dashboards/';
    const MAP = {
      buyer: 'buyer.html', seller: 'seller.html',
      surplus_seller: 'surplus-seller.html',
      transporter: 'transporter.html', admin: 'seller.html',
    };
    window.location.href = base + (MAP[role] || 'buyer.html');
  }

  function logout() {
    clearSession();
    _goToLogin();
  }

  function _goToLogin() {
    if (window.location.pathname.includes('login.html')) return;
    const base = _isSubpage() ? '../pages/login.html' : 'pages/login.html';
    window.location.href = base;
  }

  function _isSubpage() {
    const p = window.location.pathname;
    return p.includes('/pages/') || p.includes('/dashboards/') || p.includes('/components/');
  }

  async function apiFetch(path, options = {}) {
    const token = getToken();
    const headers = {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
    };
    if (token) headers['Authorization'] = `Bearer ${token}`;
    if (options.headers) Object.assign(headers, options.headers);

    let response;
    try {
      response = await fetch(`${BACKEND}${path}`, { ...options, headers });
    } catch (e) {
      throw new Error('Cannot reach server. Make sure backend is running on port 8000.');
    }

    if (response.status === 401) {
      clearSession();
      if (!window.location.pathname.includes('login.html')) _goToLogin();
      throw new Error('Session expired. Please login again.');
    }

    const text = await response.text();
    let data;
    try { data = JSON.parse(text); } catch { data = { detail: text }; }
    if (!response.ok) throw new Error(data?.detail || data?.message || `Error ${response.status}`);
    return data;
  }

  function setLocation(lat, lng, name) {
    localStorage.setItem('bx_location', JSON.stringify({ lat, lng }));
    if (name) localStorage.setItem('bx_location_name', name);
  }

  function getLocation() {
    try { return JSON.parse(localStorage.getItem('bx_location') || 'null'); } catch { return null; }
  }

  function getLocationName() {
    return localStorage.getItem('bx_location_name') || '';
  }

  // ── ALL functions returned HERE, inside the IIFE ──
  return {
    getToken,
    getUser,
    setSession,
    clearSession,
    isLoggedIn,
    redirectIfLoggedIn,
    requireAuth,
    goToDashboard,
    logout,
    apiFetch,
    setLocation,
    getLocation,
    getLocationName,
    setUser: (user) => localStorage.setItem(USER_KEY, JSON.stringify(user)),
  };

})();
