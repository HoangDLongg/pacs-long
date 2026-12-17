/* ================================================
   src/pages/Help/index.jsx — Task 3.8
   Onboarding 1 trang: 4 role, ví dụ RAG, upload DICOM, viết BC
   Route: /help
   ================================================ */

import { useNavigate } from 'react-router-dom'
import { useAuth } from '@/hooks/useAuth'

export default function HelpPage() {
  const navigate = useNavigate()
  const { user } = useAuth()

  const roleGuides = [
    {
      role: 'doctor',
      title: 'Bác sĩ',
      icon: '',
      tasks: [
        'Xem danh sách ca chụp (Worklist)',
        'Viết báo cáo chẩn đoán',
        'Tìm kiếm ca tương tự bằng RAG',
        'Xuất PDF báo cáo',
      ],
    },
    {
      role: 'technician',
      title: 'Kỹ thuật viên',
      icon: '',
      tasks: [
        'Upload file DICOM (.dcm)',
        'Xem Worklist và trạng thái ca',
        'Xem ảnh DICOM (Viewer)',
      ],
    },
    {
      role: 'admin',
      title: 'Quản trị viên',
      icon: '',
      tasks: [
        'Quản lý tài khoản người dùng',
        'Xem thống kê hệ thống',
        'Truy cập toàn bộ tính năng',
      ],
    },
    {
      role: 'patient',
      title: 'Bệnh nhân',
      icon: '',
      tasks: [
        'Xem ca chụp của mình',
        'Đọc kết quả báo cáo',
        'Xem ảnh DICOM',
      ],
    },
  ]

  const ragExamples = [
    { query: 'tổn thương phổi dạng nốt', desc: 'Tìm ca có nốt phổi' },
    { query: 'tràn dịch màng phổi', desc: 'Tìm ca tràn dịch' },
    { query: 'viêm phổi', desc: 'Tìm ca viêm phổi' },
  ]

  return (
    <div className="page-content">
      <div className="page-header">
        <div>
          <h1 className="page-header__title">Hướng dẫn sử dụng PACS++</h1>
          <p className="page-header__subtitle">
            Hệ thống quản lý ảnh y khoa thông minh
          </p>
        </div>
        <button className="btn btn--ghost btn--sm" onClick={() => navigate(-1)}>
          Quay lại
        </button>
      </div>

      {/* Role guides */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 'var(--space-4)' }}>
        {roleGuides.map((rg) => (
          <div
            key={rg.role}
            className="card"
            style={{
              border: user?.role === rg.role ? '2px solid var(--primary)' : undefined,
              opacity: user?.role === rg.role ? 1 : 0.8,
            }}
          >
            <h3 style={{ marginBottom: 'var(--space-2)' }}>
              {rg.icon} {rg.title}
              {user?.role === rg.role && (
                <span className="badge badge--success" style={{ marginLeft: '8px', fontSize: '0.7em' }}>
                  Bạn
                </span>
              )}
            </h3>
            <ul style={{ paddingLeft: '1.2em', margin: 0 }}>
              {rg.tasks.map((t, i) => (
                <li key={i} style={{ marginBottom: '4px' }}>{t}</li>
              ))}
            </ul>
          </div>
        ))}
      </div>

      {/* RAG examples */}
      <div className="card" style={{ marginTop: 'var(--space-5)' }}>
        <h2 style={{ marginBottom: 'var(--space-3)' }}>Ví dụ tìm kiếm RAG</h2>
        <p style={{ marginBottom: 'var(--space-3)', color: 'var(--text-secondary)' }}>
          Gõ câu hỏi tự nhiên bằng tiếng Việt hoặc tiếng Anh:
        </p>
        <div style={{ display: 'flex', flexDirection: 'column', gap: 'var(--space-2)' }}>
          {ragExamples.map((ex, i) => (
            <div key={i} style={{
              display: 'flex', justifyContent: 'space-between', alignItems: 'center',
              padding: 'var(--space-2) var(--space-3)',
              background: 'var(--bg-secondary)',
              borderRadius: 'var(--radius)',
            }}>
              <code style={{ fontWeight: 600 }}>"{ex.query}"</code>
              <span style={{ color: 'var(--text-secondary)', fontSize: '0.85em' }}>{ex.desc}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Quick actions */}
      <div className="card" style={{ marginTop: 'var(--space-4)' }}>
        <h2 style={{ marginBottom: 'var(--space-3)' }}> Thao tác nhanh</h2>
        <div style={{ display: 'flex', gap: 'var(--space-3)', flexWrap: 'wrap' }}>
          <button className="btn btn--primary" onClick={() => navigate('/worklist')}>
            Worklist
          </button>
          <button className="btn btn--ghost" onClick={() => navigate('/search')}>
            Tìm kiếm RAG
          </button>
          {['admin', 'doctor'].includes(user?.role) && (
            <button className="btn btn--ghost" onClick={() => navigate('/admin')}>
              Quản trị
            </button>
          )}
        </div>
      </div>

      {/* Support */}
      <div style={{ marginTop: 'var(--space-5)', textAlign: 'center', color: 'var(--text-secondary)' }}>
        <p>Cần hỗ trợ? Liên hệ quản trị viên hoặc gửi email: <strong>hoanglong1712004@gmail.com</strong></p>
      </div>
    </div>
  )
}
