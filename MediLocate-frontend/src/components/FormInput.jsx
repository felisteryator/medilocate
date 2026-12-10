function FormInput({ label, as = 'input', hint, className = '', children, ...props }) {
  const wrapperClass = ['form-field', className].filter(Boolean).join(' ')
  return (
    <label className={wrapperClass}>
      {label}
      {as === 'textarea' ? <textarea {...props} /> : as === 'select' ? <select {...props}>{children}</select> : <input {...props} />}
      {hint && <span className="form-field__hint">{hint}</span>}
    </label>
  )
}

export default FormInput
