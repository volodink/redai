import type { ButtonHTMLAttributes } from "react";
import { clsx } from "clsx";
import { twMerge } from "tailwind-merge";

// Local shadcn-style component; official registry adoption is a follow-up.
export function Button({ className, ...props }: ButtonHTMLAttributes<HTMLButtonElement>) {
  return <button type="button" className={twMerge(clsx(
    "inline-flex items-center gap-2 rounded-md border border-[var(--border)] px-3 py-2 text-sm",
    "hover:bg-[var(--muted)] focus-visible:outline-2 focus-visible:outline-[var(--accent)]",
    className
  ))} {...props} />;
}
