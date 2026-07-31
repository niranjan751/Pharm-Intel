import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { MessageSquare, Clock, Users, Send } from 'lucide-react';
import Layout from '../components/layout/Layout';
import { notificationsApi } from '../services/api';
import toast from 'react-hot-toast';

export default function Notifications() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [bulkLoading, setBulkLoading] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const r = await notificationsApi.list({ size: 50 });
      setItems(r.data.items || []);
    } catch { toast.error('Failed to load notifications'); }
    finally { setLoading(false); }
  };

  useEffect(() => { load(); }, []);

  const handleBulkSend = async () => {
    setBulkLoading(true);
    try {
      await notificationsApi.sendBulkRefill(7);
      toast.success('Bulk refill reminders sent!');
      load();
    } catch { toast.error('Failed to send bulk reminders'); }
    finally { setBulkLoading(false); }
  };

  return (
    <Layout topBarProps={{ title: 'Notifications Center', subtitle: 'Manage SMS & WhatsApp communications' }}>
      <div className="card" style={{ marginBottom: '1.5rem', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <div>
          <div className="card-title">Bulk Refill Reminders</div>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.9rem', marginTop: 4 }}>
            Send WhatsApp reminders to all patients whose refills are due in the next 7 days.
          </p>
        </div>
        <button className="btn btn-primary" onClick={handleBulkSend} disabled={bulkLoading}>
          {bulkLoading ? <div className="spinner" /> : <Send size={16} />} 
          {bulkLoading ? 'Sending…' : 'Send Bulk Reminders'}
        </button>
      </div>

      <div className="card" style={{ padding: 0 }}>
        <div className="card-header" style={{ padding: '1rem 1.5rem', borderBottom: '1px solid var(--border)' }}>
          <div className="card-title">Notification Log</div>
        </div>
        <div className="table-container">
          <table>
            <thead>
              <tr><th>Type</th><th>Channel</th><th>Recipient</th><th>Message</th><th>Status</th><th>Sent At</th></tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan={6}><div className="loading"><div className="spinner" /></div></td></tr>
              ) : items.length === 0 ? (
                <tr><td colSpan={6}><div className="empty-state">No notifications sent yet.</div></td></tr>
              ) : items.map(n => (
                <tr key={n.id}>
                  <td><span className="badge badge-neutral">{n.notification_type}</span></td>
                  <td>
                    <span className={`badge ${n.channel === 'whatsapp' ? 'badge-success' : 'badge-info'}`}>
                      {n.channel.toUpperCase()}
                    </span>
                  </td>
                  <td><div style={{ fontWeight: 600 }}>{n.customer_name}</div><div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)' }}>{n.customer_phone}</div></td>
                  <td style={{ maxWidth: 300, whiteSpace: 'nowrap', overflow: 'hidden', textOverflow: 'ellipsis' }}>{n.message}</td>
                  <td>
                    {n.status === 'sent' ? <span className="badge badge-success">Sent</span> : 
                     n.status === 'failed' ? <span className="badge badge-danger">Failed</span> : 
                     <span className="badge badge-warning">{n.status}</span>}
                  </td>
                  <td style={{ color: 'var(--text-secondary)', fontSize: '0.85rem' }}>
                    {new Date(n.created_at).toLocaleString()}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </Layout>
  );
}
