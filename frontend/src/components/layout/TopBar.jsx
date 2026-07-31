import { RefreshCw, Wifi, WifiOff } from 'lucide-react';

export default function TopBar({ title, subtitle, onSync, syncing, connected = true }) {
  return (
    <header className="topbar">
      <div>
        <div className="topbar-title">{title}</div>
        {subtitle && <div className="topbar-sub">{subtitle}</div>}
      </div>
      <div className="topbar-actions">
        <div style={{ display: 'flex', alignItems: 'center', gap: 6,
          fontSize: '0.75rem', color: connected ? 'var(--accent)' : 'var(--danger)' }}>
          {connected ? <Wifi size={14} /> : <WifiOff size={14} />}
          {connected ? 'Tally Connected' : 'Tally Offline'}
        </div>
        {onSync && (
          <button className="btn btn-secondary btn-sm" onClick={onSync} disabled={syncing}>
            <RefreshCw size={14} style={{ animation: syncing ? 'spin 1s linear infinite' : 'none' }} />
            {syncing ? 'Syncing…' : 'Sync Tally'}
          </button>
        )}
      </div>
    </header>
  );
}
