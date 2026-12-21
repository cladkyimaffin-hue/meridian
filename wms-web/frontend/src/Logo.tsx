// Своя эмблема wms-web — монограмма «М» (логотип вендора не копируется,
// AGENTS.md §1). Используется в шапке главного окна и в окне входа.
export default function Logo({ size = 24, className }: { size?: number; className?: string }) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 64 64"
      role="img"
      aria-label="Меридиан"
    >
      <path
        fill="currentColor"
        d="M10 52V12h10l12 18 12-18h10v40H44V29L32 47 20 29v23z"
      />
    </svg>
  );
}
