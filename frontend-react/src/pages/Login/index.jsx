/* ================================================
   Login Page — Full background + floating card
   ================================================ */

import { useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '@/hooks/useAuth'
import { getHomePath } from '@/utils/homePath'
import LoginForm from './LoginForm'

export default function LoginPage() {
  const { login, loading, error, isAuthenticated, user } = useAuth()
  const navigate = useNavigate()

  useEffect(() => {
    if (isAuthenticated && user?.role) {
      navigate(getHomePath(user.role), { replace: true })
    }
  }, [isAuthenticated, user?.role, navigate])

  async function handleLogin(username, password) {
    try {
      const me = await login(username, password)
      navigate(getHomePath(me?.role), { replace: true })
    } catch { }
  }

  return (
    <div className="login-page">
      {/* Background image full screen */}
      <img
        src="/benhvien.jpg"
        alt="Hospital background"
        className="login-page__bg"
      />

      {/* Dark overlay */}
      <div className="login-page__overlay" />

      {/* Floating login card */}
      <div className="login-card">
        {/* Logo + Title */}
        <div className="login-card__logo-wrap">
          <img
            src="/logo.svg"
            alt="PACS++"
            className="login-card__logo"
          />
        </div>

        {/* Login form */}
        <LoginForm
          onSubmit={handleLogin}
          loading={loading}
          error={error}
        />
      </div>

      {/* Bottom version */}
      <p className="login-page__version">
        v2.0 PACS++ System Hospitals
      </p>
    </div>
  )
}
