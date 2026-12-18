import { useCallback, useEffect, useRef, useState } from "react";
import axios from "axios";

import { translate } from "./i18n.js";

export const API_URL = (
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

const http = axios.create({ baseURL: `${API_URL}/api/v1` });

async function request(method, url, options = {}) {
  const response = await http.request({ method, url, ...options });
  return response.data;
}

const casePath = (id) => `/cases/${encodeURIComponent(id)}`;

export const api = {
  system: () => request("get", "/system"),
  dashboard: () => request("get", "/dashboard"),
  analytics: (params) => request("get", "/analytics", { params }),

  cases: (params) => request("get", "/cases", { params }),
  case: (id) => request("get", casePath(id)),
  deleteCase: (id) => request("delete", casePath(id)),
  createCase: (data) => request("post", "/cases", { data }),
  assessCase: (id) => request("post", `${casePath(id)}/assessments`),

  updateReview: (id, data) =>
    request("patch", `${casePath(id)}/review`, { data }),
  addNote: (id, text) =>
    request("post", `${casePath(id)}/review/notes`, { data: { text } }),
  correctIndicator: (id, indicator, data) =>
    request("put", `${casePath(id)}/review/corrections/${indicator}`, { data }),

  analyzeText: (data) => request("post", "/analysis/text", { data }),

  questionnaire: (language) =>
    request("get", "/assessments/questionnaire", { params: { language } }),
  followUps: (data) =>
    request("post", "/assessments/questionnaire/follow-ups", { data }),
  submitQuestionnaire: (data) =>
    request("post", "/assessments/questionnaire/assess", { data }),

  transcribe: (form) => request("post", "/transcriptions", { data: form }),
  transcriptions: () => request("get", "/transcriptions"),
  correctTranscription: (id, text) =>
    request("patch", `/transcriptions/${id}`, {
      data: { corrected_text: text },
    }),
  deleteTranscription: (id) => request("delete", `/transcriptions/${id}`),
};

/**
 * Turn any request failure into one readable sentence. Server messages are in
 * English, so other languages get a translated general message instead.
 */
export function errorMessage(error, language = "en") {
  if (language !== "en") {
    return translate(language, error?.response ? "errorFailed" : "errorOffline");
  }
  const detail = error?.response?.data?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail) && detail.length) {
    return detail
      .map(({ msg }) => msg.replace(/^Value error, /, ""))
      .join(". ");
  }
  if (error?.response) {
    return `The request failed (HTTP ${error.response.status}).`;
  }
  return `Cannot reach the backend at ${API_URL}. Check that it is running.`;
}

/**
 * Load data on mount and whenever `key` changes. Earlier data stays available
 * while reloading, and late responses to superseded requests are dropped.
 */
export function useApi(load, key = "") {
  const [state, setState] = useState({ data: null, error: "", loading: true });
  const latest = useRef(0);
  const loader = useRef(load);
  loader.current = load;

  const reload = useCallback(async () => {
    const id = ++latest.current;
    setState((previous) => ({ ...previous, error: "", loading: true }));
    try {
      const data = await loader.current();
      if (id === latest.current) setState({ data, error: "", loading: false });
    } catch (error) {
      if (id === latest.current) {
        setState({ data: null, error: errorMessage(error), loading: false });
      }
    }
  }, []);

  useEffect(() => {
    reload();
    return () => {
      latest.current += 1;
    };
  }, [key, reload]);

  const setData = useCallback((data) => {
    latest.current += 1;
    setState({ data, error: "", loading: false });
  }, []);

  return { ...state, reload, setData };
}
