import axios from 'axios';

const API_BASE = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';

const api = axios.create({ baseURL: API_BASE });

// Attach token to every request
api.interceptors.request.use((config) => {
  const token = localStorage.getItem('pi_token');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// On 401, clear and redirect to login
api.interceptors.response.use(
  (res) => res,
  (err) => {
    if (err.response?.status === 401) {
      localStorage.removeItem('pi_token');
      localStorage.removeItem('pi_user');
      window.location.href = '/login';
    }
    return Promise.reject(err);
  }
);

export default api;

// ── Auth ─────────────────────────────────────────────────────────────
export const authApi = {
  login: (email, password) => {
    const fd = new URLSearchParams();
    fd.append('username', email);
    fd.append('password', password);
    return api.post('/auth/login', fd, { headers: { 'Content-Type': 'application/x-www-form-urlencoded' } });
  },
  me: () => api.get('/auth/me'),
};

// ── Products ──────────────────────────────────────────────────────────
export const productsApi = {
  list: (params) => api.get('/products', { params }),
  get: (id) => api.get(`/products/${id}`),
  create: (data) => api.post('/products', data),
  update: (id, data) => api.put(`/products/${id}`, data),
  delete: (id) => api.delete(`/products/${id}`),
  scheduleSummary: () => api.get('/products/schedules/summary'),
};

// ── Prescriptions ─────────────────────────────────────────────────────
export const prescriptionsApi = {
  list: (params) => api.get('/prescriptions', { params }),
  get: (id) => api.get(`/prescriptions/${id}`),
  create: (data) => api.post('/prescriptions', data),
  summary: () => api.get('/prescriptions/flagged/summary'),
  resolveFlag: (id) => api.put(`/prescriptions/${id}/resolve-flag`),
};

// ── Batches ───────────────────────────────────────────────────────────
export const batchesApi = {
  list: (params) => api.get('/batches', { params }),
  create: (data) => api.post('/batches', data),
  update: (id, data) => api.put(`/batches/${id}`, data),
  expiringAlerts: (days) => api.get('/batches/alerts/expiring', { params: { days } }),
  expiredAlerts: () => api.get('/batches/alerts/expired'),
  searchByBatch: (batchNo) => api.get(`/batches/search/${batchNo}`),
};

// ── Customers ─────────────────────────────────────────────────────────
export const customersApi = {
  list: (params) => api.get('/customers', { params }),
  get: (id) => api.get(`/customers/${id}`),
  create: (data) => api.post('/customers', data),
  update: (id, data) => api.put(`/customers/${id}`, data),
  history: (id, params) => api.get(`/customers/${id}/history`, { params }),
  refillPrediction: (customerId, productId) => api.get(`/customers/${customerId}/refill/${productId}`),
  refillsDue: (withinDays) => api.get('/customers/refills/due', { params: { within_days: withinDays } }),
};

// ── Restock ───────────────────────────────────────────────────────────
export const restockApi = {
  list: (lookbackDays) => api.get('/restock', { params: { lookback_days: lookbackDays } }),
};

// ── Reports ───────────────────────────────────────────────────────────
export const reportsApi = {
  rxCompliancePdf: (params) => api.get('/reports/prescription-compliance/pdf', { params, responseType: 'blob' }),
  rxComplianceExcel: (params) => api.get('/reports/prescription-compliance/excel', { params, responseType: 'blob' }),
  expiryPdf: (days) => api.get('/reports/expiry/pdf', { params: { days }, responseType: 'blob' }),
  restockPdf: () => api.get('/reports/restock/pdf', { responseType: 'blob' }),
};

// ── Notifications ─────────────────────────────────────────────────────
export const notificationsApi = {
  list: (params) => api.get('/notifications', { params }),
  send: (data) => api.post('/notifications/send', data),
  sendBulkRefill: (withinDays) => api.post('/notifications/send-refill-reminders', null, { params: { within_days: withinDays } }),
};

// ── Tally ─────────────────────────────────────────────────────────────
export const tallyApi = {
  syncStock: () => api.post('/tally/sync/stock'),
  syncSales: (params) => api.post('/tally/sync/sales', null, { params }),
  syncFull: () => api.post('/tally/sync/full'),
  logs: (params) => api.get('/tally/sync/logs', { params }),
};

// ── Dashboard helper ──────────────────────────────────────────────────
export const dashboardApi = {
  health: () => axios.get('http://localhost:8000/health'),
};
