# BuildXchange 🏗️

**India's circular economy marketplace for construction materials.**

---

## Directory Structure

```
buildxchange/
├── frontend/                   ← HTML/CSS/JS frontend
│   ├── index.html              ← Landing page
│   ├── assets/
│   │   ├── css/
│   │   │   ├── base.css        ← Variables, reset, typography
│   │   │   ├── components.css  ← Buttons, cards, forms, badges, sidebar
│   │   │   └── layout.css      ← Hero, grids, filter sidebar, auth pages
│   │   └── js/
│   │       ├── api.js          ← All fetch() calls to backend
│   │       ├── auth.js         ← Token management, route guards
│   │       ├── cart.js         ← Cart with localStorage persistence
│   │       └── utils.js        ← Toast, formatters, loadComponent, Maps
│   ├── components/
│   │   ├── navbar.html         ← Shared top navbar
│   │   └── footer.html         ← Shared footer
│   ├── pages/
│   │   ├── listings.html       ← Browse + filter materials
│   │   ├── product.html        ← Product detail + AI recommendations
│   │   ├── register.html       ← Role-selector registration
│   │   ├── login.html          ← Login with password or OTP
│   │   ├── checkout.html       ← 3-step checkout
│   │   └── track.html          ← Order tracking timeline + map
│   └── dashboards/
│       ├── seller.html         ← Seller dashboard
│       ├── buyer.html          ← Buyer dashboard
│       ├── surplus-seller.html ← Site manager / surplus seller
│       └── transporter.html    ← Transporter delivery management
│
├── backend/                    ← Node.js + Express API
│   ├── server.js               ← Express app entry point
│   ├── package.json
│   ├── .env.example            ← Copy to .env and fill in values
│   ├── config/
│   │   ├── db.js               ← PostgreSQL pool + query helpers
│   │   └── migrate.js          ← Run once to create all tables
│   ├── middleware/
│   │   ├── auth.js             ← JWT verify + role guard
│   │   └── errorHandler.js
│   └── routes/
│       ├── auth.js             ← /api/auth/*
│       ├── listings.js         ← /api/listings/*
│       ├── orders.js           ← /api/orders/*
│       ├── transport.js        ← /api/transport/*
│       ├── sites.js            ← /api/sites/*
│       ├── categories.js       ← /api/categories
│       ├── payments.js         ← /api/payments/*
│       ├── analytics.js        ← /api/analytics/*
│       └── ai.js               ← /api/ai/*
│
└── ai-service/                 ← Python FastAPI AI microservice
    ├── main.py                 ← Recommendation engine
    └── requirements.txt
```

---

## Quick Start

### 1. Prerequisites
- Node.js 18+
- PostgreSQL 14+
- Python 3.10+ (for AI service)
- A free [Google Maps API key](https://console.cloud.google.com)

### 2. Backend Setup

```bash
cd backend
cp .env.example .env        # Fill in your DB credentials, keys
npm install
node config/migrate.js      # Creates all tables + seeds categories
npm run dev                 # Starts on port 4000
```

### 3. Frontend Setup

The frontend is pure HTML/CSS/JS — no build step needed.

```bash
# Option A — VS Code Live Server (recommended)
# Install "Live Server" extension, right-click index.html → Open with Live Server

# Option B — Python simple server
cd frontend
python3 -m http.server 3000

# Option C — Node http-server
npx http-server frontend -p 3000
```

Open http://localhost:3000

### 4. Google Maps

Replace `YOUR_GOOGLE_MAPS_KEY` in these files:
- `pages/product.html`
- `pages/register.html`
- `pages/checkout.html`
- `pages/track.html`

Enable these APIs in Google Cloud Console:
- Maps JavaScript API
- Directions API
- Geocoding API

### 5. AI Service (optional)

```bash
cd ai-service
pip install -r requirements.txt
cp ../backend/.env.example .env   # reuse DB credentials
uvicorn main:app --port 5001 --reload
```

If the AI service is not running, the backend falls back to a simpler SQL-based recommendation.

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | /api/auth/register | Register (all roles) |
| POST | /api/auth/login | Email + password login |
| POST | /api/auth/otp/send | Send OTP to phone |
| POST | /api/auth/otp/verify | Verify OTP, get token |
| GET  | /api/auth/me | Get current user |
| GET  | /api/listings | Search listings (filters: q, category, condition, price_max, distance_max, sort) |
| GET  | /api/listings/mine | Seller's own listings |
| GET  | /api/listings/:id | Product detail |
| POST | /api/listings | Create listing |
| PUT  | /api/listings/:id | Update listing |
| DELETE | /api/listings/:id | Delete listing |
| POST | /api/listings/:id/images | Upload product images |
| POST | /api/orders | Place order |
| GET  | /api/orders/mine | Buyer's orders |
| GET  | /api/orders/seller | Seller's received orders |
| GET  | /api/orders/:id/track | Order tracking |
| PUT  | /api/orders/:id/status | Update order status |
| POST | /api/transport/quote | Get delivery cost estimate |
| GET  | /api/transport/requests | Available delivery jobs (transporter) |
| POST | /api/transport/deliveries/:id/accept | Accept delivery |
| GET  | /api/sites/mine | Buyer's construction sites |
| POST | /api/sites | Add site |
| POST | /api/payments/razorpay/create | Create Razorpay order |
| POST | /api/payments/verify | Verify payment signature |
| GET  | /api/analytics/summary | Seller stats |
| GET  | /api/ai/recommend | AI-ranked alternatives |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | HTML5, CSS3, Vanilla JS |
| Backend | Node.js, Express.js |
| Database | PostgreSQL + PostGIS |
| Auth | JWT + Twilio OTP |
| Payments | Razorpay |
| Maps | Google Maps Platform |
| File Storage | AWS S3 |
| AI Service | Python, FastAPI |
| Deployment | Any VPS / Railway / Render |

---

## Environment Variables

See `backend/.env.example` for all required variables.
Minimum required to run locally:
- `DB_HOST`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`
- `JWT_SECRET` (any long random string)

Everything else (Razorpay, Twilio, AWS) is optional during development.
