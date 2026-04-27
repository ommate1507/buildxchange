/* ============================================
   BuildXchange — cart.js
   Cart management with localStorage persistence
   ============================================ */

const Cart = (() => {
  const KEY = 'bx_cart';

  function getItems() { return JSON.parse(localStorage.getItem(KEY) || '[]'); }
  function save(items) { localStorage.setItem(KEY, JSON.stringify(items)); updateBadge(); }

  function addItem(listing, qty = 1) {
    const items = getItems();
    const existing = items.find(i => i.listing_id === listing.id);
    if (existing) {
      existing.qty = Math.min(existing.qty + qty, listing.quantity);
    } else {
      items.push({
        listing_id:    listing.id,
        name:          listing.name,
        price:         listing.price,
        unit:          listing.unit,
        condition:     listing.condition,
        seller_name:   listing.seller_name,
        image_url:     listing.image_urls?.[0] || null,
        qty,
        max_qty: listing.quantity,
      });
    }
    save(items);
    Toast.show('Added to cart', 'success');
  }

  function removeItem(listingId) {
    save(getItems().filter(i => i.listing_id !== listingId));
  }

  function updateQty(listingId, qty) {
    const items = getItems();
    const item  = items.find(i => i.listing_id === listingId);
    if (item) {
      if (qty <= 0) { removeItem(listingId); return; }
      item.qty = Math.min(qty, item.max_qty);
      save(items);
    }
  }

  function clear() { save([]); }

  function getCount()   { return getItems().reduce((s, i) => s + (i.qty || 1), 0); }
  function getSubtotal(){ return getItems().reduce((s, i) => s + i.price * (i.qty || 1), 0); }

  function updateBadge() {
    const el = document.getElementById('cart-count');
    if (el) el.textContent = getCount();
  }

  // Render cart items into a container element
  function renderItems(containerId, onUpdate) {
    const container = document.getElementById(containerId);
    if (!container) return;
    const items = getItems();

    if (items.length === 0) {
      container.innerHTML = `
        <div style="text-align:center;padding:48px 24px;color:var(--ink-3)">
          <div style="font-size:48px;margin-bottom:12px">🛒</div>
          <p>Your cart is empty</p>
          <a href="/pages/listings.html" class="btn btn-primary btn-sm" style="margin-top:14px">Browse Materials</a>
        </div>`;
      return;
    }

    container.innerHTML = items.map(item => `
      <div class="cart-item card card-padded" style="display:flex;gap:14px;margin-bottom:12px;align-items:flex-start">
        <div style="width:68px;height:68px;background:var(--surface);border-radius:var(--r-md);display:flex;align-items:center;justify-content:center;font-size:28px;flex-shrink:0">
          ${item.image_url ? `<img src="${item.image_url}" style="width:100%;height:100%;object-fit:cover;border-radius:var(--r-md)">` : '🏗️'}
        </div>
        <div style="flex:1;min-width:0">
          <div style="font-size:14px;font-weight:600;color:var(--ink);margin-bottom:2px">${item.name}</div>
          <div style="font-size:12px;color:var(--ink-3);margin-bottom:8px">${item.seller_name}</div>
          <div style="display:flex;align-items:center;gap:12px">
            <span style="font-family:var(--font-display);font-size:16px;font-weight:700;color:var(--orange)">₹${(item.price * item.qty).toLocaleString('en-IN')}</span>
            <span style="font-size:11px;color:var(--ink-3)">₹${item.price.toLocaleString('en-IN')}/${item.unit}</span>
          </div>
        </div>
        <div style="display:flex;align-items:center;gap:8px">
          <button class="btn btn-outline btn-sm" onclick="Cart.updateQty('${item.listing_id}', ${item.qty - 1}); Cart.renderItems('${containerId}', null); ${onUpdate ? onUpdate + '()' : ''}">−</button>
          <span style="font-size:14px;font-weight:500;min-width:24px;text-align:center">${item.qty}</span>
          <button class="btn btn-outline btn-sm" onclick="Cart.updateQty('${item.listing_id}', ${item.qty + 1}); Cart.renderItems('${containerId}', null); ${onUpdate ? onUpdate + '()' : ''}">+</button>
          <button class="btn btn-ghost btn-sm" style="color:var(--danger)" onclick="Cart.removeItem('${item.listing_id}'); Cart.renderItems('${containerId}', null); ${onUpdate ? onUpdate + '()' : ''}">✕</button>
        </div>
      </div>
    `).join('');
  }

  return { getItems, addItem, removeItem, updateQty, clear, getCount, getSubtotal, renderItems, updateBadge };
})();
