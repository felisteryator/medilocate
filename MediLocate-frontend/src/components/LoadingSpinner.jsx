function LoadingSpinner({ label = 'Loading…' }) {
  return <div className="loading-indicator" role="status"><span className="spinner" aria-hidden="true" />{label}</div>
}

export default LoadingSpinner
