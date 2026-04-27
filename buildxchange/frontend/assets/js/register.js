/* ============================================
   BuildXchange — register.js
   All registration page logic
   Depends on: utils.js, auth.js, api.js
   ============================================ */

/* ── State ── */
let currentRole = 'buyer';
let registrationData = {};

/* ── Role field templates ── */
const ROLE_FIELDS = {
  buyer: `
    <hr class="section-divider">
    <h4 class="text-sm font-semibold" style="color:var(--gray-600);margin-bottom:var(--space-4)">
      Construction Site <span class="text-muted font-medium">(optional)</span>
    </h4>
    <div class="form-group">
      <label class="form-label">Site Name</label>
      <input type="text" id="f-site-name" class="form-control" placeholder="e.g. Baner Residential Project">
    </div>
    <div class="form-group">
      <label class="form-label">Site Address</label>
      <input type="text" id="f-site-address" class="form-control" placeholder="Start typing or click Map">
      <input type="hidden" id="f-site-lat">
      <input type="hidden" id="f-site-lng">
    </div>
    <div class="form-group">
      <label class="form-label">Construction Type</label>
      <div class="flex gap-4" style="margin-top:4px;flex-wrap:wrap">
        <label class="check-item"><input type="radio" name="construction_type" value="residential" checked> Residential</label>
        <label class="check-item"><input type="radio" name="construction_type" value="commercial"> Commercial</label>
        <label class="check-item"><input type="radio" name="construction_type" value="industrial"> Industrial</label>
      </div>
    </div>`,

  seller: `
    <hr class="section-divider">
    <h4 class="text-sm font-semibold" style="color:var(--gray-600);margin-bottom:var(--space-4)">Business Details</h4>
    <div class="form-grid">
      <div class="form-group">
        <label class="form-label">Business Name <span class="required">*</span></label>
        <input type="text" id="f-enterprise-name" class="form-control" placeholder="Sharma Building Materials">
      </div>
      <div class="form-group">
        <label class="form-label">GST Number</label>
        <input type="text" id="f-gst" class="form-control" placeholder="27XXXXX1234Z5">
      </div>
    </div>
    <div class="form-group">
      <label class="form-label">Business Address <span class="required">*</span></label>
      <input type="text" id="f-biz-address" class="form-control" placeholder="Start typing or click Map">
      <input type="hidden" id="f-biz-lat">
      <input type="hidden" id="f-biz-lng">
    </div>
    <div class="form-group">
      <label class="form-label">Materials You Sell</label>
      <div class="flex gap-2" style="flex-wrap:wrap;margin-top:4px">
        ${['Cement', 'Sand', 'Steel', 'Bricks', 'Plumbing', 'Electrical', 'Paint', 'Glass'].map(m =>
    `<label class="check-item" style="background:var(--gray-50);padding:5px 10px;border-radius:20px;border:1px solid var(--border)">
            <input type="checkbox" name="material_types" value="${m.toLowerCase()}"> ${m}
          </label>`).join('')}
      </div>
    </div>`,

  surplus_seller: `
    <hr class="section-divider">
    <h4 class="text-sm font-semibold" style="color:var(--gray-600);margin-bottom:var(--space-4)">Construction Site Details</h4>
    <div class="form-group">
      <label class="form-label">Site Name <span class="required">*</span></label>
      <input type="text" id="f-ss-site-name" class="form-control" placeholder="e.g. Kothrud Residential Complex">
    </div>
    <div class="form-group">
      <label class="form-label">Site Address <span class="required">*</span></label>
      <input type="text" id="f-ss-site-address" class="form-control" placeholder="Start typing or click Map">
      <input type="hidden" id="f-ss-lat">
      <input type="hidden" id="f-ss-lng">
    </div>
    <div class="form-group">
      <label class="form-label">Project Completion Stage</label>
      <select id="f-completion" class="form-control">
        <option value="foundation">Foundation</option>
        <option value="structure">Structure</option>
        <option value="finishing">Finishing</option>
        <option value="completed">Completed</option>
      </select>
    </div>`,

  transporter: `
    <hr class="section-divider">
    <h4 class="text-sm font-semibold" style="color:var(--gray-600);margin-bottom:var(--space-4)">Vehicle Details</h4>
    <div class="form-grid">
      <div class="form-group">
        <label class="form-label">Vehicle Type <span class="required">*</span></label>
        <select id="f-vehicle-type" class="form-control">
          <option value="">Select type</option>
          <option value="mini_truck">Mini Truck (1 ton)</option>
          <option value="pickup">Pickup Van</option>
          <option value="medium_truck">Medium Truck (5 ton)</option>
          <option value="heavy_truck">Heavy Truck (10+ ton)</option>
        </select>
      </div>
      <div class="form-group">
        <label class="form-label">Vehicle Number <span class="required">*</span></label>
        <input type="text" id="f-vehicle-number" class="form-control" placeholder="MH12 AB 1234">
      </div>
    </div>
    <div class="form-group">
      <label class="form-label">Load Capacity (kg)</label>
      <input type="number" id="f-capacity" class="form-control" placeholder="1000">
    </div>
    <div class="form-group">
      <label class="form-label">Base Location</label>
      <input type="text" id="f-transporter-address" class="form-control" placeholder="Start typing or click Map">
      <input type="hidden" id="f-transporter-lat">
      <input type="hidden" id="f-transporter-lng">
    </div>`,
};

