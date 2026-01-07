import { useEffect, useState } from 'react';
import { cn } from '@/lib/utils';

export interface Toast {
  id: string;
  title: string;
  description?: string;
  variant?: 'default' | 'destructive' | 'success';
  duration?: number;
}

interface ToasterState {
  toasts: Toast[];
  addToast: (toast: Omit<Toast, 'id'>) => void;
  removeToast: (id: string) => void;
}

// Simple toast store
let toasts: Toast[] = [];
let listeners: Array<() => void> = [];

const notifyListeners = () => {
  listeners.forEach((listener) => listener());
};

export const toastStore: ToasterState = {
  get toasts() {
    return toasts;
  },
  addToast: (toast) => {
    const id = Math.random().toString(36).substring(2, 9);
    const newToast = { ...toast, id };
    toasts = [...toasts, newToast];
    notifyListeners();

    // Auto remove after duration
    setTimeout(() => {
      toastStore.removeToast(id);
    }, toast.duration || 5000);
  },
  removeToast: (id) => {
    toasts = toasts.filter((t) => t.id !== id);
    notifyListeners();
  },
};

// Hook to use toast
export function useToast() {
  const [, setUpdate] = useState(0);

  useEffect(() => {
    const listener = () => setUpdate((n) => n + 1);
    listeners.push(listener);
    return () => {
      listeners = listeners.filter((l) => l !== listener);
    };
  }, []);

  return {
    toasts: toastStore.toasts,
    toast: (props: Omit<Toast, 'id'>) => toastStore.addToast(props),
    dismiss: (id: string) => toastStore.removeToast(id),
  };
}

// Convenience function
export function toast(props: Omit<Toast, 'id'>) {
  toastStore.addToast(props);
}

// Toast component
function ToastItem({ toast, onDismiss }: { toast: Toast; onDismiss: () => void }) {
  const variantClasses = {
    default: 'bg-card border-border text-foreground',
    destructive: 'bg-destructive/10 border-destructive text-destructive',
    success: 'bg-profit/10 border-profit text-profit',
  };

  return (
    <div
      className={cn(
        'pointer-events-auto relative flex w-full items-center justify-between space-x-4 overflow-hidden rounded-lg border p-4 shadow-lg transition-all animate-in slide-in-from-right',
        variantClasses[toast.variant || 'default']
      )}
    >
      <div className="flex flex-col gap-1">
        <div className="text-sm font-semibold">{toast.title}</div>
        {toast.description && (
          <div className="text-sm opacity-90">{toast.description}</div>
        )}
      </div>
      <button
        onClick={onDismiss}
        className="inline-flex h-6 w-6 items-center justify-center rounded-md text-foreground/50 hover:text-foreground transition-colors"
      >
        <svg
          xmlns="http://www.w3.org/2000/svg"
          width="16"
          height="16"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <line x1="18" y1="6" x2="6" y2="18"></line>
          <line x1="6" y1="6" x2="18" y2="18"></line>
        </svg>
      </button>
    </div>
  );
}

// Toaster container component
export function Toaster() {
  const { toasts, dismiss } = useToast();

  return (
    <div className="fixed bottom-0 right-0 z-50 flex max-h-screen w-full flex-col-reverse gap-2 p-4 sm:max-w-[420px]">
      {toasts.map((t) => (
        <ToastItem key={t.id} toast={t} onDismiss={() => dismiss(t.id)} />
      ))}
    </div>
  );
}

export default Toaster;
