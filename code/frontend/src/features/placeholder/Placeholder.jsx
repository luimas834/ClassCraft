// The page a route shows before its screen is built.
//
// It names the screen from Part 7 so that clicking through the menu shows at
// once which iteration fills this address.

import PageHeader from '../../components/ui/PageHeader.jsx'

export default function Placeholder({ screen, name }) {
  return (
    <div>
      <PageHeader title={name} />
      <div className="rounded-control border border-border bg-surface p-6">
        <p className="text-body text-muted">
          Coming soon: {screen} {name}
        </p>
      </div>
    </div>
  )
}
