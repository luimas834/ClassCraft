
import { useNavigate, useParams } from 'react-router-dom'

import { useJob, RUNNING_STATUSES } from '../../api/jobs.js'
import Button from '../../components/ui/Button.jsx'
import PageHeader from '../../components/ui/PageHeader.jsx'

function ruleEntries(details) {
  if (!details) return []
  if (Array.isArray(details)) {
    return details.map((item, index) => [
      item.code ?? `rule-${index}`,
      item.description ?? item.name ?? String(item),
    ])
  }
  return Object.entries(details)
}

export default function ConflictExplanationPage() {
  const { jobId } = useParams()
  const navigate = useNavigate()
  const query = useJob(jobId)

  if (query.isLoading) {
    return (
      <div className="flex flex-col gap-4">
        <PageHeader title="Why is it impossible?" />
        <p className="text-body text-muted">Loading explanation job...</p>
      </div>
    )
  }

  if (query.isError || !query.data) {
    return (
      <div className="flex flex-col gap-4">
        <PageHeader title="Why is it impossible?" />
        <p className="text-body text-danger">
          Could not load this explanation job. It may not exist or you may not have access.
        </p>
        <div>
          <Button onClick={() => navigate('/app/generate')}>Back to Generate</Button>
        </div>
      </div>
    )
  }

  const job = query.data
  const running = RUNNING_STATUSES.includes(job.status)
  const explanation = job.explanation
  const rules = ruleEntries(explanation?.rule_details)
  const affectedCards = explanation?.affected_cards ?? []

  return (
    <div className="flex flex-col gap-4">
      <PageHeader title="Why is it impossible?" />

      {running && (
        <section className="rounded-control border border-info-bg bg-info-bg p-3">
          <h2 className="text-section font-semibold text-text">
            Explanation is being prepared
          </h2>
          <p className="mt-1 text-body text-muted">
            The solver is checking the constraints. This page will update automatically.
          </p>
          <p className="mt-2 text-small text-muted">Status: {job.status}</p>
        </section>
      )}

      {job.status === 'failed' && (
        <section className="rounded-control border border-danger-bg bg-danger-bg p-3">
          <h2 className="text-section font-semibold text-danger">Explanation failed</h2>
          <p className="mt-1 text-body text-text">
            {job.error ?? 'The solver could not complete the explanation.'}
          </p>
        </section>
      )}

      {job.status === 'cancelled' && (
        <section className="rounded-control border border-border bg-page p-3">
          <h2 className="text-section font-semibold text-text">
            Explanation was cancelled
          </h2>
        </section>
      )}

      {!running && job.status !== 'failed' && job.status !== 'cancelled' && explanation && (
        <>
          <section className="rounded-control border border-border bg-surface p-3">
            <h2 className="text-section font-semibold text-text">What the solver found</h2>
            <p className="mt-2 text-body text-text">
              {explanation.message ?? 'The solver could not find a valid routine under the current constraints.'}
            </p>

            {explanation.status && (
              <p className="mt-2 text-small text-muted">
                Analysis status: {explanation.status}
              </p>
            )}

            {explanation.is_minimal ? (
              <p className="mt-2 text-small text-success">
                The reported conflict set was minimized.
              </p>
            ) : (
              explanation.conflict_rules?.length > 0 && (
                <p className="mt-2 text-small text-muted">
                  This is a sufficient conflict set; minimality was not confirmed.
                </p>
              )
            )}
          </section>

          {rules.length > 0 && (
            <section className="rounded-control border border-border bg-surface p-3">
              <h2 className="text-section font-semibold text-text">Conflicting rules</h2>
              <ul className="mt-2 flex flex-col gap-2">
                {rules.map(([code, description]) => (
                  <li key={code} className="rounded-control border border-border bg-page p-3">
                    <p className="font-semibold text-body text-text">{code}</p>
                    <p className="mt-1 text-body text-muted">{description}</p>
                  </li>
                ))}
              </ul>
            </section>
          )}

          {affectedCards.length > 0 && (
            <section className="rounded-control border border-border bg-surface p-3">
              <h2 className="text-section font-semibold text-text">Affected lesson cards</h2>
              <ul className="mt-2 flex flex-col gap-2">
                {affectedCards.map((card, index) => (
                  <li
                    key={card.card_id ?? `${card.lesson_id ?? 'lesson'}-${index}`}
                    className="rounded-control border border-border bg-page p-3"
                  >
                    <p className="font-medium text-body text-text">
                      {card.course_code ?? 'Lesson'}
                    </p>
                    <p className="mt-1 text-small text-muted">
                      {card.lesson_id != null && `Lesson ID: ${card.lesson_id}`}
                      {card.lesson_id != null && card.card_id != null && ' · '}
                      {card.card_id != null && `Card ID: ${card.card_id}`}
                    </p>
                  </li>
                ))}
              </ul>
            </section>
          )}

          {explanation.domain_empty_cards?.length > 0 && (
            <section className="rounded-control border border-border bg-surface p-3">
              <h2 className="text-section font-semibold text-text">
                Cards with no available time slot
              </h2>
              <ul className="mt-2 list-disc pl-5 text-body text-text">
                {explanation.domain_empty_cards.map((card, index) => (
                  <li key={`${card}-${index}`}>{String(card)}</li>
                ))}
              </ul>
            </section>
          )}

          {rules.length === 0 && affectedCards.length === 0 &&
            (explanation.domain_empty_cards?.length ?? 0) === 0 && (
              <p className="rounded-control border border-border bg-page p-3 text-body text-muted">
                The solver did not return a specific rule or affected card. Review the current rules and lesson data.
              </p>
            )}
        </>
      )}

      {!running && !explanation && job.status !== 'failed' && job.status !== 'cancelled' && (
        <p className="rounded-control border border-border bg-page p-3 text-body text-muted">
          The job finished, but no explanation was returned.
        </p>
      )}

      <div className="flex flex-wrap gap-2">
        <Button variant="primary" onClick={() => navigate('/app/rules')}>Open rules</Button>
        <Button onClick={() => navigate('/app/data/lessons')}>Review lessons</Button>
        <Button onClick={() => navigate('/app/generate')}>Back to Generate</Button>
      </div>
    </div>
  )
}

