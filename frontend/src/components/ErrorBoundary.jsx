import { Component } from 'react'
import SomethingWentWrong from './SomethingWentWrong.jsx'

class ErrorBoundary extends Component {
  state = { hasError: false }

  static getDerivedStateFromError() {
    return { hasError: true }
  }

  componentDidCatch(error, errorInfo) {
    console.error('Application render failed:', error, errorInfo)
  }

  render() {
    if (this.state.hasError) {
      return <SomethingWentWrong onRetry={() => window.location.reload()} />
    }

    return this.props.children
  }
}

export default ErrorBoundary