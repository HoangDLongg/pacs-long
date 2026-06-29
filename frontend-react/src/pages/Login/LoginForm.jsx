/* ================================================
   LoginForm — compact form inside floating card
   ================================================ */

import { useState } from 'react'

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
    </div>
  )
}
