/* PM Hook Design System — Typography tokens as JS objects.
   For GSAP, Framer Motion, or JS-based Tailwind config consumers.
   MIRROR of typography.css: CSS files are the single source of truth.
   If a token changes in typography.css, update this object to match. */

export const fontFamilies = {
  sans: 'Inter, ui-sans-serif, system-ui, sans-serif',
  mono: '"Source Code Pro", ui-monospace, monospace',
};

export const fontWeights = {
  regular: 400,
  medium: 500,
  semibold: 600,
};

export const typography = {
  "headline-lg": { fontSize: "26px", lineHeight: "34px", fontWeight: 600, letterSpacing: "-0.4px" },
  "headline-md": { fontSize: "24px", lineHeight: "32px", fontWeight: 600, letterSpacing: "-0.3px" },
  "title-lg": { fontSize: "18px", lineHeight: "26px", fontWeight: 600, letterSpacing: "-0.2px" },
  "title-md": { fontSize: "16px", lineHeight: "24px", fontWeight: 600, letterSpacing: "-0.1px" },
  "body-md": { fontSize: "14px", lineHeight: "22px", fontWeight: 400, letterSpacing: "0px" },
  "body-sm": { fontSize: "13px", lineHeight: "20px", fontWeight: 400, letterSpacing: "0px" },
  "label-lg": { fontSize: "14px", lineHeight: "20px", fontWeight: 500, letterSpacing: "0px" },
  "label-md": { fontSize: "12px", lineHeight: "16px", fontWeight: 500, letterSpacing: "0.1px" },
  "label-sm": { fontSize: "12px", lineHeight: "16px", fontWeight: 500, letterSpacing: "0.2px" },
  "mono-sm": { fontSize: "12px", lineHeight: "18px", fontWeight: 500, letterSpacing: "0px", fontFamily: fontFamilies.mono },
};

export default typography;
