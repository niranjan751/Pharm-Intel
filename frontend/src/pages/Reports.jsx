import { useState } from 'react';
import { motion } from 'framer-motion';
import { FileText, Download, FileSpreadsheet } from 'lucide-react';
import Layout from '../components/layout/Layout';
import { reportsApi } from '../services/api';
import toast from 'react-hot-toast';

export default function Reports() {
  const [loading, setLoading] = useState(false);
  const [rxParams, setRxParams] = useState({
    from_date: new Date(new Date().setDate(new Date().getDate() - 30)).toISOString().split('T')[0],
    to_date: new Date().toISOString().split('T')[0],
    schedule: '',
  });

  const downloadFile = (blob, filename) => {
    const url = window.URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    window.URL.revokeObjectURL(url);
  };

  const handleRxExport = async (type) => {
    setLoading(true);
    try {
      const res = type === 'pdf'
        ? await reportsApi.rxCompliancePdf(rxParams)
        : await reportsApi.rxComplianceExcel(rxParams);
      downloadFile(res.data, `Rx_Compliance_${rxParams.from_date}.${type === 'pdf' ? 'pdf' : 'xlsx'}`);
      toast.success('Report downloaded');
    } catch { toast.error('Failed to generate report'); }
    finally { setLoading(false); }
  };

  const handleExpiryExport = async () => {
    setLoading(true);
    try {
      const res = await reportsApi.expiryPdf(90);
      downloadFile(res.data, `Expiry_Alerts.pdf`);
      toast.success('Report downloaded');
    } catch { toast.error('Failed to generate report'); }
    finally { setLoading(false); }
  };

  const handleRestockExport = async () => {
    setLoading(true);
    try {
      const res = await reportsApi.restockPdf();
      downloadFile(res.data, `Smart_Restock_PO.pdf`);
      toast.success('Report downloaded');
    } catch { toast.error('Failed to generate report'); }
    finally { setLoading(false); }
  };

  return (
    <Layout topBarProps={{ title: 'Reports & Export', subtitle: 'Generate inspection-ready PDF and Excel reports' }}>
      <div className="grid-2">
        {/* Rx Compliance Card */}
        <motion.div className="card" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
          <div className="card-header">
            <div className="card-title">Prescription Compliance Register</div>
            <ShieldIcon />
          </div>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '1rem' }}>
            Export Schedule H/H1/X sales records formatted for drug inspector audits.
          </p>
          <div className="form-row">
            <div className="form-group">
              <label className="form-label">From Date</label>
              <input type="date" className="form-input" value={rxParams.from_date}
                onChange={e => setRxParams(r => ({ ...r, from_date: e.target.value }))} />
            </div>
            <div className="form-group">
              <label className="form-label">To Date</label>
              <input type="date" className="form-input" value={rxParams.to_date}
                onChange={e => setRxParams(r => ({ ...r, to_date: e.target.value }))} />
            </div>
          </div>
          <div className="form-group">
            <label className="form-label">Filter by Schedule (Optional)</label>
            <select className="form-select" value={rxParams.schedule}
              onChange={e => setRxParams(r => ({ ...r, schedule: e.target.value }))}>
              <option value="">All Schedules</option>
              <option value="H">Schedule H</option>
              <option value="H1">Schedule H1</option>
              <option value="X">Schedule X</option>
            </select>
          </div>
          <div style={{ display: 'flex', gap: '0.75rem', marginTop: '1rem' }}>
            <button className="btn btn-primary" style={{ flex: 1 }} onClick={() => handleRxExport('pdf')} disabled={loading}>
              <FileText size={16} /> Export PDF
            </button>
            <button className="btn btn-secondary" style={{ flex: 1 }} onClick={() => handleRxExport('excel')} disabled={loading}>
              <FileSpreadsheet size={16} /> Export Excel
            </button>
          </div>
        </motion.div>

        {/* Other Reports */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          <motion.div className="card" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}>
            <div className="card-header">
              <div className="card-title">Batch & Expiry Report</div>
            </div>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '1rem' }}>
              List of all batches expiring within the next 90 days. Useful for staff to pull stock from shelves.
            </p>
            <button className="btn btn-secondary w-full" onClick={handleExpiryExport} disabled={loading}>
              <Download size={16} /> Download Expiry List (PDF)
            </button>
          </motion.div>

          <motion.div className="card" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.2 }}>
            <div className="card-header">
              <div className="card-title">Smart Restock PO</div>
            </div>
            <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginBottom: '1rem' }}>
              Purchase Order suggestion list based on the last 30 days of sales velocity.
            </p>
            <button className="btn btn-secondary w-full" onClick={handleRestockExport} disabled={loading}>
              <Download size={16} /> Download Purchase Order (PDF)
            </button>
          </motion.div>
        </div>
      </div>
    </Layout>
  );
}

const ShieldIcon = () => (
  <div style={{ background: 'var(--accent-dim)', color: 'var(--accent)', padding: 8, borderRadius: 8 }}>
    <FileText size={20} />
  </div>
);
