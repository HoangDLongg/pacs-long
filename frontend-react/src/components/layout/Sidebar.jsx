/* ================================================
   F01 — src/components/layout/Sidebar.jsx
   Menu sidebar — filtered by user role
   ================================================ */

import { useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '@/hooks/useAuth'
import AppIcon from '@/components/ui/AppIcon'

/**
 * Menu items theo role (spec kit)
 * Admin:      Worklist | Search | Admin
 * Doctor:     Worklist | Search
 * Technician: Worklist
 * Patient:    My Studies
 */
const ALL_ROLES = ['admin', 'doctor', 'technician', 'patient']

const MENU_ITEMS = [
  {
    path: '/worklist',
    label: 'Worklist',
    icon: 'worklist',
    roles: ['admin', 'doctor', 'technician'],
  },
  {
    path: '/search',
    label: 'Tìm kiếm',
    icon: 'search',
    roles: ['admin', 'doctor'],
  },
  {
    path: '/chat',
    label: 'AI Chat',
    icon: 'chat',
    roles: ['admin', 'doctor'],
  },
  {
    path: '/my-studies',
    label: 'Ca của tôi',
    icon: 'studies',
    roles: ['patient'],
  },
  {
    path: '/admin',
    label: 'Quản trị',
    icon: 'admin',
    roles: ['admin'],
  },
  {
    path: '/help',
    label: 'Hướng dẫn',
    icon: 'help',
    roles: ALL_ROLES,
  },
  {
    path: '/change-password',
    label: 'Đổi mật khẩu',
    icon: 'password',
    roles: ALL_ROLES,
  },
]

export default function Sidebar({ mobileOpen = false, onClose }) {
  const { user, logout } = useAuth()
  const location = useLocation()
  const navigate = useNavigate()

  const role = user?.role || 'doctor'
  const visibleItems = MENU_ITEMS.filter(item => item.roles.includes(role))

  // Lấy chữ cái đầu cho avatar
  const initials = (user?.full_name || user?.username || 'U')
    .split(' ')
    .map(w => w[0])
    .join('')
    .slice(0, 2)
    .toUpperCase()

  function handleLogout() {
    onClose?.()
    logout()
    navigate('/login', { replace: true })
  }

  function handleNav(path) {
    navigate(path)
    onClose?.()
  }

  return (
    <aside className={`sidebar${mobileOpen ? ' sidebar--open' : ''}`}>

      {/* Header: Logo + Title */}
      <div className="sidebar__header">
        <img src="/logo.svg" alt="PACS++" className="sidebar__logo" />
        <div>
          <div className="sidebar__title">PACS++</div>
          <div className="sidebar__subtitle">System Hospitals</div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="sidebar__nav">
        {visibleItems.map(item => {
          const isActive = location.pathname === item.path ||
            location.pathname.startsWith(item.path + '/')

          return (
            <button
              key={item.path}
              className={`sidebar__link${isActive ? ' sidebar__link--active' : ''}`}
              onClick={() => handleNav(item.path)}
              id={`nav-${item.path.replace('/', '')}`}
            >
              <AppIcon name={item.icon} className="sidebar__icon" size={18} />
              <span className="sidebar__label">{item.label}</span>
            </button>
          )
        })}
      </nav>

      {/* Footer: User info + CV + Logout */}
      <div className="sidebar__footer">
        <a
          href="/api/cv"
          target="_blank"
          rel="noopener noreferrer"
          className="sidebar__link"
          style={{ marginBottom: '4px', textDecoration: 'none' }}
        >
          <AppIcon name="report" className="sidebar__icon" size={18} />
          <span className="sidebar__label">CV of me</span>
        </a>
        <div className="sidebar__user">
          <div className="sidebar__avatar">{initials}</div>
          <div>
            <div className="sidebar__user-name">{user?.full_name || user?.username}</div>
            <div className="sidebar__user-role">{role}</div>
          </div>
        </div>
        <button
          id="btn-logout"
          className="btn btn-secondary btn-block sidebar__logout"
          onClick={handleLogout}
        >
          <AppIcon name="logout" size={16} />
          Đăng xuất
        </button>
      </div>

    </aside>
  )
}
