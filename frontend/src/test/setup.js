import "@testing-library/jest-dom/vitest";

// Browser features that jsdom does not provide.
window.matchMedia = () => ({ matches: false });
window.scrollTo = () => {};
globalThis.ResizeObserver = class {
  observe() {}
  unobserve() {}
  disconnect() {}
};

beforeEach(() => localStorage.clear());
