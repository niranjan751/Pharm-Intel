import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { TrendingUp, FileText, CheckCircle, Search } from 'lucide-react';
import Layout from '../components/layout/Layout';
import { restockApi } from '../services/api';
import toast from 'react-hot-toast';

const PriorityBadge = ({ priority }) => {
  const map = { critical: 'badge-danger', high: 'badge-warning', medium: 'badge-info', low: 'badge-neutral' };
  return <span className={`badge ${map[priority] || 'badge-neutral'}`}>{priority?.toUpperCase()}</span>;
};

export default function Restock() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState({ total: 0, critical: 0, high: 0 });
  const [search, setSearch] = useState('');

  const load = async () => {
    setLoading(true);
    try {
      const r = await restockApi.list(30);
      setItems(r.data.items || []);
      setStats({
        total: r.data.total,
        critical: r.data.critical_count,
        high: r.data.high_count,
      });
    } catch { toast.error('Failed to load restock suggestions'); }
    finally { setLoading(false); }
  };

  useEffect(() => { load(); }, []);

  const filtered = items.filter(i => i.product_name.toLowerCase().includes(search.toLowerCase()));

  return (
    <Layout topBarProps={{ title: 'Smart Restock', subtitle: 'AI-driven purchasing suggestions based on 30-day velocity' }}>
      <div className="kpi-grid" style={{ gridTemplateColumns: 'repeat(3, 1fr)', marginBottom: '1.5rem' }}>
        {[
          { label: 'Total Items to Order', value: stats.total, color: 'var(--accent)', bg: 'var(--accent-dim)' },
          { label: 'Critical Out-of-Stock', value: stats.critical, color: 'var(--danger)', bg: 'var(--danger-dim)' },
          { label: 'High Priority', value: stats.high, color: 'var(--warning)', bg: 'var(--warning-dim)' },
        ].map((s, i) => (
          <motion.div key={s.label} className="kpi-card" style={{ '--accent-color': s.color }}
            initial={{ opacity: 0, y: 15 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.1 }}>
            <div className="kpi-value" style={{ color: s.color }}>{s.value}</div>
            <div className="kpi-label">{s.label}</div>
          </motion.div>
        ))}
      </div>

      <div className="toolbar">
        <div className="search-bar" style={{ flex: 1, maxWidth: 360 }}>
          <Search size={16} color="var(--text-muted)" />
          <input placeholder="Search drug name…" value={search} onChange={e => setSearch(e.target.value)} />
        </div>
        <button className="btn btn-primary" onClick={() => window.open('http://localhost:8000/api/reports/restock/pdf', '_blank')}>
          <FileText size={16} /> Export Purchase Order (PDF)
        </button>
      </div>

      <div className="card" style={{ padding: 0 }}>
        <div className="table-container">
          <table>
            <thead>
              <tr>
                <th>Product</th><th>Current Stock</th><th>30d Sales</th>
                <th>Velocity (per day)</th><th>Est. Days Left</th>
                <th>Suggested Order Qty</th><th>Priority</th><th>Action</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={8}><div className="loading"><div className="spinner" /></div></td></tr>
              ) : filtered.length === 0 ? (
                <tr><td colSpan={8}><div className="empty-state">
                  <div className="empty-state-icon"><CheckCircle color="var(--success)" size={32} /></div>
                  <h3>Inventory Optimal</h3>
                  <p>No immediate restock required.</p>
                </div></td></tr>
              ) : filtered.map(item => (
                <tr key={item.product_id} style={{ background: item.priority === 'critical' ? 'rgba(255,76,76,0.04)' : undefined }}>
                  <td>
                    <div style={{ fontWeight: 600 }}>{item.product_name}</div>
                    {item.schedule && <span className="badge badge-warning" style={{ fontSize: '0.6rem', marginTop: 4 }}>Sch. {item.schedule}</span>}
                  </td>
                  <td>{item.current_stock}</td>
                  <td>{item.sales_last_30d}</td>
                  <td>{item.velocity_per_day.toFixed(1)} / day</td>
                  <td>
                    <span style={{ fontWeight: 600, color: item.days_of_stock_left <= 7 ? 'var(--danger)' : 'inherit' }}>
                      {item.days_of_stock_left} days
                    </span>
                  </td>
                  <td><span style={{ fontWeight: 700, color: 'var(--accent)', fontSize: '1.1rem' }}>{item.suggested_order_qty}</span></td>
                  <td><PriorityBadge priority={item.priority} /></td>
                  <td><button className="btn btn-sm btn-secondary">Add to Cart</button></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </Layout>
  );
}
