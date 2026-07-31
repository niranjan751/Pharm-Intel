import { NavLink, useNavigate } from 'react-router-dom';
import {
  LayoutDashboard, ClipboardList, Package, Users, TrendingUp,
  FileText, Bell, Settings, LogOut, Pill, ShieldAlert
} from 'lucide-react';
import useAuthStore from '../../store/authStore';

const navItems = [
  { label: 'Core', section: true },
  { to: '/', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/prescriptions', label: 'Rx Compliance', icon: ShieldAlert, badgeKey: 'flagged' },
  { to: '/batches', label: 'Batch & Expiry', icon: Package },
  { to: '/customers', label: 'Customers', icon: Users },
  { to: '/restock', label: 'Smart Restock', icon: TrendingUp },
  { label: 'Tools', section: true },
  { to: '/reports', label: 'Reports & Export', icon: FileText },
  { to: '/notifications', label: 'Notifications', icon: Bell },
  { label: 'System', section: true },
  { to: '/products', label: 'Drug Master', icon: Pill },
  { to: '/settings', label: 'Settings / Tally', icon: Settings },
];

export default function Sidebar({ badges = {} }) {
  const { user, logout } = useAuthStore();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  return (
    <aside className="sidebar">
      <div className="sidebar-logo">
        <div className="sidebar-logo-icon">💊</div>
        <div>
          <div className="sidebar-logo-text">Pharmacy Intel</div>
          <div className="sidebar-logo-sub">Intelligence Layer</div>
        </div>
      </div>

      <nav className="sidebar-nav">
        {navItems.map((item, idx) =>
          item.section ? (
            <div key={idx} className="nav-section-label">{item.label}</div>
          ) : (
            <NavLink
              key={item.to}
              to={item.to}
              end={item.to === '/'}
              className={({ isActive }) => `nav-item${isActive ? ' active' : ''}`}
            >
              <item.icon className="nav-icon" size={18} />
              {item.label}
              {item.badgeKey && badges[item.badgeKey] > 0 && (
                <span className="nav-badge">{badges[item.badgeKey]}</span>
              )}
            </NavLink>
          )
        )}
      </nav>

      <div style={{ padding: '1rem 0.75rem', borderTop: '1px solid var(--border)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px', marginBottom: '0.75rem' }}>
          <div className="avatar">{user?.name?.[0]?.toUpperCase() || 'U'}</div>
          <div>
            <div style={{ fontSize: '0.8rem', fontWeight: 600 }}>{user?.name || 'User'}</div>
            <div style={{ fontSize: '0.7rem', color: 'var(--text-muted)', textTransform: 'capitalize' }}>{user?.role}</div>
          </div>
        </div>
        <button className="btn btn-secondary w-full btn-sm" onClick={handleLogout}>
          <LogOut size={14} /> Logout
        </button>
      </div>
    </aside>
  );
}
