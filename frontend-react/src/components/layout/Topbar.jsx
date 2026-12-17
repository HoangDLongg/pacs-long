/* ================================================
   F02 — src/components/layout/Topbar.jsx
   Top bar: page title + user role badge
   ================================================ */

import { useLocation } from 'react-router-dom'
import { useAuth } from '@/hooks/useAuth'
import AppIcon from '@/components/ui/AppIcon'

/**
 * Map route → page title
 */
const PAGE_TITLES = {
  '/worklist': 'Worklist',
  '/viewer': 'DICOM Viewer',
  '/report': 'Báo cáo chẩn đoán',
  '/search': 'Tìm kiếm thông minh',
  '/my-studies': 'Ca của tôi',
  '/admin': 'Quản trị hệ thống',
  '/help': 'Hướng dẫn',
  '/change-password': 'Đổi mật khẩu',
  '/chat': 'AI Chat',
  '/compare': 'So sánh ca',
}

function getPageTitle(pathname) {
  // Exact match
  if (PAGE_TITLES[pathname]) return PAGE_TITLES[pathname]
  // Prefix match (e.g. /viewer/123)
  for (const [path, title] of Object.entries(PAGE_TITLES)) {
    if (pathname.startsWith(path)) return title
  }
  return 'PACS++'
}

export default function Topbar({ onMenuToggle }) {
  const { user } = useAuth()
  const location = useLocation()

  const pageTitle = getPageTitle(location.pathname)
  const role = user?.role || 'doctor'

  return (
    <header className="topbar">

      <div className="topbar__left">
        <button
          type="button"
          className="topbar__menu-btn"
          onClick={onMenuToggle}
          aria-label="Mở menu điều hướng"
        >
          <AppIcon name="menu" size={20} />
        </button>
        <span className="topbar__breadcrumb">PACS++ /</span>
        <h1 className="topbar__page-title">{pageTitle}</h1>
      </div>

      <div className="topbar__right">
        <span className="topbar__user-chip">
          <AppIcon name="user" size={16} />
          <span className="topbar__user-name">{user?.full_name || user?.username}</span>
        </span>
        <span className={`role-badge role-badge--${role}`}>
          {role}
        </span>
      </div>

    </header>
  )
}
