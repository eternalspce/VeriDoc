
function App() {
  return (
    <main className="min-h-screen bg-zinc-950 text-white">
      <div className="mx-auto flex min-h-screen max-w-6xl flex-col justify-center px-6">
        <div className="mb-6 flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-blue-600 text-xl font-bold">
            V
          </div>

          <span className="text-xl font-semibold tracking-tight">
            VeriDoc
          </span>
        </div>

        <div className="max-w-2xl">
          <p className="mb-4 text-sm font-medium uppercase tracking-[0.2em] text-blue-400">
            Intelligent Document Processing
          </p>

          <h1
            data-testid="app-heading"
            className="text-4xl font-semibold tracking-tight sm:text-6xl"
          >
            Document processing you can trust.
          </h1>

          <p className="mt-6 max-w-xl text-lg leading-8 text-zinc-400">
            Extract structured invoice data, verify every field against
            its source evidence, and review uncertain results with confidence.
          </p>

          <div className="mt-10 flex flex-wrap gap-3">
            <span className="rounded-full border border-zinc-700 px-4 py-2 text-sm text-zinc-300">
              Evidence-grounded AI
            </span>

            <span className="rounded-full border border-zinc-700 px-4 py-2 text-sm text-zinc-300">
              Deterministic validation
            </span>

            <span className="rounded-full border border-zinc-700 px-4 py-2 text-sm text-zinc-300">
              Human review
            </span>
          </div>
        </div>

        <footer className="mt-24 border-t border-zinc-800 pt-6 text-sm text-zinc-500">
          VeriDoc · Evidence-grounded invoice intelligence
        </footer>
      </div>
    </main>
  );
}

export default App;
