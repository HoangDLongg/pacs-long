/**
 * ErrorBoundary — Bat loi React toan cuc
 * Khi component con crash -> hien UI loi thay vi trang man hinh
 */
import { Component } from 'react'

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, error: null, errorInfo: null }
  }

  static getDerivedStateFromError(error) {
    return { hasError: true, error }
  }

  componentDidCatch(error, errorInfo) {
    this.setState({ errorInfo })
    console.error('[ErrorBoundary]', error, errorInfo)
  }

  handleReset = () => {
    this.setState({ hasError: false, error: null, errorInfo: null })
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="error-boundary">
          <div className="error-boundary__card">
            <h2 className="error-boundary__title">
              Da xay ra loi
            </h2>
            <p className="error-boundary__message">
              {this.state.error?.message || 'Ung dung gap su co khong mong muon.'}
            </p>

            <div className="error-boundary__actions">
              <button
                onClick={this.handleReset}
                className="btn btn-primary"
              >
                Thu lai
              </button>
              <button
                onClick={() => window.location.href = '/worklist'}
                className="btn btn--ghost"
              >
                Ve trang chinh
              </button>
            </div>

            {/* Dev mode: hien stack trace */}
            {import.meta.env.DEV && this.state.errorInfo && (
              <details className="error-boundary__details">
                <summary>Chi tiet loi (dev only)</summary>
                <pre className="error-boundary__stack">
                  {this.state.error?.stack}
                  {'\n\n'}
                  {this.state.errorInfo.componentStack}
                </pre>
              </details>
            )}
          </div>
        </div>
      )
    }

    return this.props.children
  }
}
