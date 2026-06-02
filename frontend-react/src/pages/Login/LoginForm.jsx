/* ================================================
   LoginForm — compact form inside floating card
   ================================================ */

import { useState } from 'react'

const TEST_ACCOUNTS = [
  { username: 'admin',     password: 'admin123',  label: 'Admin'          },
  { username: 'dr.nam',    password: 'doctor123', label: 'Bac si'         },
  { username: 'tech.hung', password: 'tech123',   label: 'Ky thuat vien' },
]

export default function LoginForm({ onSubmit, loading, error }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')

  function handleSubmit(e) {
    e.preventDefault()
    if (!username.trim() || !password) return
    onSubmit(username.trim(), password)
  }

  function fillTestAccount(account) {
    setUsername(account.username)
    setPassword(account.password)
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

      {/* Divider */}
      <div className="login-form__divider" />

      {/* Test accounts */}
      <div>
        <p className="login-form__test-label">
          Test nhanh
        </p>
        <div className="login-form__test-row">
          {TEST_ACCOUNTS.map(account => (
            <button
              key={account.username}
              type="button"
              onClick={() => fillTestAccount(account)}
              disabled={loading}
              className="login-form__test-btn"
            >
              <div className="login-form__test-username">
                {account.username}
              </div>
              <div className="login-form__test-role">
                {account.label}
              </div>
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
