import { useState } from 'react'
import FormInput from './FormInput.jsx'
import { KENYA_COUNTIES } from '../constants/options.js'

const MAX_NEEDS = 10

// The needs people look for most in an emergency, always one tap away.
// Short labels keep the buttons readable; the full list is under "More options".
const QUICK_NEEDS = [
  ['emergency', 'Emergency'],
  ['icu', 'ICU'],
  ['maternity', 'Maternity'],
  ['dialysis', 'Dialysis'],
  ['ventilator', 'Ventilator'],
  ['blood', 'Blood'],
  ['surgery', 'Surgery'],
  ['paediatrics', "Children's care"],
]

function SearchFilters({ careNeeds, loadError, draft, onApply, onClear, active, hasLocation, locationStatus, onUseLocation }) {
  const [showMore, setShowMore] = useState(false)
  const [error, setError] = useState('')
  const labels = Object.fromEntries(careNeeds.needs.map((need) => [need.key, need.label]))
  const available = new Set(careNeeds.needs.map((need) => need.key))
  const quickNeeds = QUICK_NEEDS.filter(([key]) => available.has(key))

  function toggle(key) {
    const needs = draft.needs.includes(key) ? draft.needs.filter((item) => item !== key) : [...draft.needs, key]
    if (needs.length > MAX_NEEDS) {
      setError(`Choose up to ${MAX_NEEDS} kinds of care at a time.`)
      return
    }
    setError('')
    onApply({ ...draft, needs })
  }

  function clear() {
    setError('')
    setShowMore(false)
    onClear()
  }

  return (
    <section className="filters-section" aria-labelledby="filters-title">
      <div className="filters-heading"><div><p className="eyebrow">Search by what you need</p><h2 id="filters-title">What care does the patient need?</h2></div>
        {active && <button className="text-button" type="button" onClick={clear}>Clear search</button>}
      </div>
      <p className="filters-description">Tap everything the patient needs. Hospitals must have all of it available, and fully available hospitals are listed first.</p>

      <div className="need-chips" role="group" aria-label="Common needs">
        {quickNeeds.map(([key, label]) => {
          const selected = draft.needs.includes(key)
          return <button className={`need-chip ${selected ? 'is-selected' : ''}`} key={key} type="button" aria-pressed={selected} onClick={() => toggle(key)}>
            {selected && <span aria-hidden="true">✓ </span>}{label}
          </button>
        })}
      </div>

      <div className="filters-row">
        <button className="filters-more-button" type="button" aria-expanded={showMore} aria-controls="all-care-needs" onClick={() => setShowMore((value) => !value)} disabled={!careNeeds.needs.length}>
          {showMore ? '− Fewer options' : '+ More options'}
        </button>
        <FormInput as="select" label="County" name="region" value={draft.region} onChange={(event) => onApply({ ...draft, region: event.target.value })}>
          <option value="">Any county</option>{KENYA_COUNTIES.map((county) => <option key={county} value={county}>{county} County</option>)}
        </FormInput>
        <button className="filters-location-button" type="button" onClick={onUseLocation}>{hasLocation ? 'Update my location' : 'Use my location'}</button>
        {locationStatus && <span className="filters-status" role="status">{locationStatus}</span>}
      </div>

      {showMore && <div className="need-groups" id="all-care-needs">
        {careNeeds.categories.map((category) => {
          const needs = careNeeds.needs.filter((need) => need.category === category.key)
          if (!needs.length) return null
          return <fieldset className="need-group" key={category.key}>
            <legend>{category.label}</legend>
            {needs.map((need) => <label key={need.key}>
              <input type="checkbox" checked={draft.needs.includes(need.key)} onChange={() => toggle(need.key)} />
              <span>{need.label}</span>
            </label>)}
          </fieldset>
        })}
      </div>}

      {draft.needs.length > 0 && <div className="selected-needs" aria-live="polite">
        <span>Searching for:</span>
        {draft.needs.map((key) => <button className="selected-need" key={key} type="button" onClick={() => toggle(key)} aria-label={`Remove ${labels[key] || key}`}>
          {labels[key] || key} <span aria-hidden="true">×</span>
        </button>)}
      </div>}

      {(error || loadError) && <p className="filters-error" role="alert">{error || `${loadError} You can still search by text or county.`}</p>}
    </section>
  )
}

export default SearchFilters
