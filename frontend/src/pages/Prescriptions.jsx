import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Plus, Search, Filter, AlertTriangle, CheckCircle, X, FileText } from 'lucide-react';
import Layout from '../components/layout/Layout';
import { prescriptionsApi, productsApi } from '../services/api';
import toast from 'react-hot-toast';

const SCHEDULES = ['H', 'H1', 'X'];

const ScheduleBadge = ({ schedule }) => {
  const map = { H: 'badge-warning', H1: 'badge-danger', X: 'badge-danger', NONE: 'badge-neutral' };
  return <span className={`badge ${map[schedule] || 'badge-neutral'}`}>Sch. {schedule}</span>;
};

export default function Prescriptions() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState('');
  const [flaggedOnly, setFlaggedOnly] = useState(false);
  const [page, setPage] = useState(1);
  const [summary, setSummary] = useState({ total: 0, flagged: 0, compliant: 0 });
  const [showModal, setShowModal] = useState(false);
  const [products, setProducts] = useState([]);
  const [form, setForm] = useState({
    patient_name: '', patient_age: '', patient_gender: 'M',
    doctor_name: '', doctor_reg_no: '', hospital: '',
    product_id: '', quantity: '', dosage_instructions: '',
    prescription_date: new Date().toISOString().split('T')[0],
    sale_voucher_no: '', notes: '',
  });

  const load = async () => {
    setLoading(true);
    try {
      const [rxRes, sumRes] = await Promise.all([
        prescriptionsApi.list({ search, flagged_only: flaggedOnly, page, size: 20 }),
        prescriptionsApi.summary(),
      ]);
      setItems(rxRes.data.items);
      setTotal(rxRes.data.total);
      setSummary(sumRes.data);
    } catch { toast.error('Failed to load prescriptions'); }
    finally { setLoading(false); }
  };

  useEffect(() => { load(); }, [search, flaggedOnly, page]);

  useEffect(() => {
    productsApi.list({ schedule: 'H', size: 200 }).then(r => {
      productsApi.list({ schedule: 'H1', size: 200 }).then(r2 => {
        productsApi.list({ schedule: 'X', size: 200 }).then(r3 => {
          setProducts([...r.data.items, ...r2.data.items, ...r3.data.items]);
        });
      });
    }).catch(() => {});
  }, []);

  const handleResolveFlag = async (id) => {
    try {
      await prescriptionsApi.resolveFlag(id);
      toast.success('Flag resolved');
      load();
    } catch { toast.error('Failed to resolve flag'); }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    try {
      await prescriptionsApi.create({
        ...form,
        product_id: parseInt(form.product_id),
        quantity: parseFloat(form.quantity),
        patient_age: form.patient_age ? parseInt(form.patient_age) : null,
      });
      toast.success('Prescription logged successfully');
      setShowModal(false);
      setForm({ patient_name: '', patient_age: '', patient_gender: 'M', doctor_name: '', doctor_reg_no: '',
        hospital: '', product_id: '', quantity: '', dosage_instructions: '',
        prescription_date: new Date().toISOString().split('T')[0], sale_voucher_no: '', notes: '' });
      load();
    } catch { toast.error('Failed to log prescription'); }
  };

  return (
    <Layout topBarProps={{ title: 'Rx Compliance Register', subtitle: 'Track Schedule H/H1/X prescriptions' }}>
      {/* Summary Row */}
      <div className="kpi-grid" style={{ gridTemplateColumns: 'repeat(3, 1fr)', marginBottom: '1.5rem' }}>
        {[
          { label: 'Total Records', value: summary.total, color: 'var(--accent)', bg: 'var(--accent-dim)' },
          { label: 'Flagged (No Rx)', value: summary.flagged, color: 'var(--danger)', bg: 'var(--danger-dim)' },
          { label: 'Compliant', value: summary.compliant, color: 'var(--success)', bg: 'var(--success-dim)' },
        ].map((s, i) => (
          <motion.div key={s.label} className="kpi-card" style={{ '--accent-color': s.color }}
            initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.1 }}>
            <div className="kpi-value" style={{ color: s.color }}>{s.value}</div>
            <div className="kpi-label">{s.label}</div>
          </motion.div>
        ))}
      </div>

      {summary.flagged > 0 && (
        <div className="alert alert-danger" style={{ marginBottom: '1.5rem' }}>
          <AlertTriangle size={18} />
          <div>
            <strong>{summary.flagged} sales</strong> of Schedule H/H1/X drugs have no prescription logged.
            These must be resolved before an inspection.
          </div>
        </div>
      )}

      {/* Toolbar */}
      <div className="toolbar">
        <div className="search-bar" style={{ flex: 1, maxWidth: 360 }}>
          <Search size={16} color="var(--text-muted)" />
          <input placeholder="Search patient, doctor, voucher…" value={search}
            onChange={e => { setSearch(e.target.value); setPage(1); }} />
        </div>
        <button className={`btn ${flaggedOnly ? 'btn-danger' : 'btn-secondary'} btn-sm`}
          onClick={() => { setFlaggedOnly(!flaggedOnly); setPage(1); }}>
          <Filter size={14} /> {flaggedOnly ? 'Flagged Only' : 'All Records'}
        </button>
        <button className="btn btn-primary" onClick={() => setShowModal(true)}>
          <Plus size={16} /> Log Prescription
        </button>
      </div>

      {/* Table */}
      <div className="card" style={{ padding: 0 }}>
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Voucher</th><th>Patient</th><th>Doctor</th><th>Drug</th>
                <th>Schedule</th><th>Qty</th><th>Rx Date</th><th>Status</th><th>Action</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={9}><div className="loading"><div className="spinner" /></div></td></tr>
              ) : items.length === 0 ? (
                <tr><td colSpan={9}><div className="empty-state">
                  <div className="empty-state-icon">📋</div>
                  <h3>No prescriptions found</h3>
                  <p>Log the first prescription using the button above.</p>
                </div></td></tr>
              ) : items.map(rx => (
                <tr key={rx.id} style={{ background: rx.flagged ? 'rgba(255,76,76,0.04)' : undefined }}>
                  <td><span style={{ fontFamily: 'monospace', fontSize: '0.8rem' }}>{rx.sale_voucher_no || '—'}</span></td>
                  <td>
                    <div style={{ fontWeight: 600 }}>{rx.patient_name}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>{rx.patient_gender}, {rx.patient_age}y</div>
                  </td>
                  <td>
                    <div>{rx.doctor_name}</div>
                    <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>Reg: {rx.doctor_reg_no || '—'}</div>
                  </td>
                  <td><span style={{ fontWeight: 500 }}>{rx.product_name}</span></td>
                  <td><ScheduleBadge schedule={rx.schedule} /></td>
                  <td>{rx.quantity}</td>
                  <td>{rx.prescription_date}</td>
                  <td>
                    {rx.flagged
                      ? <span className="badge badge-danger"><AlertTriangle size={10} /> Flagged</span>
                      : <span className="badge badge-success"><CheckCircle size={10} /> OK</span>}
                  </td>
                  <td>
                    {rx.flagged && (
                      <button className="btn btn-sm btn-secondary" onClick={() => handleResolveFlag(rx.id)}>
                        Resolve
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        <div className="pagination">
          <button className="page-btn" disabled={page === 1} onClick={() => setPage(p => p - 1)}>‹</button>
          <span style={{ fontSize: '0.8rem', color: 'var(--text-secondary)' }}>Page {page} · {total} records</span>
          <button className="page-btn" disabled={items.length < 20} onClick={() => setPage(p => p + 1)}>›</button>
        </div>
      </div>

      {/* Add Rx Modal */}
      {showModal && (
        <div className="modal-overlay" onClick={e => e.target === e.currentTarget && setShowModal(false)}>
          <motion.div className="modal" initial={{ scale: 0.9, opacity: 0 }} animate={{ scale: 1, opacity: 1 }}>
            <div className="modal-header">
              <div className="modal-title">Log Prescription</div>
              <button className="btn btn-icon btn-secondary" onClick={() => setShowModal(false)}><X size={18} /></button>
            </div>
            <form onSubmit={handleSubmit}>
              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Sale Voucher No.</label>
                  <input className="form-input" value={form.sale_voucher_no}
                    onChange={e => setForm(f => ({ ...f, sale_voucher_no: e.target.value }))} placeholder="e.g. SAL-001" />
                </div>
                <div className="form-group">
                  <label className="form-label">Prescription Date *</label>
                  <input type="date" className="form-input" required value={form.prescription_date}
                    onChange={e => setForm(f => ({ ...f, prescription_date: e.target.value }))} />
                </div>
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Patient Name *</label>
                  <input className="form-input" required value={form.patient_name}
                    onChange={e => setForm(f => ({ ...f, patient_name: e.target.value }))} />
                </div>
                <div className="form-row" style={{ gap: '0.5rem' }}>
                  <div className="form-group">
                    <label className="form-label">Age</label>
                    <input type="number" className="form-input" value={form.patient_age}
                      onChange={e => setForm(f => ({ ...f, patient_age: e.target.value }))} />
                  </div>
                  <div className="form-group">
                    <label className="form-label">Gender</label>
                    <select className="form-select" value={form.patient_gender}
                      onChange={e => setForm(f => ({ ...f, patient_gender: e.target.value }))}>
                      <option value="M">Male</option>
                      <option value="F">Female</option>
                      <option value="O">Other</option>
                    </select>
                  </div>
                </div>
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Doctor Name *</label>
                  <input className="form-input" required value={form.doctor_name}
                    onChange={e => setForm(f => ({ ...f, doctor_name: e.target.value }))} />
                </div>
                <div className="form-group">
                  <label className="form-label">Doctor Reg. No.</label>
                  <input className="form-input" value={form.doctor_reg_no}
                    onChange={e => setForm(f => ({ ...f, doctor_reg_no: e.target.value }))} placeholder="MCI/State Reg No." />
                </div>
              </div>
              <div className="form-group">
                <label className="form-label">Drug *</label>
                <select className="form-select" required value={form.product_id}
                  onChange={e => setForm(f => ({ ...f, product_id: e.target.value }))}>
                  <option value="">— Select Schedule H/H1/X Drug —</option>
                  {products.map(p => <option key={p.id} value={p.id}>[{p.schedule}] {p.name}</option>)}
                </select>
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Quantity *</label>
                  <input type="number" className="form-input" required value={form.quantity}
                    onChange={e => setForm(f => ({ ...f, quantity: e.target.value }))} />
                </div>
                <div className="form-group">
                  <label className="form-label">Hospital / Clinic</label>
                  <input className="form-input" value={form.hospital}
                    onChange={e => setForm(f => ({ ...f, hospital: e.target.value }))} />
                </div>
              </div>
              <div className="form-group">
                <label className="form-label">Dosage Instructions</label>
                <textarea className="form-textarea" rows={2} value={form.dosage_instructions}
                  onChange={e => setForm(f => ({ ...f, dosage_instructions: e.target.value }))} />
              </div>
              <div style={{ display: 'flex', gap: '0.75rem', justifyContent: 'flex-end', marginTop: '1.25rem' }}>
                <button type="button" className="btn btn-secondary" onClick={() => setShowModal(false)}>Cancel</button>
                <button type="submit" className="btn btn-primary"><FileText size={15} /> Log Prescription</button>
              </div>
            </form>
          </motion.div>
        </div>
      )}
    </Layout>
  );
}