/* ── Role address field mapping ── */
const ROLE_ADDRESS_FIELDS = {
  buyer: { inputId: 'f-site-address', latId: 'f-site-lat', lngId: 'f-site-lng', title: 'Select Construction Site' },
  seller: { inputId: 'f-biz-address', latId: 'f-biz-lat', lngId: 'f-biz-lng', title: 'Select Business Location' },
  surplus_seller: { inputId: 'f-ss-site-address', latId: 'f-ss-lat', lngId: 'f-ss-lng', title: 'Select Construction Site' },
  transporter: { inputId: 'f-transporter-address', latId: 'f-transporter-lat', lngId: 'f-transporter-lng', title: 'Select Operating Location' },
};

/* ── Select role ── */
function selectRole(role, el) {
  currentRole = role;
  document.querySelectorAll('.role-tab').forEach(t => t.classList.remove('active'));
  if (el) el.classList.add('active');
}

/* ── Step navigation ── */
function setStep(n) {
  document.getElementById('reg-step-1').style.display = n === 1 ? '' : 'none';
  document.getElementById('reg-step-2').style.display = n === 2 ? '' : 'none';
  document.getElementById('reg-step-3').style.display = n === 3 ? '' : 'none';
  document.querySelectorAll('.step').forEach(s => {
    const sn = parseInt(s.dataset.step);
    s.classList.toggle('active', sn === n);
    s.classList.toggle('done', sn < n);
  });
}

/* ── Step 1 → Step 2 ── */
function goStep2() {
  const name = document.getElementById('f-name').value.trim();
  const email = document.getElementById('f-email').value.trim();
  const phone = document.getElementById('f-phone').value.trim();
  const password = document.getElementById('f-password').value;
  const confirm = document.getElementById('f-confirm').value;

  if (!name) return Toast.show('Please enter your full name', 'error');
  if (!email.includes('@')) return Toast.show('Please enter a valid email address', 'error');
  if (!phone) return Toast.show('Please enter your phone number', 'error');
  if (password.length < 8) return Toast.show('Password must be at least 8 characters', 'error');
  if (password !== confirm) return Toast.show('Passwords do not match', 'error');

  // Render role-specific fields
  document.getElementById('role-fields-area').innerHTML = ROLE_FIELDS[currentRole] || '';
  setStep(2);

  // Attach address field map button after DOM update
  const af = ROLE_ADDRESS_FIELDS[currentRole];
  if (af) {
    const tryAttach = () => {
      if (typeof addressField === 'function' && document.getElementById(af.inputId)) {
        addressField(af.inputId, af.latId, af.lngId, af.title);
      } else {
        setTimeout(tryAttach, 150);
      }
    };
    tryAttach();
  }
}

