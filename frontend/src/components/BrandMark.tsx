export function BrandMark({ size = 28 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 32 32"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      aria-hidden="true"
    >
      <rect width="32" height="32" rx="8" fill="var(--accent-primary)" />
      <path
        d="M9 22.5L15.4 8.5L23.5 14.2L16.4 16.5L14.2 23.5L9 22.5Z"
        fill="#FFFFFF"
        fillOpacity="0.95"
      />
      <circle cx="21.5" cy="21.5" r="2.2" fill="#F59E0B" />
    </svg>
  );
}
