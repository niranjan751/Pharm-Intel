import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Settings as SettingsIcon, Database, CheckCircle, RefreshCw } from 'lucide-react';
import Layout from '../components/layout/Layout';
import { tallyApi } from '../services/api';

export default function Settings() {
  const [logs, setLogs] = useState([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    tallyApi.logs({ size: 10 })
      .then(r => setLogs(r.data.items || []))
      .catch(() => {})
      .finally(() => setLoading(false));
  }, []);

  return (
    <Layout topBarProps={{ title: 'Settings & Integrations', subtitle: 'Manage Tally configuration and background sync' }}>
      <div className="grid-2">
        <motion.div className="card" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}>
          <div className="card-header">
            <div className="card-title">Tally XML API Configuration</div>
            <Database size={20} color="var(--accent)" />
          </div>
          <div className="form-group">
            <label className="form-label">Tally Host URL</label>
            <input className="form-input" disabled value="http://localhost:9000" />
            <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: 4 }}>
              The address where Tally is currently broadcasting its XML Server. Must be reachable by the backend.
            </p>
          </div>
          <div className="form-group">
            <label className="form-label">Company Name Filter</label>
            <input className="form-input" disabled value="MyPharmacy" />
          </div>
          <div className="form-group" style={{ display: 'flex', alignItems: 'center', gap: 10, marginTop: '1.5rem' }}>
            <input type="checkbox" disabled checked />
            <label style={{ fontSize: '0.9rem' }}>Enable Background Sync (every 15 minutes)</label>
          </div>
          <div className="alert alert-info" style={{ marginTop: '1.5rem', display: 'flex', alignItems: 'center', gap: 10 }}>
            <CheckCircle size={18} /> Configuration is managed via the backend .env file.
          </div>
        </motion.div>

        <motion.div className="card" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.1 }}>
          <div className="card-header">
            <div className="card-title">Recent Sync Logs</div>
            <RefreshCw size={18} color="var(--text-secondary)" />
          </div>
          {loading ? (
            <div className="loading"><div className="spinner" /></div>
          ) : logs.length === 0 ? (
            <div className="empty-state">No sync logs found.</div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              {logs.map(log => (
                <div key={log.id} style={{ padding: '0.75rem', background: 'var(--bg-primary)', borderRadius: 6, border: '1px solid var(--border)' }}>
                  <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
                    <div style={{ fontWeight: 600, fontSize: '0.85rem' }}>{log.sync_type.toUpperCase()} SYNC</div>
                    <span className={`badge ${log.status === 'success' ? 'badge-success' : 'badge-danger'}`}>{log.status}</span>
                  </div>
                  <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>
                    {new Date(log.created_at).toLocaleString()}
                  </div>
                  {log.records_synced > 0 && (
                    <div style={{ fontSize: '0.8rem', marginTop: 4 }}>
                      Synced <strong>{log.records_synced}</strong> records.
                    </div>
                  )}
                  {log.error_message && (
                    <div style={{ fontSize: '0.8rem', color: 'var(--danger)', marginTop: 4 }}>
                      Error: {log.error_message}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </motion.div>
      </div>
    </Layout>
  );
}
