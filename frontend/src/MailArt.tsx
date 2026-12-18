// Two-ink illustration, drawn locally so dropping mail never needs an image request.
export function MailArt() {
  return (
    <svg
      className="art"
      viewBox="0 0 480 320"
      aria-hidden="true"
      fill="none"
      stroke="currentColor"
      strokeLinejoin="round"
      strokeLinecap="round"
    >
      <defs>
        <pattern
          id="engrave"
          patternUnits="userSpaceOnUse"
          width="4"
          height="4"
          patternTransform="rotate(32)"
        >
          <path d="M1 0V4" strokeWidth="1.25" />
        </pattern>
        <pattern id="dots" patternUnits="userSpaceOnUse" width="4" height="4">
          <circle cx="2" cy="2" r=".75" stroke="none" fill="currentColor" />
        </pattern>
        <pattern
          id="redlines"
          width="9"
          height="9"
          patternUnits="userSpaceOnUse"
          patternTransform="rotate(48)"
        >
          <path d="M0 0V9" stroke="var(--red)" strokeWidth="9" />
        </pattern>
        <path id="letter" d="M95 123 217 23Q223 18 230 23L350 123V268H95Z" />
      </defs>
      <g strokeWidth="1.6">
        <path d="M46 169H16m47 9H32m38 9H48m-5-38h26M109 69H59m36-8H82m310 45h41m-25 9h43m-22 8h11" />
        <path
          d="M76 111h-14m7-7v14M408 174h16m-8-8v16M306 22h12m-6-6v12"
          stroke="var(--red)"
          strokeWidth="2.6"
        />
      </g>
      <g transform="rotate(-10 223 160)" strokeWidth="2.4">
        <use
          href="#letter"
          transform="translate(9 9)"
          fill="url(#engrave)"
          stroke="none"
        />
        <use href="#letter" fill="var(--sheet)" />
        <use href="#letter" fill="url(#engrave)" strokeWidth="1.5" />
        <path d="M114 178V61H331V180L221 246Z" fill="var(--sheet)" />
        <path
          d="M132 83h47m-47 8h29"
          stroke="var(--red)"
          strokeWidth="5"
          strokeLinecap="butt"
        />
        <path
          d="M132 111H247M132 119H262M132 127H241M132 135H248M132 143H205"
          strokeWidth="1.8"
        />
        <path d="M95 123 223 216 350 123V268H95Z" fill="var(--sheet)" />
        <path d="M95 123 223 216 350 123V268H95Z" fill="url(#dots)" />
        <path
          d="M95 268 205 195Q222 183 240 195L350 268Z"
          fill="var(--sheet)"
        />
        <path
          d="M96 267 206 195Q222 183 240 195L350 267M95 126 197 200M350 126 249 200"
          strokeWidth="2"
        />
        <path d="M98 258h249v7H98Z" stroke="none" fill="url(#redlines)" />
        <g transform="translate(285 102) rotate(19)" stroke="var(--red)">
          <circle r="33" strokeWidth="3" />
          <circle r="27" strokeDasharray="1 3.5" />
          <path d="M-19 0h38M-14-7h29M-14 7h29" strokeWidth="3" />
          {[0, 1, 2, 3].map((i) => (
            <path
              key={i}
              d="M25 0q20-16 45-3t48-4"
              transform={"translate(0 " + (i * 7 - 10) + ")"}
              strokeWidth="1.6"
            />
          ))}
        </g>
      </g>
      <g transform="translate(304 173) rotate(-5)">
        <g transform="rotate(46)">
          <rect
            x="61"
            y="-10"
            width="56"
            height="20"
            fill="var(--sheet)"
            strokeWidth="3"
          />
          <rect
            x="92"
            y="-16"
            width="107"
            height="32"
            rx="13"
            fill="currentColor"
          />
          <path
            d="M95-9h91q7 0 7 6M101-5h85M105 11h81"
            stroke="var(--sheet)"
            strokeWidth="1.4"
          />
          <rect
            x="89"
            y="-16"
            width="16"
            height="32"
            rx="3"
            fill="var(--red)"
            strokeWidth="2.5"
          />
        </g>
        <circle r="79" fill="var(--sheet)" strokeWidth="3" />
        <circle r="74" fill="url(#engrave)" strokeWidth="5" />
        <circle r="65" fill="var(--sheet)" strokeWidth="3" />
        <path
          d="M-54-16a56 56 0 0 1 36-37M-49-12a51 51 0 0 1 18-30M53 16a56 56 0 0 1-27 33"
          strokeWidth="2"
        />
        <path
          d="M0-41 42 32H-42Z"
          stroke="var(--red)"
          strokeWidth="7"
          fill="var(--red)"
        />
        <path
          d="M-2-14H2L1 10H-1Z"
          stroke="var(--sheet)"
          fill="var(--sheet)"
          strokeWidth="3"
        />
        <circle cy="22" r="4.3" fill="var(--sheet)" stroke="none" />
      </g>
    </svg>
  );
}
