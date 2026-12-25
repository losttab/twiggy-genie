"use client";

import { useEffect, useId, useRef, type ComponentProps, type ReactNode } from "react";

export function Button({ variant = "secondary", className = "", ...props }:
  ComponentProps<"button"> & { variant?: "primary" | "secondary" | "quiet" }) {
  return <button className={`button button-${variant} ${className}`} {...props} />;
}

export function Field({ label, children }: { label: string; children: ReactNode }) {
  return <label className="field"><span>{label}</span>{children}</label>;
}

export function Card({ className = "", ...props }: ComponentProps<"div">) {
  return <div className={`card ${className}`} {...props} />;
}

export function Loading({ children }: { children: ReactNode }) {
  return <p className="loading-state" role="status"><span aria-hidden="true" />{children}</p>;
}

export function ErrorState({ children, retry }: { children: ReactNode; retry?: () => void }) {
  return <div className="error-state"><p role="alert">{children}</p>
    {retry && <Button type="button" onClick={retry}>Try again</Button>}
  </div>;
}

export function Dialog({ title, children, close, drawer }: {
  title: string; children: ReactNode; close: () => void; drawer?: "left" | "right";
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const heading = useId();
  useEffect(() => {
    const node = ref.current!;
    const trigger = document.activeElement;
    node.showModal();
    return () => {
      if (node.open) node.close();
      if (trigger instanceof HTMLElement && trigger.isConnected) trigger.focus();
    };
  }, []);
  function dismiss() {
    ref.current?.close();
    close();
  }
  return <dialog ref={ref} aria-labelledby={heading} className={drawer ? `dialog drawer drawer-${drawer}` : "dialog"}
    onCancel={event => { event.preventDefault(); dismiss(); }}
    onClick={event => { if (event.target === event.currentTarget) dismiss(); }}>
    <div className="dialog-inner">
      <div className="flex items-center justify-between gap-4">
        <h2 id={heading} className="text-lg font-semibold">{title}</h2>
        <Button type="button" variant="quiet" aria-label={`Close ${title.toLowerCase()}`} onClick={dismiss}>&times;</Button>
      </div>
      {children}
    </div>
  </dialog>;
}
