import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext.js'
import { getSystemDashboardData, updateHospitalReview, updateUserStatus } from '../services/systemAdmin.js'
import LoadingSpinner from '../components/LoadingSpinner.jsx'
import Modal from '../components/Modal.jsx'
import HospitalApplicationsPanel from '../components/HospitalApplicationsPanel.jsx'
import { formatDate, isStale, staleText } from '../utils/availability.js'

const PANELS = [
  { id: 'overview', label: 'Overview' },
  { id: 'hospitals', label: 'Hospital listings' },
  { id: 'applications', label: 'Hospital applications' },
  { id: 'users', label: 'User accounts' },
  { id: 'activity', label: 'System activity' },
]

const LISTING_FILTERS = [
  ['all', 'All hospitals', () => true],
  ['listed', 'Listed publicly', (hospital) => hospital.is_active && hospital.is_verified],
  ['suspended', 'Suspended', (hospital) => !hospital.is_active],
  ['no-admin', 'No administrator yet', (hospital) => !hospital.admin_username],
  ['no-location', 'No map location', (hospital) => !hospital.has_location],
  ['stale', 'Availability out of date', (hospital) => !hospital.last_availability_update || isStale(hospital.last_availability_update)],
]
const FILTER_TESTS = Object.fromEntries(LISTING_FILTERS.map(([key, , test]) => [key, test]))

function HospitalStatus({ hospital }) {
  if (!hospital.is_active) return <span className="system-status system-status--inactive">Suspended</span>
  if (!hospital.is_verified) return <span className="system-status system-status--pending">Not approved</span>
  return <span className="system-status system-status--approved">Listed publicly</span>
}

