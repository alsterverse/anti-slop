export function Ledger({ rows }: { rows: { id: string; client: string; amount: string }[] }) {
  return (
    <section className="mx-auto max-w-6xl px-8 py-24">
      <h1 className="text-5xl font-normal tracking-tight text-[var(--color-ink)]">
        Invoices chased before they go late
      </h1>
      <p className="mt-4 text-lg text-[var(--color-ink-secondary)]">Ledgerline reminds your clients so you do not have to</p>
      <button className="mt-8 h-12 rounded-lg bg-[var(--color-accent)] px-5 text-[var(--color-on-accent)] transition-colors focus-visible:outline-2 motion-reduce:transition-none">
        Start free
      </button>
      <table className="mt-16 w-full tabular-nums">
        <tbody>
          {rows.map((r) => (
            <tr key={r.id} className="h-12 border-b border-[var(--color-line)]">
              <td>{r.client}</td>
              <td className="text-right">{r.amount}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
