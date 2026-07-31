import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import {
  AreaChart, Area, BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, PieChart, Pie, Cell
} from 'recharts';
import {
  ShieldAlert, Package, Users, TrendingUp, AlertTriangle,
  CheckCircle, Clock, RefreshCw
} from 'lucide-react';
import Layout from '../components/layout/Layout';
import { prescriptionsApi, batchesApi, restockApi, customersApi } from '../services/api';

const fadeUp = { hidden: { opacity: 0, y: 20 }, visible: (i) => ({ opacity: 1, y: 0, transition: { delay: i * 0.08 } }) };

const COLORS = ['#00C896', '#FF4C4C', '#FFA500', '#4C9FFF'];

const CustomTooltip = ({ active, payload, label }) => {
  if (!active || !payload?.length) return null;
  return (
    <div style={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: 8, padding: '8px 14px' }}>
      <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginBottom: 4 }}>{label}</div>
      {payload.map((p) => (
        <div key={p.name} style={{ fontSize: '0.875rem', color: p.color, fontWeight: 600 }}>
          {p.name}: {p.value}
        </div>
      ))}
    </div>
  );
};

export default function Dashboard() {
  const [rxSummary, setRxSummary] = useState({ total: 0, flagged: 0, compliant: 0 });
  const [expiryAlerts, setExpiryAlerts] = useState([]);
  const [restockData, setRestockData] = useState({ critical_count: 0, high_count: 0, total: 0 });
  const [refillsDue, setRefillsDue] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const load = async () => {
      try {
        const [rxRes, expiryRes, restockRes, refillRes] = await Promise.allSettled([
          prescriptionsApi.summary(),
          batchesApi.expiringAlerts(30),
          restockApi.list(30),
          customersApi.refillsDue(7),
        ]);
        if (rxRes.status === 'fulfilled') setRxSummary(rxRes.value.data);
        if (expiryRes.status === 'fulfilled') setExpiryAlerts(expiryRes.value.data.items || []);
        if (restockRes.status === 'fulfilled') setRestockData(restockRes.value.data);
        if (refillRes.status === 'fulfilled') setRefillsDue(refillRes.value.data.items || []);
      } finally {
        setLoading(false);
      }
    };
    load();
  }, []);

  const kpis = [
    {
      label: 'Rx Records', value: rxSummary.total, icon: ShieldAlert,
      accentColor: '#00C896', iconBg: 'rgba(0,200,150,0.12)', iconColor: '#00C896',
      sub: `${rxSummary.flagged} flagged`, subColor: rxSummary.flagged > 0 ? 'var(--danger)' : 'var(--success)',
    },
    {
      label: 'Expiring (30d)', value: expiryAlerts.length, icon: Package,
      accentColor: '#FF4C4C', iconBg: 'rgba(255,76,76,0.12)', iconColor: '#FF4C4C',
      sub: 'batches near expiry', subColor: 'var(--text-secondary)',
    },
    {
      label: 'Restock Alerts', value: restockData.critical_count || 0, icon: TrendingUp,
      accentColor: '#FFA500', iconBg: 'rgba(255,165,0,0.12)', iconColor: '#FFA500',
      sub: `${restockData.high_count || 0} high priority`, subColor: 'var(--text-secondary)',
    },
    {
      label: 'Refills Due', value: refillsDue.length, icon: Users,
      accentColor: '#4C9FFF', iconBg: 'rgba(76,159,255,0.12)', iconColor: '#4C9FFF',
      sub: 'patients in 7 days', subColor: 'var(--text-secondary)',
    },
  ];

  const compliancePieData = [
    { name: 'Compliant', value: rxSummary.compliant },
    { name: 'Flagged', value: rxSummary.flagged },
  ];

  const expiryBarData = [
    { name: '0-30d', count: expiryAlerts.filter(b => b.days_left <= 30).length },
    { name: '31-60d', count: expiryAlerts.filter(b => b.days_left > 30 && b.days_left <= 60).length },
    { name: '61-90d', count: expiryAlerts.filter(b => b.days_left > 60 && b.days_left <= 90).length },
  ];

  return (
    <Layout topBarProps={{ title: 'Dashboard', subtitle: 'Real-time pharmacy intelligence overview' }}>
      {loading ? (
        <div className="loading"><div className="spinner" /> Loading dashboard…</div>
      ) : (
        <>
          {/* KPI Cards */}
          <div className="kpi-grid">
            {kpis.map((kpi, i) => (
              <motion.div
                key={kpi.label}
                className="kpi-card"
                style={{ '--accent-color': kpi.accentColor }}
                custom={i}
                initial="hidden"
                animate="visible"
                variants={fadeUp}
              >
                <div className="kpi-icon" style={{ background: kpi.iconBg, color: kpi.iconColor }}>
                  <kpi.icon size={22} />
                </div>
                <div className="kpi-value">{kpi.value}</div>
                <div className="kpi-label">{kpi.label}</div>
                <div className="kpi-change" style={{ color: kpi.subColor }}>{kpi.sub}</div>
              </motion.div>
            ))}
          </div>

          {/* Charts Row */}
          <div className="grid-2" style={{ marginBottom: '1.5rem' }}>
            {/* Compliance Pie */}
            <motion.div className="card" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.4 }}>
              <div className="card-header">
                <div>
                  <div className="card-title">Rx Compliance</div>
                  <div className="card-subtitle">Prescription vs. flagged sales</div>
                </div>
              </div>
              <div className="chart-container" style={{ height: 220 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie data={compliancePieData} cx="50%" cy="50%" innerRadius={60} outerRadius={90}
                      dataKey="value" paddingAngle={4}>
                      <Cell fill="#00C896" />
                      <Cell fill="#FF4C4C" />
                    </Pie>
                    <Tooltip contentStyle={{ background: 'var(--bg-card)', border: '1px solid var(--border)', borderRadius: 8 }} />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div style={{ display: 'flex', justifyContent: 'center', gap: '1.5rem', marginTop: '0.5rem' }}>
                {compliancePieData.map((d, i) => (
                  <div key={d.name} style={{ display: 'flex', alignItems: 'center', gap: 6, fontSize: '0.8rem' }}>
                    <span style={{ width: 10, height: 10, borderRadius: '50%', background: COLORS[i], display: 'inline-block' }} />
                    {d.name}: <strong>{d.value}</strong>
                  </div>
                ))}
              </div>
            </motion.div>

            {/* Expiry Bar */}
            <motion.div className="card" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.5 }}>
              <div className="card-header">
                <div>
                  <div className="card-title">Expiry Heatmap</div>
                  <div className="card-subtitle">Batches by days-to-expiry window</div>
                </div>
              </div>
              <div className="chart-container" style={{ height: 220 }}>
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={expiryBarData} barSize={40}>
                    <CartesianGrid strokeDasharray="3 3" stroke="var(--border)" />
                    <XAxis dataKey="name" tick={{ fill: 'var(--text-secondary)', fontSize: 12 }} axisLine={false} tickLine={false} />
                    <YAxis tick={{ fill: 'var(--text-secondary)', fontSize: 12 }} axisLine={false} tickLine={false} />
                    <Tooltip content={<CustomTooltip />} />
                    <Bar dataKey="count" name="Batches" fill="#FFA500" radius={[4, 4, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </motion.div>
          </div>

          {/* Bottom Row: Recent Alerts */}
          <div className="grid-2">
            {/* Critical Expiry */}
            <motion.div className="card" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.6 }}>
              <div className="card-header">
                <div className="card-title">⚠ Critical Expiry (≤30 days)</div>
                <span className="badge badge-danger">{expiryAlerts.filter(b => b.days_left <= 30).length} items</span>
              </div>
              {expiryAlerts.filter(b => b.days_left <= 30).slice(0, 5).length === 0 ? (
                <div style={{ color: 'var(--text-secondary)', fontSize: '0.875rem', textAlign: 'center', padding: '1rem' }}>
                  <CheckCircle size={20} style={{ marginBottom: 4, color: 'var(--success)' }} /><br />All clear!
                </div>
              ) : (
                <div>
                  {expiryAlerts.filter(b => b.days_left <= 30).slice(0, 5).map(b => (
                    <div key={b.batch_id} style={{
                      display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                      padding: '0.6rem 0', borderBottom: '1px solid var(--border)', fontSize: '0.8rem'
                    }}>
                      <div>
                        <div style={{ fontWeight: 600 }}>{b.product_name}</div>
                        <div style={{ color: 'var(--text-secondary)' }}>Batch: {b.batch_no}</div>
                      </div>
                      <span className="badge badge-danger">{b.days_left}d left</span>
                    </div>
                  ))}
                </div>
              )}
            </motion.div>

            {/* Refills Due */}
            <motion.div className="card" initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.7 }}>
              <div className="card-header">
                <div className="card-title">💊 Refills Due (7 days)</div>
                <span className="badge badge-info">{refillsDue.length} patients</span>
              </div>
              {refillsDue.length === 0 ? (
                <div style={{ color: 'var(--text-secondary)', fontSize: '0.875rem', textAlign: 'center', padding: '1rem' }}>
                  <Clock size={20} style={{ marginBottom: 4 }} /><br />No refills due
                </div>
              ) : (
                <div>
                  {refillsDue.slice(0, 5).map(c => (
                    <div key={c.customer_id} style={{
                      display: 'flex', justifyContent: 'space-between', alignItems: 'center',
                      padding: '0.6rem 0', borderBottom: '1px solid var(--border)', fontSize: '0.8rem'
                    }}>
                      <div>
                        <div style={{ fontWeight: 600 }}>{c.name}</div>
                        <div style={{ color: 'var(--text-secondary)' }}>{c.phone || 'No phone'}</div>
                      </div>
                      <span className="badge badge-info">{c.days_until_refill}d</span>
                    </div>
                  ))}
                </div>
              )}
            </motion.div>
          </div>
        </>
      )}
    </Layout>
  );
}
