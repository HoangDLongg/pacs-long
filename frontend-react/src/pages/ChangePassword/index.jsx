/* ================================================
   src/pages/ChangePassword/index.jsx — Task 3.5
   Đổi mật khẩu (bắt buộc cho patient lần đầu)
   Route: /change-password
   ================================================ */

import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '@/hooks/useAuth'

const API = import.meta.env.VITE_API_URL || ''

export default function ChangePasswordPage() {
  const navigate = useNavigate()
  const { user, token } = useAuth()

  const [oldPw, setOldPw] = useState('')
  const [newPw, setNewPw] = useState('')
  const [confirmPw, setConfirmPw] = useState('')
  const [error, setError] = useState(null)
  const [success, setSuccess] = useState(false)
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError(null)

    if (newPw.length < 8) {
      setError('Mật khẩu mới phải ≥ 8 ký tự')
      return
    }
    if (newPw !== confirmPw) {
      setError('Mật khẩu xác nhận không khớp')
      return
    }

    setLoading(true)
    try {
      const resp = await fetch(`${API}/api/auth/change-password`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'Authorization': `Bearer ${token}`,
        },
        body: JSON.stringify({ old_password: oldPw, new_password: newPw }),
      })
      const data = await resp.json()

      if (!resp.ok) {
        setError(data.detail || 'Đổi mật khẩu thất bại')
        return
      }

      setSuccess(true)
      setTimeout(() => {
        navigate(user?.role === 'patient' ? '/my-studies' : '/worklist')
      }, 1500)
    } catch (err) {
      setError(err.message)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="page-content" style={{ maxWidth: 480, margin: '0 auto' }}>
      <div className="card">
        <h1 style={{ marginBottom: 'var(--space-4)' }}>🔑 Đổi mật khẩu</h1>

        {user?.must_change_password && (
          <div className="alert alert--warning" style={{ marginBottom: 'var(--space-4)' }}>
            Tài khoản của bạn sử dụng mật khẩu mặc định. Vui lòng đổi để bảo mật.
          </div>
        )}

        {success ? (
          <div className="alert alert--success">
            Đổi mật khẩu thành công! Đang chuyển hướng...
          </div>
        ) : (
          <form onSubmit={handleSubmit}>
            {error && (
              <div className="alert alert--error" style={{ marginBottom: 'var(--space-3)' }}>
                {error}
              </div>
            )}

            <div className="form-group">
              <label className="form-label" htmlFor="old-pw">Mật khẩu cũ</label>
              <input
                id="old-pw"
                type="password"
                className="form-input"
                value={oldPw}
                onChange={(e) => setOldPw(e.target.value)}
                required
                autoFocus
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="new-pw">Mật khẩu mới (≥ 8 ký tự)</label>
              <input
                id="new-pw"
                type="password"
                className="form-input"
                value={newPw}
                onChange={(e) => setNewPw(e.target.value)}
                required
                minLength={8}
              />
            </div>

            <div className="form-group">
              <label className="form-label" htmlFor="confirm-pw">Xác nhận mật khẩu mới</label>
              <input
                id="confirm-pw"
                type="password"
                className="form-input"
                value={confirmPw}
                onChange={(e) => setConfirmPw(e.target.value)}
                required
              />
            </div>

            <button
              type="submit"
              className="btn btn--primary"
              disabled={loading}
              style={{ width: '100%', marginTop: 'var(--space-3)' }}
            >
              {loading ? 'Đang xử lý...' : 'Đổi mật khẩu'}
            </button>
          </form>
        )}
      </div>
    </div>
  )
}
