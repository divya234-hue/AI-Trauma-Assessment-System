import * as matchers from "@testing-library/jest-dom/matchers";

// Some Windows terminals use a lowercase drive letter ("c:"). Node then loads Vitest
// twice, and "jest-dom/vitest" would extend the copy that the tests do not use.
expect.extend(matchers);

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
