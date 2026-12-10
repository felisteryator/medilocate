import { Link } from 'react-router-dom'

function About() {
  return (
    <div className="info-page">
      <section className="info-hero">
        <p className="eyebrow">About MediLocate</p>
        <h1>Helping people find care with more confidence.</h1>
        <p>MediLocate brings hospital information and resource availability together, so people can make a more informed call about where to seek care.</p>
      </section>
      <section className="info-content">
        <div>
          <p className="eyebrow">Why we’re building this</p>
          <h2>Finding the right facility should take less guesswork.</h2>
        </div>
        <p>When people need care, they may have to contact or visit multiple hospitals to find the services and equipment they need. MediLocate is designed to make that information easier to find in one place.</p>
      </section>
      <section className="info-steps" aria-label="How MediLocate works">
        <article><span>01</span><h2>Search</h2><p>Look for a hospital by name, town, or the care and resources you need.</p></article>
        <article><span>02</span><h2>Compare</h2><p>Review hospital details and the latest reported availability information.</p></article>
        <article><span>03</span><h2>Confirm</h2><p>Contact the hospital before traveling, since availability can change.</p></article>
      </section>
      <section className="info-callout"><div><p className="eyebrow">Need help?</p><h2>We’re here to hear from you.</h2></div><Link className="contact-button contact-button--primary" to="/contact">Contact MediLocate <span aria-hidden="true">→</span></Link></section>
    </div>
  )
}

export default About
