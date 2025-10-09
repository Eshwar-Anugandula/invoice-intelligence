import React from 'react';

/**
 * Error Boundary Component
 * Catches JavaScript errors anywhere in the component tree and displays a fallback UI.
 * This prevents the entire app from crashing when a component error occurs.
 * 
 * React Best Practice: Wrap your app in an error boundary for production resilience.
 */
class ErrorBoundary extends React.Component {
  constructor(props) {
    super(props);
    this.state = { 
      hasError: false, 
      error: null,
      errorInfo: null 
    };
  }

  static getDerivedStateFromError(error) {
    // Update state so the next render will show the fallback UI
    return { hasError: true };
  }

  componentDidCatch(error, errorInfo) {
    // Log error to console (in production, send to error tracking service)
    console.error('Error caught by boundary:', error, errorInfo);
    
    this.setState({
      error: error,
      errorInfo: errorInfo
    });

    // TODO: Log to error tracking service (e.g., Sentry)
    // logErrorToService(error, errorInfo);
  }

  handleReset = () => {
    this.setState({ 
      hasError: false, 
      error: null,
      errorInfo: null 
    });
    // Reload the page to reset app state
    window.location.reload();
  };

  render() {
    if (this.state.hasError) {
      // Fallback UI when error occurs
      return (
        <div style={{
          display: 'flex',
          flexDirection: 'column',
          justifyContent: 'center',
          alignItems: 'center',
          height: '100vh',
          backgroundColor: '#0f1220',
          color: '#fff',
          padding: '20px',
          textAlign: 'center'
        }}>
          <div style={{ marginBottom: '20px', fontSize: '48px' }}>⚠️</div>
          <h1 style={{ fontSize: '24px', marginBottom: '10px' }}>
            Oops! Something went wrong
          </h1>
          <p style={{ 
            color: '#9ca3af', 
            marginBottom: '30px',
            maxWidth: '500px' 
          }}>
            We're sorry for the inconvenience. The application encountered an unexpected error.
          </p>
          
          {process.env.NODE_ENV === 'development' && this.state.error && (
            <details style={{
              marginBottom: '20px',
              padding: '15px',
              backgroundColor: '#1f2937',
              borderRadius: '8px',
              maxWidth: '600px',
              textAlign: 'left',
              fontSize: '12px',
              fontFamily: 'monospace'
            }}>
              <summary style={{ cursor: 'pointer', marginBottom: '10px', color: '#f59e0b' }}>
                Error Details (Development Mode)
              </summary>
              <div style={{ color: '#ef4444' }}>
                <strong>Error:</strong> {this.state.error.toString()}
              </div>
              {this.state.errorInfo && (
                <div style={{ marginTop: '10px', color: '#9ca3af' }}>
                  <strong>Component Stack:</strong>
                  <pre style={{ 
                    whiteSpace: 'pre-wrap', 
                    wordBreak: 'break-word',
                    marginTop: '5px' 
                  }}>
                    {this.state.errorInfo.componentStack}
                  </pre>
                </div>
              )}
            </details>
          )}

          <button
            onClick={this.handleReset}
            style={{
              padding: '12px 24px',
              fontSize: '16px',
              backgroundColor: '#3b82f6',
              color: '#fff',
              border: 'none',
              borderRadius: '8px',
              cursor: 'pointer',
              fontWeight: '500',
              transition: 'background-color 0.2s'
            }}
            onMouseOver={(e) => e.target.style.backgroundColor = '#2563eb'}
            onMouseOut={(e) => e.target.style.backgroundColor = '#3b82f6'}
          >
            🔄 Reload Application
          </button>

          <p style={{ 
            marginTop: '30px', 
            fontSize: '14px', 
            color: '#6b7280' 
          }}>
            If the problem persists, please contact support.
          </p>
        </div>
      );
    }

    return this.props.children;
  }
}

export default ErrorBoundary;

