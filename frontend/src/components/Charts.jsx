import {
  Bar,
  BarChart,
  CartesianGrid,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { EmptyState } from "./ui.jsx";

const AXIS = { fill: "var(--muted)", fontSize: 12 };
const DAY_MS = 86_400_000;
const MAX_FILLED_DAYS = 366;

function ChartTooltip({ active, payload }) {
  if (!active || !payload?.length) return null;
  const { label, count } = payload[0].payload;
  return (
    <div className="chart-tooltip">
      <strong>{count}</strong> {label}
    </div>
  );
}

function DataTable({ data, heading }) {
  return (
    <details>
      <summary>View as table</summary>
      <table>
        <thead>
          <tr>
            <th>{heading}</th>
            <th>Count</th>
          </tr>
        </thead>
        <tbody>
          {data.map(({ label, count }) => (
            <tr key={label}>
              <td>{label}</td>
              <td>{count}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </details>
  );
}

/** Horizontal bars for comparing categories. `data`: [{ label, count }]. */
export function CategoryChart({ data, heading }) {
  if (!data.some(({ count }) => count > 0)) {
    return <EmptyState title="No data for this period" />;
  }
  return (
    <>
      <ResponsiveContainer width="100%" height={data.length * 42 + 8}>
        <BarChart data={data} layout="vertical" margin={{ right: 32 }}>
          <XAxis type="number" hide allowDecimals={false} />
          <YAxis
            type="category"
            dataKey="label"
            width={110}
            tick={AXIS}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip content={<ChartTooltip />} cursor={{ fill: "var(--hover)" }} />
          <Bar
            dataKey="count"
            fill="var(--chart)"
            barSize={18}
            radius={[0, 4, 4, 0]}
            isAnimationActive={false}
          >
            <LabelList dataKey="count" position="right" fill="var(--text)" />
          </Bar>
        </BarChart>
      </ResponsiveContainer>
      <DataTable data={data} heading={heading} />
    </>
  );
}

/** Add the zero days between the first and last day so gaps stay visible. */
export function fillDays(days) {
  if (days.length < 2) return days;
  const counts = new Map(days.map(({ day, count }) => [day, count]));
  const start = Date.parse(days[0].day);
  const length = (Date.parse(days.at(-1).day) - start) / DAY_MS + 1;
  if (length > MAX_FILLED_DAYS) return days;
  return Array.from({ length }, (_, index) => {
    const day = new Date(start + index * DAY_MS).toISOString().slice(0, 10);
    return { day, count: counts.get(day) ?? 0 };
  });
}

/** Daily columns. `days`: [{ day: "YYYY-MM-DD", count }]. */
export function DailyChart({ days }) {
  if (days.length === 0) {
    return <EmptyState title="No activity in this period" />;
  }
  const data = fillDays(days).map(({ day, count }) => ({ label: day, count }));
  return (
    <>
      <ResponsiveContainer width="100%" height={200}>
        <BarChart data={data} margin={{ top: 8, left: -20 }}>
          <CartesianGrid vertical={false} stroke="var(--border)" />
          <XAxis
            dataKey="label"
            tick={AXIS}
            tickLine={false}
            axisLine={{ stroke: "var(--border)" }}
            minTickGap={24}
          />
          <YAxis
            allowDecimals={false}
            tick={AXIS}
            tickLine={false}
            axisLine={false}
          />
          <Tooltip content={<ChartTooltip />} cursor={{ fill: "var(--hover)" }} />
          <Bar
            dataKey="count"
            fill="var(--chart)"
            maxBarSize={24}
            radius={[4, 4, 0, 0]}
            isAnimationActive={false}
          />
        </BarChart>
      </ResponsiveContainer>
      <DataTable data={data} heading="Day (UTC)" />
    </>
  );
}
