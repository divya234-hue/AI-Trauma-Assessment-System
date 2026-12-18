import "@testing-library/jest-dom/vitest";

// Browser features that jsdom does not provide.
window.matchMedia = () => ({ matches: false });
window.scrollTo = () => {};
globalThis.ResizeObserver = class {
  observe() {}
  unobserve() {}
  disconnect() {}
};
HTMLDialogElement.prototype.showModal ??= function showModal() {
  this.open = true;
};
HTMLDialogElement.prototype.close ??= function close() {
  this.open = false;
};

beforeEach(() => localStorage.clear());
