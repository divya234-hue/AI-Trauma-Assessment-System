import { useEffect, useId, useRef, useState } from "react";
import { Trash2 } from "lucide-react";

import { errorMessage } from "../api.js";
import { Field } from "./ui.jsx";

/**
 * Ask before a permanent deletion. The dialog stays open and says why when
 * `onConfirm` fails. With `typeToConfirm`, that exact text must be entered.
 */
export default function ConfirmDialog({
  title,
  confirmLabel,
  typeToConfirm,
  onConfirm,
  onClose,
  children,
}) {
  const id = useId();
  const dialog = useRef(null);
  const [typed, setTyped] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    // The browser keeps focus inside a modal dialog and returns it afterwards.
    const element = dialog.current;
    element.showModal();
    return () => element.close();
  }, []);

  async function submit(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await onConfirm();
    } catch (failure) {
      setError(errorMessage(failure));
      setBusy(false);
    }
  }

  return (
    <dialog
      ref={dialog}
      className="dialog"
      aria-labelledby={`${id}-title`}
      aria-describedby={`${id}-text`}
      onCancel={(event) => {
        // Escape key: let React remove the dialog, unless a request is running.
        event.preventDefault();
        if (!busy) onClose();
      }}
    >
      <form onSubmit={submit}>
        <h2 id={`${id}-title`}>{title}</h2>
        <div id={`${id}-text`}>{children}</div>
        {typeToConfirm && (
          <Field label={`Type ${typeToConfirm} to confirm`}>
            <input
              value={typed}
              autoComplete="off"
              onChange={(event) => setTyped(event.target.value)}
            />
          </Field>
        )}
        {error && (
          <p className="field-error" role="alert">
            Nothing was deleted. {error}
          </p>
        )}
        <div className="actions">
          <button
            type="button"
            className="button"
            disabled={busy}
            onClick={onClose}
          >
            Cancel
          </button>
          <button
            className="button danger"
            disabled={busy || (typeToConfirm && typed.trim() !== typeToConfirm)}
          >
            <Trash2 size={16} aria-hidden />
            {busy ? "Deleting…" : confirmLabel}
          </button>
        </div>
      </form>
    </dialog>
  );
}
