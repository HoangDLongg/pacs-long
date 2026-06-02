/* ================================================
   src/pages/Admin/index.jsx
   Admin Panel — Quản lý users + thông tin hệ thống
   Route: /admin — role=admin only (RoleGuard trong App.jsx)
   Spec: UC16 (xem users), UC17 (system info)
   ================================================ */

import { useState, useEffect } from 'react'

const TOKEN_KEY = 'pacs_token'

function authHeaders() {
  const token = localStorage.getItem(TOKEN_KEY)
  return { Authorization: `Bearer ${token}` }
}

// ---- Role badge colors ----
const ROLE_MAP = {
  admin:       { label: 'Admin',       cls: 'badge badge--danger' },
  doctor:      { label: 'Bác sĩ',     cls: 'badge badge--info' },
  technician:  { label: 'Kỹ thuật',   cls: 'badge badge--warning' },
  patient:     { label: 'Bệnh nhân',  cls: 'badge badge--success' },
}

function PasswordCell({ value }) {
  const [show, setShow] = useState(false)
  return (
    <span className="password-cell">
      <code className="mono-data">{show ? value : '······'}</code>
      <button
        type="button"
        className="password-toggle"
        onClick={() => setShow(s => !s)}
        title={show ? 'An mat khau' : 'Hien mat khau'}
      >
        {show ? 'Hide' : 'Show'}
      </button>
    </span>
  )
}

export default function AdminPage() {
  const [users, setUsers]       = useState([])
  const [system, setSystem]     = useState(null)
  const [loading, setLoading]   = useState(true)
  const [error, setError]       = useState(null)

  useEffect(() => {
    Promise.all([
      fetch('/api/admin/users', { headers: authHeaders() }).then(r => r.json()),
      fetch('/api/admin/system', { headers: authHeaders() }).then(r => r.json()),
    ])
      .then(([userData, sysData]) => {
        setUsers(userData.users || [])
        setSystem(sysData)
      })
      .catch(err => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return (
      <div className="viewer-state">
        <div className="spinner" />
        <p>Đang tải...</p>
      </div>
    )
  }

  if (error) {
    return (
      <div className="alert alert--error">
        <span>{error}</span>
      </div>
    )
  }

  return (
    <div className="page-content">

      {/* ---- Header ---- */}
      <div className="page-header">
        <div>
          <h1 className="page-header__title">Quản trị hệ thống</h1>
          <p className="page-header__subtitle">Quản lý tài khoản và thông tin hệ thống</p>
        </div>
      </div>

      {/* ---- System Stats ---- */}
      {system && (
        <div className="stat-grid">
          <div className="stat-card">
            <div className="stat-card__value mono-data">{system.users}</div>
            <div className="stat-card__label">Tài khoản</div>
          </div>
          <div className="stat-card">
            <div className="stat-card__value mono-data">{system.patients}</div>
            <div className="stat-card__label">Bệnh nhân</div>
          </div>
          <div className="stat-card">
            <div className="stat-card__value mono-data">{system.studies}</div>
            <div className="stat-card__label">Ca chụp</div>
          </div>
          <div className="stat-card">
            <div className="stat-card__value mono-data">{system.reports}</div>
            <div className="stat-card__label">Báo cáo</div>
          </div>
        </div>
      )}

      {/* ---- Role breakdown ---- */}
      {system?.roles && (
        <div className="card card--mb-6">
          <div className="card__header">
            <h3>Phân bổ vai trò</h3>
          </div>
          <div className="card__body">
            <div className="role-breakdown">
              <span>Admin: <strong className="mono-data">{system.roles.admins}</strong></span>
              <span>Bác sĩ: <strong className="mono-data">{system.roles.doctors}</strong></span>
              <span>Kỹ thuật: <strong className="mono-data">{system.roles.technicians}</strong></span>
              <span>Bệnh nhân: <strong className="mono-data">{system.roles.patients}</strong></span>
            </div>
          </div>
        </div>
      )}

      {/* ---- Users Table ---- */}
      <div className="card">
        <div className="card__header">
          <h3>Danh sách tài khoản ({users.length})</h3>
        </div>
        <div className="table-wrapper">
          <table className="data-table">
            <thead>
              <tr>
                <th>ID</th>
                <th>Username</th>
                <th>Họ tên</th>
                <th>Vai trò</th>
                <th>Trạng thái</th>
                <th>Ngày tạo</th>
              </tr>
            </thead>
            <tbody>
              {users.map(u => {
                const role = ROLE_MAP[u.role] || { label: u.role, cls: 'badge' }
                return (
                  <tr key={u.id}>
                    <td className="mono-data">{u.id}</td>
                    <td><strong>{u.username}</strong></td>
                    <td>{u.full_name || '-'}</td>
                    <td><span className={role.cls}>{role.label}</span></td>
                    <td>
                      <span className={u.is_active ? 'badge badge--success' : 'badge badge--danger'}>
                        {u.is_active ? 'Hoạt động' : 'Khóa'}
                      </span>
                    </td>
                    <td className="mono-data">{u.created_at ? new Date(u.created_at).toLocaleDateString('vi-VN') : '-'}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* ---- Default accounts info ---- */}
      <div className="card card--mt-6">
        <div className="card__header">
          <h3>Tài khoản mặc định</h3>
        </div>
        <div className="table-wrapper">
          <table className="data-table">
            <thead>
              <tr>
                <th>Username</th>
                <th>Password</th>
                <th>Vai trò</th>
              </tr>
            </thead>
            <tbody>
              <tr><td className="mono-data">admin</td><td><PasswordCell value="admin123" /></td><td>Quản trị viên</td></tr>
              <tr><td className="mono-data">dr.nam</td><td><PasswordCell value="doctor123" /></td><td>Bác sĩ</td></tr>
              <tr><td className="mono-data">dr.lan</td><td><PasswordCell value="doctor123" /></td><td>Bác sĩ</td></tr>
              <tr><td className="mono-data">tech.hung</td><td><PasswordCell value="tech123" /></td><td>Kỹ thuật viên</td></tr>
              <tr><td className="mono-data">tech.mai</td><td><PasswordCell value="tech123" /></td><td>Kỹ thuật viên</td></tr>
            </tbody>
          </table>
        </div>
      </div>

    </div>
  )
}
