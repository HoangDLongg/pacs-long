/* ================================================
   LoginForm — compact form inside floating card
   ================================================ */

import { useState } from 'react'

// Tai khoan demo cho nha tuyen dung / nguoi xem (du lieu cong khai TCIA, ViX-Ray)
const DEMO_ACCOUNTS = [
  { label: 'Bac si', username: 'bacsi.demo', password: 'Demo@2026' },
  { label: 'Ky thuat vien', username: 'ktv.demo', password: 'Demo@2026' },
  { label: 'Benh nhan', username: 'AP-95DK', password: 'AP-95DK@' },
]

export default function LoginForm({ onSubmit, loading, error }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')

  function handleSubmit(e) {
    e.preventDefault()
    if (!username.trim() || !password) return
    onSubmit(username.trim(), password)
  }

  return (
    <div>
      {/* Form */}
      <form id="login-form" onSubmit={handleSubmit}>
        <div className="login-form">
          {/* Username */}
          <div>
            <label className="login-form__label">
              Tai khoan
            </label>
            <input
              id="input-username"
              type="text"
              className="login-form__input"
              placeholder="Nhap username"
              value={username}
              onChange={e => setUsername(e.target.value)}
              autoComplete="username"
              autoFocus
              disabled={loading}
            />
          </div>

          {/* Password */}
          <div>
            <label className="login-form__label">
              Mat khau
            </label>
            <input
              id="input-password"
              type="password"
              className="login-form__input"
              placeholder="Nhap mat khau"
              value={password}
              onChange={e => setPassword(e.target.value)}
              autoComplete="current-password"
              disabled={loading}
            />
          </div>

          {/* Error */}
          {error && (
            <div className="login-form__error">
              {error}
            </div>
          )}

          {/* Submit */}
          <button
            id="btn-login-submit"
            type="submit"
            disabled={loading || !username.trim() || !password}
            className="login-form__submit"
          >
            {loading ? 'Dang dang nhap...' : 'Dang nhap'}
          </button>
        </div>
      </form>

      {/* Demo accounts */}
      <div style={{ marginTop: '1.25rem', paddingTop: '1rem', borderTop: '1px dashed rgba(127,127,127,0.35)' }}>
        <div style={{ fontSize: '0.8rem', opacity: 0.75, marginBottom: '0.5rem', textAlign: 'center' }}>
          Dung thu nhanh voi tai khoan demo
        </div>
        <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', justifyContent: 'center' }}>
          {DEMO_ACCOUNTS.map(acc => (
            <button
              key={acc.username}
              type="button"
              disabled={loading}
              onClick={() => { setUsername(acc.username); setPassword(acc.password); onSubmit(acc.username, acc.password) }}
              title={`${acc.username} / ${acc.password}`}
              style={{
                padding: '0.4rem 0.75rem', borderRadius: '999px', fontSize: '0.8rem', cursor: 'pointer',
                border: '1px solid rgba(59,130,246,0.5)', background: 'rgba(59,130,246,0.08)', color: 'inherit',
              }}
            >
              {acc.label}
            </button>
          ))}
        </div>
        <div style={{ marginTop: '0.75rem', textAlign: 'center' }}>
          <a
            href="/api/cv"
            target="_blank"
            rel="noopener noreferrer"
            style={{
              display: 'inline-block', padding: '0.35rem 0.9rem', borderRadius: '999px',
              fontSize: '0.8rem', textDecoration: 'none', color: '#93c5fd',
              border: '1px solid rgba(147,197,253,0.4)', background: 'rgba(147,197,253,0.06)',
            }}
          >
            CV of me
          </a>
        </div>
      </div>
    </div>
  )
}
