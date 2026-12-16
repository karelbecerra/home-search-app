const SKIES = ["var(--art-sky-1)", "var(--art-sky-2)", "var(--art-sky-3)", "var(--art-sky-4)"];

/** Decorative house scene; the sky colour varies by card position. Hidden from assistive tech. */
export function PropertyIllustration({ index }: { index: number }) {
  return (
    <svg
      viewBox="0 0 300 112"
      preserveAspectRatio="xMidYMid slice"
      aria-hidden="true"
      focusable="false"
      className="h-full w-full"
    >
      <rect width="300" height="112" fill={SKIES[index % SKIES.length]} />
      <circle cx="248" cy="23" r="13" fill="var(--art-sun)" />
      <path d="M0 87 Q65 58 140 84 T300 72 V112 H0Z" fill="var(--art-hill)" />
      <path d="M91 54 L150 20 210 54Z" fill="var(--art-roof)" />
      <path d="M102 53 H198 V95 H102Z" fill="var(--art-wall)" />
      <path d="M137 69 H155 V95 H137Z" fill="var(--art-door)" />
      <path d="M112 62 H130 V77 H112Z M167 62 H187 V77 H167Z" fill="var(--art-window)" />
      <path d="M0 99 Q90 90 170 100 T300 95 V112 H0Z" fill="var(--art-ground)" />
    </svg>
  );
}
