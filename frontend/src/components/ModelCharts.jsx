import {
  Bar,
  BarChart,
  CartesianGrid,
  LabelList,
  ReferenceLine,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from "recharts";

const AXIS = { fill: "var(--muted)", fontSize: 12 };
// A model keeps its colour on every chart, whichever others are shown.
const COLORS = {
  baseline_v1: "var(--chart-old)",
  baseline_v2: "var(--chart)",
  transformer: "var(--chart-2)",
};

function Legend({ models }) {
  return (
    <ul className="legend">
      {models.map(([id, { title }]) => (
        <li key={id}>
          <span style={{ background: COLORS[id] }} aria-hidden /> {title}
        </li>
      ))}
    </ul>
  );
}

/** Columns side by side. `groups`: [{ label, [modelId]: score }]. */
export function GroupedChart({ groups, models }) {
  return (
    <>
      <Legend models={models} />
      <ResponsiveContainer width="100%" height={240}>
        <BarChart data={groups} margin={{ top: 20, left: -24 }} barGap={2}>
          <CartesianGrid vertical={false} stroke="var(--border)" />
          <XAxis dataKey="label" tick={AXIS} tickLine={false} axisLine={{ stroke: "var(--border)" }} />
          <YAxis domain={[0, 1]} ticks={[0, 0.5, 1]} tick={AXIS} tickLine={false} axisLine={false} />
          <Tooltip
            cursor={{ fill: "var(--hover)" }}
            content={({ active, payload, label }) =>
              active && payload?.length ? (
                <div className="chart-tooltip">
                  <strong>{label}</strong>
                  {models.map(([id, { title }]) => (
                    <div key={id}>
                      {title}: {payload[0].payload[id].toFixed(3)}
                    </div>
                  ))}
                </div>
              ) : null
            }
          />
          {models.map(([id]) => (
            <Bar key={id} dataKey={id} fill={COLORS[id]} maxBarSize={32} radius={[4, 4, 0, 0]} isAnimationActive={false}>
              <LabelList
                dataKey={id}
                position="top"
                fill="var(--text)"
                fontSize={12}
                formatter={(value) => value.toFixed(2)}
              />
            </Bar>
          ))}
        </BarChart>
      </ResponsiveContainer>
      <details>
        <summary>View as table</summary>
        <table>
          <thead>
            <tr>
              <th>Language</th>
              {models.map(([id, { title }]) => (
                <th key={id}>{title}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {groups.map((group) => (
              <tr key={group.label}>
                <th scope="row">{group.label}</th>
                {models.map(([id]) => (
                  <td key={id}>{group[id].toFixed(3)}</td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </details>
    </>
  );
}

/** Confidence against accuracy, after calibration. */
export function ReliabilityChart({ models }) {
  const points = (model) =>
    model.calibration.reliability_after.map((bin) => ({
      confidence: bin.mean_confidence,
      accuracy: bin.accuracy,
      rows: bin.rows,
    }));
  const percent = (value) => `${Math.round(value * 100)}%`;
  return (
    <>
      <Legend models={models} />
      <ResponsiveContainer width="100%" height={280}>
        <ScatterChart margin={{ top: 8, right: 12, bottom: 18, left: -8 }}>
          <CartesianGrid stroke="var(--border)" />
          <XAxis
            type="number" dataKey="confidence" domain={[0.5, 1]}
            ticks={[0.5, 0.6, 0.7, 0.8, 0.9, 1]}
            tickFormatter={percent} tick={AXIS} tickLine={false}
            axisLine={{ stroke: "var(--border)" }}
            label={{ value: "Confidence", position: "bottom", offset: 0, ...AXIS }}
          />
          <YAxis
            type="number" dataKey="accuracy" domain={[0, 1]}
            ticks={[0, 0.25, 0.5, 0.75, 1]}
            tickFormatter={percent} tick={AXIS} tickLine={false} axisLine={false}
          />
          <ZAxis type="number" dataKey="rows" range={[60, 420]} />
          <ReferenceLine
            segment={[{ x: 0.5, y: 0.5 }, { x: 1, y: 1 }]}
            stroke="var(--muted)" strokeDasharray="5 4"
          />
          <Tooltip
            content={({ active, payload }) =>
              active && payload?.length ? (
                <div className="chart-tooltip">
                  <strong>{percent(payload[0].payload.accuracy)} right</strong> at{" "}
                  {percent(payload[0].payload.confidence)} confidence,{" "}
                  {payload[0].payload.rows} sentences
                </div>
              ) : null
            }
          />
          {models.map(([id, model]) => (
            <Scatter
              key={id} data={points(model)} fill={COLORS[id]}
              stroke="var(--surface)" strokeWidth={2} isAnimationActive={false}
            />
          ))}
        </ScatterChart>
      </ResponsiveContainer>
      <details>
        <summary>View as table</summary>
        <table>
          <thead>
            <tr>
              <th>Model</th>
              <th>Confidence</th>
              <th>Accuracy</th>
              <th>Sentences</th>
            </tr>
          </thead>
          <tbody>
            {models.flatMap(([id, model]) =>
              points(model).map((point) => (
                <tr key={`${id}-${point.confidence}`}>
                  <td>{model.title}</td>
                  <td>{percent(point.confidence)}</td>
                  <td>{percent(point.accuracy)}</td>
                  <td>{point.rows}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </details>
    </>
  );
}
