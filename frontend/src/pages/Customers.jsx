import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Plus, Search, Eye, MessageSquare, X } from 'lucide-react';
import Layout from '../components/layout/Layout';
import { customersApi, notificationsApi } from '../services/api';
import toast from 'react-hot-toast';

const TypeBadge = ({ type }) => {
  const map = { chronic: 'badge-danger', regular: 'badge-success', one_time: 'badge-neutral' };
  const label = { chronic: 'Chronic', regular: 'Regular', one_time: 'One-Time' };
  return <span className={`badge ${map[type] || 'badge-neutral'}`}>{label[type] || type}</span>;
};

export default function Customers() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [page, setPage] = useState(1);
  const [showModal, setShowModal] = useState(false);
  const [showHistory, setShowHistory] = useState(null);
  const [history, setHistory] = useState([]);
  const [refillsDue, setRefillsDue] = useState([]);
  const [activeTab, setActiveTab] = useState('all');
  const [form, setForm] = useState({
    name: '', phone: '', whatsapp_number: '', email: '', age: '', gender: 'M',
    chronic_conditions: '', customer_type: 'one_time', whatsapp_opted_in: false, sms_opted_in: false,
  });

  const load = async () => {
    setLoading(true);
    try {
      if (activeTab === 'refills') {
        const r = await customersApi.refillsDue(7);
        setRefillsDue(r.data.items || []);
        setTotal(r.data.items?.length || 0);
      } else {
        const params = { page, size: 20 };
        if (search) params.search = search;
        if (typeFilter) params.customer_type = typeFilter;
        const r = await customersApi.list(params);
        setItems(r.data.items || []);
        setTotal(r.data.total || 0);
      }
    } catch { toast.error('Failed to load customers'); }
    finally { setLoading(false); }
  };

  useEffect(() => { load(); }, [search, typeFilter, page, activeTab]);

  const viewHistory = async (c) => {
    setShowHistory(c);
    try {
      const r = await customersApi.history(c.id);
      setHistory(r.data.items || []);
    } catch { setHistory([]); }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await customersApi.create({ ...form, age: form.age ? parseInt(form.age) : null });
      toast.success('Customer added');
      setShowModal(false);
      load();
    } catch { toast.error('Failed to add customer'); }
  };

  const sendReminder = async (c) => {
    const phone = c.whatsapp_number || c.phone;
    if (!phone) return toast.error('No phone number');
    try {
      await notificationsApi.send({ customer_id: c.customer_id || c.id, message: `Hi ${c.name}, your medicine refill is due soon. Please visit us! 💊`, channel: 'whatsapp' });
      toast.success(`Reminder sent to ${c.name}`);
    } catch { toast.error('Failed to send'); }
  };

  const displayItems = activeTab === 'refills' ? refillsDue : items;

  return (
    <Layout topBarProps={{ title: 'Customer Medicine History', subtitle: 'Patient profiles, purchase history & refill reminders' }}>
      <div className="toolbar">
        {['all', 'refills'].map(t => (
          <button key={t} className={`btn btn-sm ${activeTab === t ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => { setActiveTab(t); setPage(1); }}>
            {t === 'all' ? 'All Customers' : '💊 Refills Due (7d)'}
          </button>
        ))}
        {activeTab === 'all' && (
          <>
            <select className="form-select" style={{ width: 160 }} value={typeFilter}
              onChange={e => { setTypeFilter(e.target.value); setPage(1); }}>
              <option value="">All Types</option>
              <option value="chronic">Chronic</option>
              <option value="regular">Regular</option>
              <option value="one_time">One-Time</option>
            </select>
            <div className="search-bar" style={{ flex: 1, maxWidth: 300 }}>
              <Search size={16} color="var(--text-muted)" />
              <input placeholder="Search name or phone…" value={search}
                onChange={e => { setSearch(e.target.value); setPage(1); }} />
            </div>
          </>
        )}
        <button className="btn btn-primary" onClick={() => setShowModal(true)}>
          <Plus size={16} /> Add Customer
        </button>
      </div>

      <div className="card" style={{ padding: 0 }}>
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Name</th><th>Phone</th><th>Type</th>
                <th>Conditions</th><th>Last Purchase</th>
                {activeTab === 'refills' && <th>Refill Due</th>}
                <th>WhatsApp</th><th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={8}><div className="loading"><div className="spinner" /></div></td></tr>
              ) : displayItems.length === 0 ? (
                <tr><td colSpan={8}><div className="empty-state">
                  <div className="empty-state-icon">👥</div>
                  <h3>No customers found</h3>
                </div></td></tr>
              ) : displayItems.map(c => (
                <tr key={c.id || c.customer_id}>
                  <td><div style={{ fontWeight: 600 }}>{c.name}</div></td>
                  <td style={{ color: 'var(--text-secondary)' }}>{c.phone || '—'}</td>
                  <td><TypeBadge type={c.customer_type} /></td>
                  <td style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{c.chronic_conditions || '—'}</td>
                  <td style={{ color: 'var(--text-secondary)' }}>{c.last_purchase_date || '—'}</td>
                  {activeTab === 'refills' && (
                    <td><span className="badge badge-info">{c.predicted_refill_date}</span></td>
                  )}
                  <td>
                    {c.whatsapp_opted_in
                      ? <span className="badge badge-success">Opted In</span>
                      : <span className="badge badge-neutral">No</span>}
                  </td>
                  <td style={{ display: 'flex', gap: 6 }}>
                    <button className="btn btn-sm btn-secondary" onClick={() => viewHistory(c)}><Eye size={12} /> History</button>
                    {c.whatsapp_opted_in && (
                      <button className="btn btn-sm btn-secondary" onClick={() => sendReminder(c)}><MessageSquare size={12} /></button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {activeTab === 'all' && (
          <div className="pagination">
            <button className="page-btn" disabled={page === 1} onClick={() => setPage(p => p - 1)}>‹</button>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Page {page} · {total} records</span>
            <button className="page-btn" disabled={items.length < 20} onClick={() => setPage(p => p + 1)}>›</button>
          </div>
        )}
      </div>

      {/* History Modal */}
      {showHistory && (
        <div className="modal-overlay" onClick={e => e.target === e.currentTarget && setShowHistory(null)}>
          <motion.div className="modal" style={{ maxWidth: 680 }} initial={{ scale: 0.9, opacity: 0 }} animate={{ scale: 1, opacity: 1 }}>
            <div className="modal-header">
              <div>
                <div className="modal-title">Purchase History — {showHistory.name}</div>
                <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>{showHistory.phone}</div>
              </div>
              <button className="btn btn-icon btn-secondary" onClick={() => setShowHistory(null)}><X size={18} /></button>
            </div>
            {history.length === 0 ? (
              <div className="empty-state"><p>No purchase history found.</p></div>
            ) : (
              <div className="table-container">
                <table>
                  <thead>
                    <tr><th>Date</th><th>Voucher</th><th>Drug</th><th>Schedule</th><th>Qty</th><th>Amount</th><th>Rx</th></tr>
                  </thead>
                  <tbody>
                    {history.map(s => (
                      <tr key={s.sale_id}>
                        <td>{s.sale_date}</td>
                        <td style={{ fontFamily: 'monospace', fontSize: '0.8rem' }}>{s.voucher_no || '—'}</td>
                        <td style={{ fontWeight: 500 }}>{s.product_name}</td>
                        <td>{s.schedule && <span className="badge badge-warning">{s.schedule}</span>}</td>
                        <td>{s.quantity}</td>
                        <td>₹{s.amount || '—'}</td>
                        <td>{s.prescription_present
                          ? <span className="badge badge-success">✓</span>
                          : <span className="badge badge-danger">✗</span>}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </motion.div>
        </div>
      )}

      {/* Add Customer Modal */}
      {showModal && (
        <div className="modal-overlay" onClick={e => e.target === e.currentTarget && setShowModal(false)}>
          <motion.div className="modal" initial={{ scale: 0.9, opacity: 0 }} animate={{ scale: 1, opacity: 1 }}>
            <div className="modal-header">
              <div className="modal-title">Add Customer</div>
              <button className="btn btn-icon btn-secondary" onClick={() => setShowModal(false)}><X size={18} /></button>
            </div>
            <form onSubmit={handleSubmit}>
              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Name *</label>
                  <input className="form-input" required value={form.name}
                    onChange={e => setForm(f => ({ ...f, name: e.target.value }))} />
                </div>
                <div className="form-group">
                  <label className="form-label">Phone</label>
                  <input className="form-input" value={form.phone}
                    onChange={e => setForm(f => ({ ...f, phone: e.target.value }))} />
                </div>
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">WhatsApp Number</label>
                  <input className="form-input" value={form.whatsapp_number}
                    onChange={e => setForm(f => ({ ...f, whatsapp_number: e.target.value }))} />
                </div>
                <div className="form-group">
                  <label className="form-label">Type</label>
                  <select className="form-select" value={form.customer_type}
                    onChange={e => setForm(f => ({ ...f, customer_type: e.target.value }))}>
                    <option value="one_time">One-Time</option>
                    <option value="regular">Regular</option>
                    <option value="chronic">Chronic Patient</option>
                  </select>
                </div>
              </div>
              <div className="form-group">
                <label className="form-label">Chronic Conditions (comma-separated)</label>
                <input className="form-input" placeholder="e.g. Diabetes, Hypertension, Thyroid" value={form.chronic_conditions}
                  onChange={e => setForm(f => ({ ...f, chronic_conditions: e.target.value }))} />
              </div>
              <div className="form-group" style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
                <input type="checkbox" id="wa_opt" checked={form.whatsapp_opted_in}
                  onChange={e => setForm(f => ({ ...f, whatsapp_opted_in: e.target.checked }))} />
                <label htmlFor="wa_opt" style={{ fontSize: '0.875rem', cursor: 'pointer' }}>Customer opted in for WhatsApp reminders</label>
              </div>
              <div style={{ display: 'flex', gap: '0.75rem', justifyContent: 'flex-end' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setShowModal(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary"><Plus size={15} /> Add Customer</button>
              </div>
            </form>
          </motion.div>
        </div>
      )}
    </Layout>
  );
}
