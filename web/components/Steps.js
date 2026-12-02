// Three progress steps: Received, Building, Ready.
const STEPS = ["Received", "Building", "Ready"];
const INDEX = { received: 0, building: 1, review: 1, ready: 2 };

export default function Steps({ status }) {
  const at = INDEX[status] ?? 0;
  const done = status === "ready";
  // the brass line runs from the first dot to the current one
  const width = `${(at / (STEPS.length - 1)) * 66.8}%`;
  return (
    <ol className="steps" aria-label="Progress">
      <span className="bar" style={{ width }} aria-hidden="true" />
      {STEPS.map((label, i) => {
        const state = i < at || done ? "done" : i === at ? "current" : "";
        return (
          <li key={label} className={`step ${state}`} aria-current={state === "current" ? "step" : undefined}>
            <div className="step-dot">{state === "done" ? "✓" : i + 1}</div>
            <div className="step-label">{label}</div>
          </li>
        );
      })}
    </ol>
  );
}
