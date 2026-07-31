import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Plus, Search, AlertTriangle, X } from 'lucide-react';
import Layout from '../components/layout/Layout';
import { batchesApi, productsApi } from '../services/api';
import toast from 'react-hot-toast';

const UrgencyBadge = ({ urgency }) => {
  const map = { critical: 'badge-danger', warning: 'badge-warning', notice: 'badge-info', ok: 'badge-success', expired: 'badge-danger' };
  return <span className={`badge ${map[urgency] || 'badge-neutral'}`}>{urgency?.toUpperCase()}</span>;
};

export default function Batches() {
  const [items, setItems] = useState([]);
  const [expiryItems, setExpiryItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [view, setView] = useState('all'); // all | expiring | expired
  const [page, setPage] = useState(1);
  const [showModal, setShowModal] = useState(false);
  const [products, setProducts] = useState([]);
  const [form, setForm] = useState({
    product_id: '', batch_no: '', supplier: '', purchase_voucher_no: '',
    mfg_date: '', expiry_date: '', quantity_received: '', purchase_rate: '', mrp: '',
  });

  const load = async () => {
    setLoading(true);
    try {
      if (view === 'expiring') {
        const r = await batchesApi.expiringAlerts(90);
        setExpiryItems(r.data.items || []);
        setTotal(r.data.items?.length || 0);
      } else if (view === 'expired') {
        const r = await batchesApi.expiredAlerts();
        setExpiryItems(r.data.items || []);
        setTotal(r.data.items?.length || 0);
      } else {
        const params = { page, size: 20 };
        if (search) params.batch_no = search;
        const r = await batchesApi.list(params);
        setItems(r.data.items || []);
        setTotal(r.data.total || 0);
      }
    } catch { toast.error('Failed to load batches'); }
    finally { setLoading(false); }
  };

  useEffect(() => { load(); }, [view, search, page]);
  useEffect(() => {
    productsApi.list({ size: 200 }).then(r => setProducts(r.data.items || [])).catch(() => {});
  }, []);

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await batchesApi.create({
        ...form, product_id: parseInt(form.product_id),
        quantity_received: parseFloat(form.quantity_received),
        purchase_rate: form.purchase_rate ? parseFloat(form.purchase_rate) : null,
        mrp: form.mrp ? parseFloat(form.mrp) : null,
        mfg_date: form.mfg_date || null,
      });
      toast.success('Batch added');
      setShowModal(false);
      load();
    } catch { toast.error('Failed to add batch'); }
  };

  const displayItems = view === 'all' ? items : expiryItems;
  const criticalCount = expiryItems.filter(b => b.urgency === 'critical').length;

  return (
    <Layout topBarProps={{ title: 'Batch & Expiry Tracker', subtitle: 'Monitor batch-wise stock and expiry alerts' }}>
      {/* Toolbar */}
      <div className="toolbar">
        {['all', 'expiring', 'expired'].map(v => (
          <button key={v} className={`btn btn-sm ${view === v ? 'btn-primary' : 'btn-secondary'}`}
            onClick={() => { setView(v); setPage(1); }}>
            {v === 'all' ? 'All Batches' : v === 'expiring' ? '⚠ Expiring (90d)' : '🚫 Expired'}
          </button>
        ))}
        <div className="search-bar" style={{ flex: 1, maxWidth: 300 }}>
          <Search size={16} color="var(--text-muted)" />
          <input placeholder="Search batch number…" value={search}
            onChange={e => { setSearch(e.target.value); setPage(1); }} />
        </div>
        <button className="btn btn-primary" onClick={() => setShowModal(true)}>
          <Plus size={16} /> Add Batch
        </button>
      </div>

      {criticalCount > 0 && view === 'expiring' && (
        <div className="alert alert-danger" style={{ marginBottom: '1rem' }}>
          <AlertTriangle size={18} />
          <div><strong>{criticalCount} batches</strong> expire within 30 days. Consider near-expiry discounts to avoid write-offs.</div>
        </div>
      )}

      <div className="card" style={{ padding: 0 }}>
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Product</th><th>Batch No</th><th>Supplier</th>
                <th>Mfg Date</th><th>Expiry Date</th>
                <th>Days Left</th><th>Stock Remaining</th><th>Urgency</th><th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={9}><div className="loading"><div className="spinner" /></div></td></tr>
              ) : displayItems.length === 0 ? (
                <tr><td colSpan={9}><div className="empty-state">
                  <div className="empty-state-icon">📦</div>
                  <h3>No batches found</h3>
                  <p>Add batch records to track expiry and stock.</p>
                </div></td></tr>
              ) : displayItems.map(b => (
                <tr key={b.batch_id || b.id}>
                  <td><div style={{ fontWeight: 600 }}>{b.product_name}</div></td>
                  <td><span style={{ fontFamily: 'monospace', background: 'var(--bg-primary)', padding: '2px 6px', borderRadius: 4, fontSize: '0.8rem' }}>{b.batch_no}</span></td>
                  <td style={{ color: 'var(--text-secondary)' }}>{b.supplier || '—'}</td>
                  <td style={{ color: 'var(--text-secondary)' }}>{b.mfg_date || '—'}</td>
                  <td style={{ fontWeight: 500 }}>{b.expiry_date}</td>
                  <td>
                    <span className={`urgency-${b.urgency}`} style={{ fontWeight: 600 }}>
                      {b.days_left !== undefined ? b.days_left : b.days_until_expiry !== undefined ? b.days_until_expiry : (b.days_overdue ? `-${b.days_overdue}` : '—')}d
                    </span>
                  </td>
                  <td>{b.quantity_remaining}</td>
                  <td><UrgencyBadge urgency={b.urgency} /></td>
                  <td>
                    <button className="btn btn-sm btn-secondary">Recall</button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {view === 'all' && (
          <div className="pagination">
            <button className="page-btn" disabled={page === 1} onClick={() => setPage(p => p - 1)}>‹</button>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Page {page} · {total} records</span>
            <button className="page-btn" disabled={items.length < 20} onClick={() => setPage(p => p + 1)}>›</button>
          </div>
        )}
      </div>

      {/* Add Batch Modal */}
      {showModal && (
        <div className="modal-overlay" onClick={e => e.target === e.currentTarget && setShowModal(false)}>
          <motion.div className="modal" initial={{ scale: 0.9, opacity: 0 }} animate={{ scale: 1, opacity: 1 }}>
            <div className="modal-header">
              <div className="modal-title">Add Batch</div>
              <button className="btn btn-icon btn-secondary" onClick={() => setShowModal(false)}><X size={18} /></button>
            </div>
            <form onSubmit={handleSubmit}>
              <div className="form-group">
                <label className="form-label">Product *</label>
                <select className="form-select" required value={form.product_id}
                  onChange={e => setForm(f => ({ ...f, product_id: e.target.value }))}>
                  <option value="">— Select Drug —</option>
                  {products.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}
                </select>
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Batch No. *</label>
                  <input className="form-input" required value={form.batch_no}
                    onChange={e => setForm(f => ({ ...f, batch_no: e.target.value }))} />
                </div>
                <div className="form-group">
                  <label className="form-label">Supplier</label>
                  <input className="form-input" value={form.supplier}
                    onChange={e => setForm(f => ({ ...f, supplier: e.target.value }))} />
                </div>
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Mfg Date</label>
                  <input type="date" className="form-input" value={form.mfg_date}
                    onChange={e => setForm(f => ({ ...f, mfg_date: e.target.value }))} />
                </div>
                <div className="form-group">
                  <label className="form-label">Expiry Date *</label>
                  <input type="date" className="form-input" required value={form.expiry_date}
                    onChange={e => setForm(f => ({ ...f, expiry_date: e.target.value }))} />
                </div>
              </div>
              <div className="form-row-3">
                <div className="form-group">
                  <label className="form-label">Qty Received *</label>
                  <input type="number" className="form-input" required value={form.quantity_received}
                    onChange={e => setForm(f => ({ ...f, quantity_received: e.target.value }))} />
                </div>
                <div className="form-group">
                  <label className="form-label">Purchase Rate</label>
                  <input type="number" step="0.01" className="form-input" value={form.purchase_rate}
                    onChange={e => setForm(f => ({ ...f, purchase_rate: e.target.value }))} />
                </div>
                <div className="form-group">
                  <label className="form-label">MRP</label>
                  <input type="number" step="0.01" className="form-input" value={form.mrp}
                    onChange={e => setForm(f => ({ ...f, mrp: e.target.value }))} />
                </div>
              </div>
              <div style={{ display: 'flex', gap: '0.75rem', justifyContent: 'flex-end' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setShowModal(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary"><Plus size={15} /> Add Batch</button>
              </div>
            </form>
          </motion.div>
        </div>
      )}
    </Layout>
  );
}