function SystemAdminDashboard() {
  const { session, updateSession } = useAuth()
  const [panel, setPanel] = useState('overview')
  const [summary, setSummary] = useState(null)
  const [hospitals, setHospitals] = useState([])
  const [users, setUsers] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('all')
  const [pendingSuspend, setPendingSuspend] = useState(null)
  const [actionKey, setActionKey] = useState('')

  const fetchData = useCallback(() => getSystemDashboardData(session, updateSession), [session, updateSession])
  const applyData = useCallback((data) => {
    setSummary(data.summary)
    setHospitals(data.hospitals)
    setUsers(data.users)
  }, [])

  async function loadData() {
    setLoading(true)
    setError('')
    try {
      applyData(await fetchData())
    } catch (loadError) {
      setError(loadError.message || 'The system dashboard could not be loaded.')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let current = true
    fetchData()
      .then((data) => { if (current) applyData(data) })
      .catch((loadError) => { if (current) setError(loadError.message || 'The system dashboard could not be loaded.') })
      .finally(() => { if (current) setLoading(false) })
    return () => { current = false }
  }, [fetchData, applyData])

  const filteredHospitals = useMemo(() => hospitals.filter((hospital) => {
    const text = `${hospital.name} ${hospital.city} ${hospital.region} ${hospital.admin_username} ${hospital.admin_email}`.toLowerCase()
    if (search && !text.includes(search.toLowerCase())) return false
    return FILTER_TESTS[statusFilter](hospital)
  }), [hospitals, search, statusFilter])
  const staleCount = hospitals.filter(FILTER_TESTS.stale).length

  function showListings(filter) {
    setStatusFilter(filter)
    setSearch('')
    setPanel('hospitals')
  }

  const filteredUsers = useMemo(() => users.filter((user) => {
    const text = `${user.username} ${user.email} ${user.first_name} ${user.last_name}`.toLowerCase()
    return !search || text.includes(search.toLowerCase())
  }), [users, search])

  async function setListed(hospital, listed) {
    const key = `hospital-${hospital.id}`
    setActionKey(key)
    setPendingSuspend(null)
    setError('')
    setNotice('')
    try {
      await updateHospitalReview(hospital.id, { is_active: listed }, session, updateSession)
      setNotice(listed ? `${hospital.name} is listed publicly again.` : `${hospital.name} is suspended and no longer appears in search.`)
      await loadData()
    } catch (actionError) {
      setError(actionError.message || 'The listing could not be changed.')
    } finally {
      setActionKey('')
    }
  }

  async function changeUserStatus(user) {
    const key = `user-${user.id}`
    setActionKey(key)
    setError('')
    setNotice('')
    try {
      await updateUserStatus(user.id, !user.is_active, session, updateSession)
      setNotice(`${user.username} has been ${user.is_active ? 'deactivated' : 'activated'}.`)
      await loadData()
    } catch (actionError) {
      setError(actionError.message || 'The user status could not be changed.')
    } finally {
      setActionKey('')
    }
  }

  const currentPanel = PANELS.find((item) => item.id === panel)
  return (
    <div className="system-dashboard">
      <aside className="system-sidebar">
        <p className="system-sidebar__label">Platform administration</p>
        <nav aria-label="System dashboard sections">
          {PANELS.map((item) => <button className={panel === item.id ? 'is-active' : ''} key={item.id} type="button" onClick={() => { setPanel(item.id); setSearch(''); setNotice(''); setError('') }}>{item.label}</button>)}
        </nav>
        <Link to="/">← Public hospital search</Link>
      </aside>
      <div className="system-main">
        <div className="system-page-heading"><div><p className="eyebrow">System administrator</p><h1>{currentPanel?.label}</h1><p>Hospital listings, applications and accounts</p></div><span className="admin-role-pill">{session.user.first_name || session.username}</span></div>
        {error && <div className="admin-error system-message" role="alert">{error}<button type="button" onClick={loadData}>Try again</button></div>}
        {notice && <p className="admin-success system-message" role="status">{notice}</p>}
        {loading && <div className="status-panel"><LoadingSpinner label="Loading system data…" /></div>}
        {!loading && !error && summary && panel === 'overview' && (
          <>
            <div className="admin-stat-grid system-stat-grid">
              <article><span>Listed hospitals</span><strong>{summary.listed_hospitals}</strong><small>visible in public search</small></article>
              <article><span>Open applications</span><strong>{summary.open_applications}</strong><small>waiting for a decision</small></article>
              <article><span>Suspended listings</span><strong>{summary.suspended_hospitals}</strong><small>hidden from search</small></article>
              <article><span>Hospital administrators</span><strong>{summary.total_hospital_admins}</strong><small>{summary.active_hospital_admins} active accounts</small></article>
            </div>
            <section className="admin-panel system-recent-panel"><div className="admin-panel__heading"><div><p className="eyebrow">Needs attention</p><h2>What to follow up</h2></div></div>
              <ul className="system-attention-list">
                <li><span><strong>{summary.open_applications}</strong> {summary.open_applications === 1 ? 'application is' : 'applications are'} waiting for review</span><button type="button" onClick={() => setPanel('applications')}>Open applications</button></li>
                <li><span><strong>{summary.hospitals_without_admin}</strong> {summary.hospitals_without_admin === 1 ? 'hospital has' : 'hospitals have'} no administrator, so nobody can update availability</span><button type="button" onClick={() => showListings('no-admin')}>Show them</button></li>
                <li><span><strong>{staleCount}</strong> {staleCount === 1 ? 'hospital has' : 'hospitals have'} not updated availability in 3 days or more</span><button type="button" onClick={() => showListings('stale')}>Show them</button></li>
                <li><span><strong>{summary.hospitals_without_location}</strong> {summary.hospitals_without_location === 1 ? 'hospital has' : 'hospitals have'} no map location, so they can't be sorted by distance</span><button type="button" onClick={() => showListings('no-location')}>Show them</button></li>
              </ul>
            </section>
          </>
        )}
        {!loading && !error && panel === 'applications' && <HospitalApplicationsPanel session={session} />}
        {!loading && !error && panel === 'hospitals' && (
          <section className="admin-panel">
            <div className="admin-panel__heading system-list-heading"><div><p className="eyebrow">Hospital registry</p><h2>Hospital listings</h2></div><label className="system-filter-label">Show<select value={statusFilter} onChange={(event) => setStatusFilter(event.target.value)}>{LISTING_FILTERS.map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></label></div>
            <p className="system-panel-note">New hospitals are added by approving an application under Hospital applications. Suspending a listing hides it from public search without deleting anything.</p>
            <label className="system-search-label">Search hospitals or administrators<input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Name, town, username, or email" /></label>
            <p className="system-result-count">{filteredHospitals.length} {filteredHospitals.length === 1 ? 'hospital' : 'hospitals'}</p>
            {filteredHospitals.length === 0 ? <p className="admin-empty">No hospitals match this filter.</p> : <div className="system-hospital-list">{filteredHospitals.map((hospital) => {
              const key = `hospital-${hospital.id}`
              const lastUpdate = hospital.last_availability_update
              return <article className="system-hospital-card" key={hospital.id}>
                <div className="system-hospital-card__heading"><div><h3>{hospital.name}</h3><p>{[hospital.address, hospital.city, hospital.region].filter(Boolean).join(', ')}</p></div><HospitalStatus hospital={hospital} /></div>
                <div className="system-hospital-card__details">
                  <span>Contact: <a href={`tel:${hospital.phone}`}>{hospital.phone}</a>{hospital.email && <> · <a href={`mailto:${hospital.email}`}>{hospital.email}</a></>}</span>
                  <span>Administrator: {hospital.admin_username ? <>{hospital.admin_username} (<a href={`mailto:${hospital.admin_email}`}>{hospital.admin_email}</a>)</> : <em className="system-flag">none yet</em>}</span>
                  <span>Availability last updated: {lastUpdate ? formatDate(lastUpdate) : <em className="system-flag">never</em>}{lastUpdate && isStale(lastUpdate) && <em className="system-flag"> · {staleText(lastUpdate).toLowerCase()}</em>}</span>
                  {!hospital.has_location && <span><em className="system-flag">No map location</em></span>}
                </div>
                <div className="system-card-actions">
                  {hospital.is_active && hospital.is_verified && <Link className="admin-secondary-button" to={`/hospitals/${hospital.id}`}>View public page</Link>}
                  {hospital.is_active
                    ? <button className="system-danger-button" disabled={actionKey === key} type="button" onClick={() => setPendingSuspend(hospital)}>Suspend listing</button>
                    : <button className="admin-primary-button" disabled={actionKey === key} type="button" onClick={() => setListed(hospital, true)}>{actionKey === key ? 'Saving…' : 'List again'}</button>}
                </div>
              </article>
            })}</div>}
            <Modal open={Boolean(pendingSuspend)} title="Suspend this listing?" onClose={() => setPendingSuspend(null)} actions={<><button className="admin-secondary-button" type="button" onClick={() => setPendingSuspend(null)}>Cancel</button><button className="system-danger-button" type="button" onClick={() => setListed(pendingSuspend, false)}>Suspend listing</button></>}>
              <p>{pendingSuspend?.name} will disappear from public search until you list it again. Its information and administrator account are kept.</p>
            </Modal>
          </section>
        )}
        {!loading && !error && panel === 'users' && (
          <section className="admin-panel">
            <div className="admin-panel__heading"><div><p className="eyebrow">Account oversight</p><h2>User accounts</h2></div><span className="system-result-count">{filteredUsers.length} accounts</span></div>
            <label className="system-search-label">Search accounts<input value={search} onChange={(event) => setSearch(event.target.value)} placeholder="Name, username, or email" /></label>
            <div className="system-user-list">{filteredUsers.map((user) => {
              const key = `user-${user.id}`
              return <article className="system-user-row" key={user.id}><div><strong>{user.first_name} {user.last_name}</strong><span>{user.username} · {user.email}</span><small>{user.role === 'SYSTEM_ADMIN' ? 'System administrator' : 'Hospital administrator'} · {user.is_email_verified ? 'Email verified' : 'Email not verified'}</small></div><div className="system-user-actions"><span className={`system-status system-status--${user.is_active ? 'approved' : 'inactive'}`}>{user.is_active ? 'Active' : 'Inactive'}</span><button type="button" disabled={actionKey === key || (user.id === session.user.id && user.is_active)} onClick={() => changeUserStatus(user)}>{actionKey === key ? 'Saving…' : user.is_active ? 'Deactivate' : 'Activate'}</button></div></article>
            })}</div>
          </section>
        )}
        {!loading && !error && panel === 'activity' && (
          <section className="admin-panel"><div className="admin-panel__heading"><div><p className="eyebrow">Platform activity</p><h2>Recent availability updates</h2></div></div>
            {summary?.recent_activity?.length ? <ul className="admin-updates">{summary.recent_activity.map((activity) => <li key={activity.id}><span className="update-dot" /><div><strong>{activity.capability_name}</strong><p>{activity.capability_type.toLowerCase()} at {activity.hospital_name} marked {activity.availability.toLowerCase().replace('_', ' ')}{activity.changed_by ? ` by ${activity.changed_by}` : ''}</p></div><time dateTime={activity.changed_at}>{formatDate(activity.changed_at)}</time></li>)}</ul> : <p className="admin-empty">No availability changes have been recorded yet.</p>}
          </section>
        )}
      </div>
    </div>
  )
}

export default SystemAdminDashboard
