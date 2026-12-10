function Modal({ open, title, onClose, children, actions }) {
  if (!open) return null
  return (
    <div className="modal-backdrop" onMouseDown={(event) => { if (event.target === event.currentTarget) onClose() }}>
      <section className="modal-panel" role="dialog" aria-modal="true" aria-labelledby="modal-title">
        <div className="modal-panel__heading"><h2 id="modal-title">{title}</h2><button type="button" aria-label="Close dialog" onClick={onClose}>×</button></div>
        <div className="modal-panel__body">{children}</div>
        {actions && <div className="modal-panel__actions">{actions}</div>}
      </section>
    </div>
  )
}

export default Modal
