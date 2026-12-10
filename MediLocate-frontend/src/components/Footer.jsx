import { Link } from 'react-router-dom'

const CURRENT_YEAR = new Date().getFullYear()

function Footer() {
  return (
    <footer className="site-footer">
      <Link className="brand brand--footer" to="/"><span>Medi<span>Locate</span></span></Link>
      <nav aria-label="Footer">
        <Link to="/about">About</Link>
        <Link to="/contact">Contact</Link>
        <Link to="/partner-with-medilocate">For hospitals</Link>
        <Link to="/login">Staff sign in</Link>
      </nav>
      <span>© {CURRENT_YEAR} MediLocate</span>
    </footer>
  )
}

export default Footer
