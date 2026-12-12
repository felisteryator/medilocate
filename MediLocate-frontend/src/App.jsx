import { useEffect, useState } from 'react'
import { BrowserRouter, Link, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import { getCareNeeds, searchHospitals } from './services/hospitalService.js'
import { useAuth } from './context/AuthContext.js'
import { AuthProvider } from './context/AuthProvider.jsx'
import HospitalDetails from './pages/HospitalDetails.jsx'
import Login from './pages/Login.jsx'
import About from './pages/About.jsx'
import Contact from './pages/Contact.jsx'
import HospitalAdminDashboard from './pages/HospitalAdminDashboard.jsx'
import SystemAdminDashboard from './pages/SystemAdminDashboard.jsx'
import ForgotPassword from './pages/ForgotPassword.jsx'
import ResetPassword from './pages/ResetPassword.jsx'
import ChangePassword from './pages/ChangePassword.jsx'
import Navbar from './components/Navbar.jsx'
import Footer from './components/Footer.jsx'
import HospitalCard from './components/HospitalCard.jsx'
import SearchBar from './components/SearchBar.jsx'
import SearchFilters from './components/SearchFilters.jsx'
import Pagination from './components/Pagination.jsx'
import HospitalPartnership from './pages/HospitalPartnership.jsx'
import HospitalRegistrationApplication from './pages/HospitalRegistrationApplication.jsx'
import HospitalApplicationStatus from './pages/HospitalApplicationStatus.jsx'
import ActivateHospitalAdmin from './pages/ActivateHospitalAdmin.jsx'
import './App.css'

function RouteScrollHandler() {
  const { pathname, hash } = useLocation()

  useEffect(() => {
    if (hash !== '#how-it-works') return undefined

    const frame = window.requestAnimationFrame(() => {
      document.getElementById('how-it-works')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    })

    return () => window.cancelAnimationFrame(frame)
  }, [pathname, hash])

  return null
}

const EMPTY_SEARCH = { q: '', needs: [], region: '' }

// Real searches people can try with one tap.
const EXAMPLE_SEARCHES = ['dialysis Nairobi', 'maternity Kisumu', 'ICU Mombasa', 'ventilator']

const STEPS = [
  ['1', 'Say what is needed', 'Type it, or tap the care the patient needs: ICU, dialysis, a ventilator, blood and more.'],
  ['2', 'See who has it', 'Only hospitals that report everything you asked for are shown, with fully available ones first.'],
  ['3', 'Call, then go', 'Availability changes during the day. A quick call saves a wasted trip.'],
]

function CardSkeleton() {
  return <div className="hospital-card hospital-card--skeleton" aria-hidden="true"><span /><span /><span /><span /></div>
}

function resultsHeading(applied, needLabels, hasLocation) {
  const names = applied.needs.map((key) => needLabels[key] || key)
  if (names.length) {
    const list = names.length > 1 ? `${names.slice(0, -1).join(', ')} and ${names.at(-1)}` : names[0]
    return `Hospitals with ${list}`
  }
  if (applied.q) return `Results for “${applied.q}”`
  if (applied.region) return `Hospitals in ${applied.region} County`
  return hasLocation ? 'Hospitals, nearest first' : 'Approved hospitals'
}

function HospitalListing() {
  const [draft, setDraft] = useState(EMPTY_SEARCH)
  const [applied, setApplied] = useState(EMPTY_SEARCH)
  const [location, setLocation] = useState(null)
  const [locationStatus, setLocationStatus] = useState('')
  const [careNeeds, setCareNeeds] = useState({ categories: [], needs: [] })
  const [careNeedsError, setCareNeedsError] = useState('')
  const [hospitals, setHospitals] = useState([])
  const [stats, setStats] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [reloadKey, setReloadKey] = useState(0)
  const [page, setPage] = useState(1)
  const pageSize = 6

  useEffect(() => {
    const controller = new AbortController()
    getCareNeeds({ signal: controller.signal })
      .then(setCareNeeds)
      .catch((loadError) => { if (loadError.name !== 'AbortError') setCareNeedsError(loadError.message) })
    return () => controller.abort()
  }, [])

  useEffect(() => {
    const controller = new AbortController()
    const unfiltered = !applied.q && !applied.needs.length && !applied.region
    async function loadHospitals() {
      setLoading(true)
      setError('')
      try {
        // A sleeping server can take up to a minute to wake: on a timeout keep
        // showing "loading" and ask again, rather than showing an error.
        let results
        for (let attempt = 1; ; attempt += 1) {
          try {
            results = await searchHospitals({ ...applied, location }, { signal: controller.signal })
            break
          } catch (attemptError) {
            const timedOut = attemptError.message?.startsWith('The server took too long')
            if (!timedOut || attempt >= 5) throw attemptError
          }
        }
        setHospitals(results)
        if (unfiltered) setStats({
          hospitals: results.length,
          counties: new Set(results.map((hospital) => hospital.region).filter(Boolean)).size,
          emergency: results.filter((hospital) => hospital.emergency_services).length,
        })
      } catch (loadError) {
        if (loadError.name !== 'AbortError') setError(loadError.message || 'We could not load hospitals. Please try again.')
      } finally {
        if (!controller.signal.aborted) setLoading(false)
      }
    }
    loadHospitals()
    return () => controller.abort()
  }, [applied, location, reloadKey])

  function showResults() {
    window.requestAnimationFrame(() => document.getElementById('hospitals')?.scrollIntoView({ behavior: 'smooth', block: 'start' }))
  }

  function applySearch(next = draft) {
    setDraft(next)
    setPage(1)
    setApplied({ ...next, q: next.q.trim() })
  }

  function runSearch(event) {
    event.preventDefault()
    applySearch()
    showResults()
  }

  function tryExample(q) {
    applySearch({ ...draft, q })
    showResults()
  }

  function clearSearch() {
    setPage(1)
    setDraft(EMPTY_SEARCH)
    setApplied(EMPTY_SEARCH)
    setLocation(null)
    setLocationStatus('')
  }

  function changePage(next) {
    setPage(next)
    showResults()
  }

  function shareLocation() {
    if (!navigator.geolocation) {
      setLocationStatus('This browser cannot share your location.')
      return
    }
    setLocationStatus('Finding your location…')
    navigator.geolocation.getCurrentPosition(
      (position) => {
        setPage(1)
        setLocation({ latitude: position.coords.latitude.toFixed(6), longitude: position.coords.longitude.toFixed(6) })
        setApplied({ ...draft, q: draft.q.trim() })
        setLocationStatus('Sorted by distance. Hospitals further away are still listed.')
      },
      () => setLocationStatus('Your location was not shared, so results are not sorted by distance.'),
      { timeout: 10000, maximumAge: 300000 },
    )
  }

  const searching = Boolean(applied.q || applied.needs.length || applied.region || location)
  const needLabels = Object.fromEntries(careNeeds.needs.map((need) => [need.key, need.label]))
  const heading = resultsHeading(applied, needLabels, Boolean(location))
  const pageCount = Math.ceil(hospitals.length / pageSize)

  return (
    <>
      <section className="hero" aria-labelledby="hero-title">
        <div className="hero-content">
          <h1 id="hero-title">Find the right care,<br /><em>when it matters.</em></h1>
          <p className="hero-copy">See which hospitals have the beds, equipment and specialists a patient needs, before you set off.</p>
          <SearchBar value={draft.q} onChange={(q) => setDraft((current) => ({ ...current, q }))} onSubmit={runSearch} />
          <div className="search-examples"><span>Try:</span>
            {EXAMPLE_SEARCHES.map((example) => <button key={example} type="button" onClick={() => tryExample(example)}>{example}</button>)}
          </div>
        </div>
        <div className="hero-art" aria-hidden="true">
          <div className="hero-circle hero-circle--back"></div><div className="hero-circle hero-circle--front"></div>
          <div className="cross-card"><span>+</span></div>
          {stats && <>
            <div className="hero-stat hero-stat--one"><strong>{stats.hospitals}</strong><span>hospitals listed</span></div>
            <div className="hero-stat hero-stat--two"><strong>{stats.counties}</strong><span>counties covered</span></div>
            <div className="hero-stat hero-stat--three"><span className="caption-dot"></span><span><strong>{stats.emergency}</strong> with emergency care</span></div>
          </>}
          <div className="hero-spark hero-spark--one">✳</div><div className="hero-spark hero-spark--two">✳</div>
        </div>
      </section>

      <SearchFilters
        careNeeds={careNeeds}
        loadError={careNeedsError}
        draft={draft}
        onApply={applySearch}
        onClear={clearSearch}
        active={searching}
        hasLocation={Boolean(location)}
        locationStatus={locationStatus}
        onUseLocation={shareLocation}
      />

      <section className="hospital-section" id="hospitals" aria-labelledby="hospitals-title">
        <div className="section-heading">
          <div><p className="eyebrow">{searching ? 'Your search' : 'Your care, closer'}</p><h2 id="hospitals-title">{heading}</h2></div>
          <p className="result-count" aria-live="polite">{loading ? 'Loading hospitals…' : `${hospitals.length} ${hospitals.length === 1 ? 'hospital' : 'hospitals'} found`}</p>
        </div>
        {searching && !loading && hospitals.length > 0 && <p className="results-note">Green means available, amber means limited. Call the hospital to confirm before you travel.</p>}
        {loading && <div className="hospital-grid" role="status" aria-label="Loading hospitals"><CardSkeleton /><CardSkeleton /><CardSkeleton /></div>}
        {!loading && error && <div className="status-panel status-panel--error" role="alert"><p>{error}</p><button className="text-button" type="button" onClick={() => setReloadKey((value) => value + 1)}>Try again</button></div>}
        {!loading && !error && hospitals.length === 0 && (
          <div className="status-panel empty-state"><span className="empty-icon" aria-hidden="true">⌕</span><h3>No hospital has all of that right now</h3>
            <p>{searching ? 'Try removing one of the needs, choosing another county, or using fewer words.' : 'There are no hospitals to show right now. Please check back soon.'}</p>
            {searching && <button className="text-button" type="button" onClick={clearSearch}>Clear search</button>}
          </div>
        )}
        {!loading && !error && hospitals.length > 0 && <><div className="hospital-grid">{hospitals.slice((page - 1) * pageSize, page * pageSize).map((hospital) => <HospitalCard key={hospital.id} hospital={hospital} />)}</div><Pagination page={page} pageCount={pageCount} onPageChange={changePage} label="hospital results" /></>}
      </section>

      <section className="how-section" id="how-it-works" aria-labelledby="how-title">
        <div className="how-intro"><p className="eyebrow">How it works</p><h2 id="how-title">Less time driving between hospitals.</h2></div>
        <ol className="how-steps">
          {STEPS.map(([number, title, text]) => <li key={number}><span className="how-step-number">{number}</span><div><h3>{title}</h3><p>{text}</p></div></li>)}
        </ol>
      </section>
    </>
  )
}

function NotFound() {
  return <section className="status-panel empty-state not-found"><h1>Page not found</h1><p>This page may have moved or is no longer available.</p><Link className="text-button" to="/">Back to hospital search</Link></section>
}

function HospitalAdminRoute() {
  const { session } = useAuth()
  if (!session) return <Navigate to="/login" replace />
  if (session.user?.role !== 'HOSPITAL_ADMIN') {
    return <section className="status-panel empty-state not-found"><h1>Access restricted</h1><p>This dashboard is for hospital administrators.</p><Link className="text-button" to="/">Back to MediLocate</Link></section>
  }
  return <HospitalAdminDashboard />
}

function SystemAdminRoute() {
  const { session } = useAuth()
  if (!session) return <Navigate to="/login" replace />
  if (session.user?.role !== 'SYSTEM_ADMIN') {
    return <section className="status-panel empty-state not-found"><h1>Access restricted</h1><p>This dashboard is for system administrators.</p><Link className="text-button" to="/">Back to MediLocate</Link></section>
  }
  return <SystemAdminDashboard />
}

function ChangePasswordRoute() {
  const { session } = useAuth()
  if (!session) return <Navigate to="/login" replace />
  return <ChangePassword />
}

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <RouteScrollHandler />
        <div className="app-shell">
          <Navbar />
          <main><Routes>
            <Route path="/" element={<HospitalListing />} />
            <Route path="/hospitals/:id" element={<HospitalDetails />} />
            <Route path="/hospital-admin" element={<HospitalAdminRoute />} />
            <Route path="/system-admin" element={<SystemAdminRoute />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Navigate to="/partner-with-medilocate" replace />} />
            <Route path="/partner-with-medilocate" element={<HospitalPartnership />} />
            <Route path="/hospital-registration" element={<HospitalRegistrationApplication />} />
            <Route path="/application-status" element={<HospitalApplicationStatus />} />
            <Route path="/activate-hospital-admin" element={<ActivateHospitalAdmin />} />
            <Route path="/forgot-password" element={<ForgotPassword />} />
            <Route path="/reset-password/" element={<ResetPassword />} />
            <Route path="/change-password" element={<ChangePasswordRoute />} />
            <Route path="/about" element={<About />} />
            <Route path="/contact" element={<Contact />} />
            <Route path="*" element={<NotFound />} />
          </Routes></main>
          <Footer />
        </div>
      </BrowserRouter>
    </AuthProvider>
  )
}

export default App
