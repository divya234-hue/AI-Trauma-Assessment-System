import { createContext, useCallback, useContext, useRef, useState } from "react";
import { CircleAlert, CircleCheck, X } from "lucide-react";

const ToastContext = createContext(() => {});

export function ToastProvider({ children }) {
  const [toast, setToast] = useState(null);
  const nextId = useRef(0);

  const dismiss = useCallback(
    (id) => setToast((current) => (current?.id === id ? null : current)),
    []
  );

  const show = useCallback(
    (message, kind = "success") => {
      const id = ++nextId.current;
      setToast({ id, message, kind });
      setTimeout(() => dismiss(id), kind === "error" ? 8000 : 4000);
    },
    [dismiss]
  );

  return (
    <ToastContext.Provider value={show}>
      {children}
      <div className="toasts" role="status" aria-live="polite">
        {toast && (
          <div key={toast.id} className={`toast ${toast.kind}`}>
            {toast.kind === "error" ? (
              <CircleAlert size={18} aria-hidden />
            ) : (
              <CircleCheck size={18} aria-hidden />
            )}
            <span>{toast.message}</span>
            <button
              className="icon-button"
              onClick={() => dismiss(toast.id)}
              aria-label="Dismiss message"
            >
              <X size={16} />
            </button>
          </div>
        )}
      </div>
    </ToastContext.Provider>
  );
}

export const useToast = () => useContext(ToastContext);
