/* ================================================
   F03 — src/components/layout/AppLayout.jsx
   Layout wrapper: Sidebar + Topbar + <Outlet/>
   Dùng cho tất cả authenticated pages
   ================================================ */

import { useState } from 'react'
import { Outlet } from 'react-router-dom'
import Sidebar from './Sidebar'
import Topbar  from './Topbar'

export default function AppLayout() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  return (
    <div className="app-layout fade-in">
      <Sidebar
        mobileOpen={mobileMenuOpen}
        onClose={() => setMobileMenuOpen(false)}
      />
      {mobileMenuOpen && (
        <div
          className="sidebar-backdrop"
          onClick={() => setMobileMenuOpen(false)}
          aria-hidden="true"
        />
      )}
      <Topbar onMenuToggle={() => setMobileMenuOpen((v) => !v)} />
      <main className="main-content">
        <Outlet />
      </main>
    </div>
  )
}
