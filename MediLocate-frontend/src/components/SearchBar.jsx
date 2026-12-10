function SearchBar({ value, onChange, onSubmit }) {
  return (
    <form className="search-form" onSubmit={onSubmit} role="search">
      <label className="visually-hidden" htmlFor="hospital-search">Care needed, hospital name or place</label>
      <span className="search-icon" aria-hidden="true">⌕</span>
      <input id="hospital-search" type="search" maxLength={200} placeholder="What care do you need, and where?" value={value} onChange={(event) => onChange(event.target.value)} />
      <button type="submit">Search <span aria-hidden="true">→</span></button>
    </form>
  )
}

export default SearchBar