function backToStep1() {
  setStep(1);
  document.getElementById('email-verified-badge').style.display = 'none';
}

/* ── Step 2 validation ── */
function validateStep2() {
  switch (currentRole) {
    case 'seller':
      if (!document.getElementById('f-enterprise-name')?.value.trim())
        return Toast.show('Please enter your business name', 'error'), false;
      if (!document.getElementById('f-biz-address')?.value.trim())
        return Toast.show('Please select your business address', 'error'), false;
      break;
    case 'surplus_seller':
      if (!document.getElementById('f-ss-site-name')?.value.trim())
        return Toast.show('Please enter your site name', 'error'), false;
      if (!document.getElementById('f-ss-site-address')?.value.trim())
        return Toast.show('Please select site address on the map', 'error'), false;
      break;
    case 'transporter':
      if (!document.getElementById('f-vehicle-type')?.value)
        return Toast.show('Please select your vehicle type', 'error'), false;
      if (!document.getElementById('f-vehicle-number')?.value.trim())
        return Toast.show('Please enter your vehicle number', 'error'), false;
      break;
  }
  return true;
}

/* ── Collect all form data ── */
function collectFormData() {
  const base = {
    role: currentRole,
    name: document.getElementById('f-name').value.trim(),
    email: document.getElementById('f-email').value.trim(),
    phone: document.getElementById('f-phone').value.trim(),
    password: document.getElementById('f-password').value,
  };

  const roleData = {
    buyer: () => ({
      site_name: document.getElementById('f-site-name')?.value.trim(),
      site_address: document.getElementById('f-site-address')?.value.trim(),
      lat: document.getElementById('f-site-lat')?.value || null,
      lng: document.getElementById('f-site-lng')?.value || null,
      construction_type: document.querySelector('[name="construction_type"]:checked')?.value,
    }),
    seller: () => ({
      enterprise_name: document.getElementById('f-enterprise-name')?.value.trim(),
      enterprise_address: document.getElementById('f-biz-address')?.value.trim(),
      gst_number: document.getElementById('f-gst')?.value.trim(),
      lat: document.getElementById('f-biz-lat')?.value || null,
      lng: document.getElementById('f-biz-lng')?.value || null,
      material_types: [...document.querySelectorAll('[name="material_types"]:checked')].map(c => c.value),
    }),
    surplus_seller: () => ({
      site_name: document.getElementById('f-ss-site-name')?.value.trim(),
      site_address: document.getElementById('f-ss-site-address')?.value.trim(),
      lat: document.getElementById('f-ss-lat')?.value || null,
      lng: document.getElementById('f-ss-lng')?.value || null,
      completion_stage: document.getElementById('f-completion')?.value,
    }),
    transporter: () => ({
      vehicle_type: document.getElementById('f-vehicle-type')?.value,
      vehicle_number: document.getElementById('f-vehicle-number')?.value.trim(),
      capacity_kg: document.getElementById('f-capacity')?.value,
      lat: document.getElementById('f-transporter-lat')?.value || null,
      lng: document.getElementById('f-transporter-lng')?.value || null,
      operating_area: document.getElementById('f-transporter-address')?.value.trim(),
    }),
  };

  return { ...base, ...(roleData[currentRole]?.() || {}) };
}

