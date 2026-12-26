import React from "react";

/* PM Hook Design System — Typography component.
   Consumes only the variant classes from typography.css (which use --ds-* tokens).
   Never hardcode font values here. */

const VARIANT_CLASS = {
  "headline-lg": "pm-type-headline-lg",
  "headline-md": "pm-type-headline-md",
  "title-lg": "pm-type-title-lg",
  "title-md": "pm-type-title-md",
  "body-md": "pm-type-body-md",
  "body-sm": "pm-type-body-sm",
  "label-lg": "pm-type-label-lg",
  "label-md": "pm-type-label-md",
  "label-sm": "pm-type-label-sm",
  "mono-sm": "pm-type-mono-sm",
};

export function Typography({
  variant = "body-md",
  as: Component = "p",
  tabular = false,
  className = "",
  children,
  ...props
}) {
  const classes = [
    VARIANT_CLASS[variant],
    tabular ? "pm-tabular" : null,
    className,
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <Component className={classes} {...props}>
      {children}
    </Component>
  );
}

/* Shorthand exports */
export const H1 = (props) => <Typography as="h1" variant="headline-lg" {...props} />;
export const H2 = (props) => <Typography as="h2" variant="headline-md" {...props} />;
export const TitleLg = (props) => <Typography as="h3" variant="title-lg" {...props} />;
export const TitleMd = (props) => <Typography as="h4" variant="title-md" {...props} />;
export const Body = (props) => <Typography as="p" variant="body-md" {...props} />;
export const BodySm = (props) => <Typography as="p" variant="body-sm" {...props} />;
export const Label = (props) => <Typography as="span" variant="label-lg" {...props} />;
export const Caption = (props) => <Typography as="span" variant="label-sm" {...props} />;
export const Mono = (props) => <Typography as="code" variant="mono-sm" {...props} />;

export default Typography;
