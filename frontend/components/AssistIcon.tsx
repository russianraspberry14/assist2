export default function AssistIcon({
  size = 40,
  className = "",
}: {
  size?: number;
  className?: string;
}) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
    >
      <rect width="40" height="40" rx="10" fill="#1e293b" />
      <path
        d="M6 10C6 7.79 7.79 6 10 6H27C29.21 6 31 7.79 31 10V21C31 23.21 29.21 25 27 25H20.5L15 31V25H10C7.79 25 6 23.21 6 21V10Z"
        fill="#6366f1"
      />
      {/* A */}
      <text
        x="18"
        y="19"
        textAnchor="middle"
        dominantBaseline="middle"
        fill="white"
        fontFamily="sans-serif"
        fontWeight="700"
        fontSize="12"
      >
        A
      </text>
      {/* superscript 2 */}
      <text
        x="25"
        y="12"
        textAnchor="middle"
        dominantBaseline="middle"
        fill="#c7d2fe"
        fontFamily="sans-serif"
        fontWeight="700"
        fontSize="8"
      >
        2
      </text>
    </svg>
  );
}