/* ── Step 2 → Step 3 (send OTP) ── */
async function goStep3() {
  if (!validateStep2()) return;

  const btn = document.getElementById('btn-send-otp');
  Form.setLoading('btn-send-otp', true);

  try {
    // Collect data first
    registrationData = collectFormData();

    // --- SMART GEOCODING ---
    // If we have an address but no coordinates, try to find them before proceeding
    const roleMap = {
      buyer: { addr: registrationData.site_address, latId: 'f-site-lat', lngId: 'f-site-lng' },
      seller: { addr: registrationData.enterprise_address, latId: 'f-biz-lat', lngId: 'f-biz-lng' },
      surplus_seller: { addr: registrationData.site_address, latId: 'f-ss-lat', lngId: 'f-ss-lng' },
      transporter: { addr: registrationData.operating_area, latId: 'f-transporter-lat', lngId: 'f-transporter-lng' }
    };

    const target = roleMap[currentRole];
    if (target && target.addr && (!registrationData.lat || !registrationData.lng)) {
      try {
        const geo = await Maps.geocode(target.addr + ', India');
        registrationData.lat = geo.lat;
        registrationData.lng = geo.lng;
        // Update hidden fields just in case
        if (document.getElementById(target.latId)) document.getElementById(target.latId).value = geo.lat;
        if (document.getElementById(target.lngId)) document.getElementById(target.lngId).value = geo.lng;
      } catch (e) {
        console.warn('Geocoding failed during registration:', e);
        // We proceed anyway with null coordinates rather than blocking user, 
        // unless it's a role that strictly requires location (like seller/transporter)
        if (currentRole !== 'buyer') {
          Toast.show('Please select a precise location on the map for your business.', 'error');
          Form.setLoading('btn-send-otp', false);
          return;
        }
      }
    }

    const email = registrationData.email;
    await EmailOTP.send(email);
    setStep(3);
    document.getElementById('step3-email').textContent = email;

    setTimeout(() => {
      EmailOTP.openModal(email, async (verifyData) => {
        await completeRegistration(verifyData.token);
      });
    }, 300);
  } catch (err) {
    Toast.show(err.message || 'Could not send verification email', 'error');
  } finally {
    Form.setLoading('btn-send-otp', false);
  }
}

/* ── Complete registration after OTP ── */
async function completeRegistration(verifyToken) {
  try {
    const payload = { ...registrationData, email_verified: true, verify_token: verifyToken };
    const res = await API.auth.register(payload);
    Auth.setSession(res.token, res.user);
    Toast.show('Account created! Welcome to BuildXchange 🎉', 'success');

    const DASH_MAP = {
      seller: '../dashboards/seller.html',
      buyer: '../dashboards/buyer.html',
      transporter: '../dashboards/transporter.html',
      surplus_seller: '../dashboards/surplus-seller.html',
    };
    setTimeout(() => { window.location.href = DASH_MAP[res.user.role] || '../index.html'; }, 1200);
  } catch (err) {
    Toast.show(err.message || 'Registration failed. Please try again.', 'error');
    setStep(1);
  }
}

/* ── Password strength meter ── */
function initPasswordStrength() {
  const input = document.getElementById('f-password');
  const meter = document.getElementById('pwd-strength');
  if (!input || !meter) return;

  input.addEventListener('input', () => {
    const val = input.value;
    if (!val) { meter.style.display = 'none'; return; }
    meter.style.display = '';

    let score = 0;
    if (val.length >= 8) score++;
    if (val.length >= 12) score++;
    if (/[A-Z]/.test(val) && /[a-z]/.test(val)) score++;
    if (/[0-9]/.test(val)) score++;
    if (/[^A-Za-z0-9]/.test(val)) score++;
    score = Math.min(score, 4);

    const COLORS = ['#C0392B', '#D4500A', '#C0912B', '#1E6B45'];
    const LABELS = ['Too weak', 'Weak', 'Good', 'Strong'];

    meter.querySelectorAll('.pwd-bar').forEach((b, i) => {
      b.style.background = i < score ? COLORS[score - 1] : 'var(--border)';
    });
    const lbl = document.getElementById('pwd-strength-label');
    lbl.textContent = LABELS[score - 1] || '';
    lbl.style.color = COLORS[score - 1] || 'var(--text-muted)';
  });
}

/* ── Init ── */
document.addEventListener('DOMContentLoaded', () => {
  Auth.redirectIfLoggedIn();
  initPasswordStrength();

  // Pre-select role from URL
  const roleParam = Params.get('role');
  if (roleParam) {
    const el = document.querySelector(`[data-role="${roleParam}"]`);
    if (el) selectRole(roleParam, el);
  }
});
