import Button from '../ui/Button.jsx'

export default function ProblemsList({ problems = [], onShow }) {
  if (!problems.length) return null
  return (
    <section className="mb-3 rounded-control border border-danger/40 bg-surface p-3">
      <h2 className="mb-2 text-body font-semibold text-text">Problems ({problems.length})</h2>
      <ul className="space-y-2">
        {problems.map((problem, index) => (
          <li key={`${problem.code ?? problem.rule ?? 'problem'}-${index}`} className="flex items-start justify-between gap-3 text-small">
            <span>{problem.message ?? problem.text ?? problem.summary ?? 'This placement breaks a rule.'}</span>
            <Button variant="secondary" onClick={() => onShow(problem)}>Show</Button>
          </li>
        ))}
      </ul>
    </section>
  )
}
