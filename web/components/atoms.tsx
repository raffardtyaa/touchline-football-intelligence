import { ChevronDown } from "lucide-react";
import { code } from "./domain";
export function Select({
  label,
  value,
  options,
  change,
}: {
  label: string;
  value: string;
  options: Record<string, string>;
  change: (x: string) => void;
}) {
  return (
    <label className="select">
      <select
        aria-label={label}
        value={value}
        onChange={(e) => change(e.target.value)}
      >
        {Object.entries(options).map(([k, v]) => (
          <option key={k} value={k}>
            {v}
          </option>
        ))}
      </select>
      <ChevronDown size={15} />
    </label>
  );
}
export function Badge({
  name,
  away = false,
}: {
  name: string;
  away?: boolean;
}) {
  const letters = code(name);
  const [bg, accent] =
    (
      {
        ARS: ["#c73337", "#ffcf87"],
        LIV: ["#006864", "#8ef1d6"],
        MCI: ["#2876ad", "#d2eeff"],
        BAY: ["#a8233d", "#e5d7c6"],
        BVB: ["#25262c", "#ffde3b"],
      } as Record<string, string[]>
    )[letters] || (away ? ["#26538f", "#d0e3ff"] : ["#7540aa", "#ebd9fe"]);
  return (
    <svg className="badge" viewBox="0 0 80 91" aria-hidden="true" fill="none">
      <path
        d="M40 3Q56 12 75 12V44Q75 72 40 88Q5 72 5 44V12Q24 12 40 3Z"
        fill={bg}
        stroke="white"
        strokeWidth="3"
      />
      <path
        d="M40 9Q56 17 69 17V44Q69 67 40 81Q11 67 11 44V17Q25 17 40 9Z"
        stroke={accent}
        strokeWidth="1.5"
      />
      {away ? (
        <path
          d="M29 24L40 15L51 24L40 20Z M23 58H30V66L23 60Z M36 58H44V73L40 76L36 73Z M50 58H57V60L50 66Z"
          fill={accent}
        />
      ) : (
        <path
          d="M40 14L42 19L47 19L43 22L44 27L40 24L36 27L37 22L33 19L38 19Z M18 55L40 66L62 55L59 62L40 73L21 62Z"
          fill={accent}
        />
      )}
      <text
        x="40"
        y="50"
        textAnchor="middle"
        fill="white"
        fontSize="23"
        fontWeight="900"
        letterSpacing="-.8"
      >
        {letters}
      </text>
    </svg>
  );
}
export function Form({ form }: { form: string[] }) {
  return (
    <div className="form" title="Last five results, oldest first">
      {form.length
        ? form.map((v, i) => (
            <span key={i} className={v}>
              {v}
            </span>
          ))
        : "No prior results"}
    </div>
  );
}
export function Title({ title, info }: { title: string; info?: string }) {
  return (
    <div className="row mb-4">
      <h2>{title}</h2>
      {info && <small>{info}</small>}
    </div>
  );
}
