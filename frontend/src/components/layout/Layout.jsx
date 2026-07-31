import { useState, useEffect } from 'react';
import Sidebar from './Sidebar';
import TopBar from './TopBar';
import { prescriptionsApi } from '../../services/api';
import { tallyApi } from '../../services/api';
import toast from 'react-hot-toast';

export default function Layout({ children, topBarProps = {} }) {
  const [badges, setBadges] = useState({});
  const [syncing, setSyncing] = useState(false);
  const [tallyConnected, setTallyConnected] = useState(false);

  useEffect(() => {
    prescriptionsApi.summary()
      .then(r => setBadges({ flagged: r.data.flagged }))
      .catch(() => {});
  }, []);

  const handleSync = async () => {
    setSyncing(true);
    try {
      const res = await tallyApi.syncFull();
      toast.success(`Tally sync complete — ${res.data.stock?.synced || 0} stock, ${res.data.sales?.synced || 0} sales`);
      setTallyConnected(true);
    } catch {
      toast.error('Tally sync failed — is Tally running on port 9000?');
      setTallyConnected(false);
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div className="app-layout">
      <Sidebar badges={badges} />
      <div className="main-content">
        <TopBar {...topBarProps} onSync={handleSync} syncing={syncing} connected={tallyConnected} />
        <div className="page-container">{children}</div>
      </div>
    </div>
  );
}
