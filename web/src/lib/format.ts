const DATE = new Intl.DateTimeFormat("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "UTC" });

export function formatDate(iso: string): string {
  return DATE.format(new Date(iso));
}

export function latestMeasuredAt(dates: string[]): string {
  return dates.reduce((max, d) => (d > max ? d : max), "");
}

/** "AMD EPYC 7763 64-Core Processor" -> "AMD EPYC 7763". */
export function shortCpu(cpu: string): string {
  return cpu.replace(/ \d+-Core Processor$/, "").replace(/\s+@.*$/, "");
}

/** CPU models the rows were measured on, most common first; rows without a recorded CPU are left out. */
export function cpusIn(rows: { cpu?: string | null }[]): string[] {
  const counts = new Map<string, number>();
  for (const r of rows) if (r.cpu) counts.set(r.cpu, (counts.get(r.cpu) ?? 0) + 1);
  return [...counts].sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0])).map(([cpu]) => cpu);
}

/** Element id of a program's row on its problem page; `#<id>` opens that program's code. */
export function codeAnchor(lang: string, compiler: string, file: string): string {
  return `code-${lang}-${compiler}-${file}`.replace(/[^A-Za-z0-9_-]+/g, "-");
}
