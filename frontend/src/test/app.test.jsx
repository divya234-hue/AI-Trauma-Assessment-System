import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";

import App from "../App.jsx";
import { api, errorMessage } from "../api.js";
import { fillDays } from "../components/Charts.jsx";
import { LANGUAGE_KEYS } from "../i18n.js";
import { checkFile } from "../pages/Audio.jsx";
import { SUPPORT_RESOURCES } from "../supportResources.js";

const SYSTEM = {
  app_version: "0.2.0",
  database: "ok",
  engine_name: "sahaara-rules",
  engine_version: "1.0.0",
  indicator_names: ["fear", "isolation"],
  speech_model: "faster-whisper small",
  speech_model_downloaded: true,
  max_upload_mb: 10,
  max_audio_seconds: 120,
  languages: ["English", "Hindi", "Hinglish"],
};

const CASE = {
  case_id: "SYN-EN-001",
  language: "English",
  source: "bundled",
  data_label: "synthetic",
  created_at: "2026-01-01T00:00:00Z",
  review_status: "pending",
  analyzed: true,
};

const ANALYSIS = {
  engine_name: "sahaara-rules",
  engine_version: "1.0.0",
  sentence_count: 1,
  token_count: 4,
  language: { language: "English" },
  indicators: { fear: ["afraid"] },
  evidence: [
    {
      indicator: "fear",
      phrase: "afraid",
      sentence: "I am not afraid.",
      possibly_negated: true,
    },
  ],
  score: 1,
  maximum_possible_score: 6,
  emotional_language: { cues: [], limitations: "Literal cues only." },
  summary: "Phrases linked to fear were matched.",
  uncertainty: ["No confidence percentage is shown."],
  limitations: ["Keyword rules only."],
};

const detail = (status, allowed) => ({
  ...CASE,
  review_status: status,
  text: "I am not afraid.",
  latest_assessment: {
    id: 1,
    created_at: CASE.created_at,
    result: ANALYSIS,
  },
  assessment_count: 1,
  review: {
    status,
    conclusion: "",
    support_pathways: [],
    updated_at: CASE.created_at,
    completed_at: null,
    notes: [],
    corrections: [],
  },
  allowed_statuses: allowed,
  history: [],
});

const question = (id, values) => ({
  id,
  prompt: `Prompt ${id}`,
  options: values.map((value) => ({ value, label: `Option ${value}` })),
});

const httpError = (status, body) => ({ response: { status, data: body } });

function open(path) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
    </MemoryRouter>
  );
  return userEvent.setup();
}

beforeEach(() => {
  // Any call a test does not expect fails loudly instead of using the network.
  for (const name of Object.keys(api)) {
    vi.spyOn(api, name).mockRejectedValue(new Error(`unexpected ${name}`));
  }
  api.system.mockResolvedValue(SYSTEM);
});

afterEach(() => vi.restoreAllMocks());

describe("overview", () => {
  it("shows counts from the API", async () => {
    api.dashboard.mockResolvedValue({
      total_cases: 37,
      awaiting_review: 21,
      reviewed: 16,
      analyzed: 5,
      cases_by_language: [{ label: "English", count: 37 }],
      recent_cases: [CASE],
      recent_activity: [],
    });
    open("/");
    const card = await screen.findByRole("link", { name: /Awaiting human/ });
    expect(card).toHaveTextContent("21");
    expect(card).toHaveAttribute("href", "/reviews");
    expect(screen.getByText("No activity yet")).toBeInTheDocument();
  });

  it("shows an error and no numbers when the backend is down, then retries", async () => {
    const user = open("/");
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Cannot reach the backend"
    );
    expect(screen.queryByText("Synthetic cases")).not.toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Try again" }));
    await waitFor(() => expect(api.dashboard).toHaveBeenCalledTimes(2));
  });
});

describe("navigation and preferences", () => {
  it("switches language and theme and remembers them", async () => {
    const user = open("/support");
    await user.click(screen.getByRole("button", { name: "हिन्दी" }));
    expect(
      screen.getByRole("heading", { name: "सहायता संसाधन" })
    ).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Use dark theme" }));
    expect(document.documentElement.dataset.theme).toBe("dark");
    expect(JSON.parse(localStorage.getItem("sahaara_preferences"))).toEqual({
      language: "hi",
      theme: "dark",
    });
  });

  it("ignores damaged saved preferences", () => {
    localStorage.setItem("sahaara_preferences", '{"language":"xx"}');
    open("/support");
    expect(
      screen.getByRole("heading", { name: "Support Resources" })
    ).toBeInTheDocument();
  });

  it("shows a page for unknown addresses", () => {
    open("/nope");
    expect(screen.getByText("Page not found")).toBeInTheDocument();
  });
});

describe("case explorer", () => {
  it("sends filters to the API and offers to clear them", async () => {
    api.cases.mockResolvedValue({ items: [], total: 0, page: 1, page_size: 8 });
    const user = open("/cases?page=2");
    await user.selectOptions(await screen.findByLabelText("Language"), "Hindi");
    await waitFor(() =>
      expect(api.cases).toHaveBeenLastCalledWith(
        expect.objectContaining({ language: "Hindi", page: 1 })
      )
    );
    await user.type(screen.getByLabelText("Search by case ID"), "HI");
    await waitFor(() =>
      expect(api.cases).toHaveBeenLastCalledWith(
        expect.objectContaining({ search: "HI", language: "Hindi" })
      )
    );
    await user.click(
      await screen.findByRole("button", { name: "Clear filters" })
    );
    await waitFor(() =>
      expect(api.cases.mock.lastCall[0]).not.toHaveProperty("language")
    );
  });
});

describe("AI analysis", () => {
  it("requires confirmation, then shows evidence and uncertainty", async () => {
    api.analyzeText.mockResolvedValue(ANALYSIS);
    const user = open("/analysis");
    const analyze = screen.getByRole("button", { name: "Analyze" });
    await user.type(screen.getByLabelText(/Fictional text/), "I am not afraid.");
    expect(analyze).toBeDisabled();
    await user.click(screen.getByRole("checkbox"));
    await user.click(analyze);
    expect(await screen.findByText("Possibly negated")).toBeInTheDocument();
    expect(
      screen.getByText("No confidence percentage is shown.")
    ).toBeInTheDocument();

    await user.type(screen.getByLabelText(/Fictional text/), " More.");
    expect(screen.queryByText("Possibly negated")).not.toBeInTheDocument();
  });

  it("never shows a result when the request fails", async () => {
    api.analyzeText.mockRejectedValue(
      httpError(422, { detail: [{ msg: "Value error, Enter at least one word" }] })
    );
    const user = open("/analysis");
    await user.type(screen.getByLabelText(/Fictional text/), "??");
    await user.click(screen.getByRole("checkbox"));
    await user.click(screen.getByRole("button", { name: "Analyze" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Enter at least one word"
    );
    expect(
      screen.queryByText("Indicators and evidence")
    ).not.toBeInTheDocument();
  });
});

describe("human review", () => {
  it("starts a review, records a correction and completes it", async () => {
    api.case.mockResolvedValue(detail("pending", ["in_review"]));
    const inReview = detail("in_review", ["reviewed", "further_review"]);
    api.updateReview.mockResolvedValue(inReview);
    api.correctIndicator.mockResolvedValue(inReview);
    const user = open("/cases/SYN-EN-001");

    await user.click(await screen.findByRole("button", { name: "Start review" }));
    expect(api.updateReview).toHaveBeenCalledWith("SYN-EN-001", {
      status: "in_review",
    });

    await user.click(await screen.findByRole("button", { name: "Reject fear" }));
    expect(api.correctIndicator).toHaveBeenCalledWith("SYN-EN-001", "fear", {
      decision: "rejected",
      reason: "",
    });

    const complete = screen.getByRole("button", { name: "Approve and complete" });
    expect(complete).toBeDisabled();
    await user.type(screen.getByLabelText(/Conclusion in your own/), "Mine");
    await user.click(screen.getByRole("checkbox", { name: "Legal assistance" }));
    await waitFor(() => expect(complete).toBeEnabled());
    await user.click(complete);
    expect(api.updateReview).toHaveBeenLastCalledWith("SYN-EN-001", {
      status: "reviewed",
      conclusion: "Mine",
      support_pathways: ["legal"],
    });
  });

  it("keeps the draft and shows the reason when saving fails", async () => {
    api.case.mockResolvedValue(detail("in_review", ["reviewed"]));
    api.updateReview.mockRejectedValue(httpError(409, { detail: "Conflict!" }));
    const user = open("/cases/SYN-EN-001");
    const box = await screen.findByLabelText(/Conclusion in your own/);
    await user.type(box, "Keep me");
    await user.click(screen.getByRole("button", { name: "Save draft" }));
    expect(await screen.findByText("Conflict!")).toBeInTheDocument();
    expect(box).toHaveValue("Keep me");
  });
});

describe("check-in", () => {
  it("needs consent, drops unprompted follow-ups and submits", async () => {
    api.questionnaire.mockResolvedValue({
      questions: [question("impact", [0, 4])],
    });
    api.followUps.mockImplementation(async ({ responses }) => ({
      follow_up_questions:
        responses.impact === 4 ? [question("extra", ["rest"])] : [],
    }));
    api.submitQuestionnaire.mockResolvedValue({
      answered_questions: 1,
      total_questions: 1,
      completeness_notice: "Completeness only.",
      observations: [],
      emotional_language: { cues: [] },
      limitations: ["Not a diagnosis."],
    });
    const user = open("/check-in");
    const click = async (name) =>
      user.click(await screen.findByRole("button", { name }));

    expect(screen.getByRole("button", { name: "Start check-in" })).toBeDisabled();
    await user.click(screen.getByRole("checkbox"));
    await click("Start check-in");
    await click("Option 4");
    await click("Next");
    await click("Option rest");
    await click("Back");
    await click("Option 0");
    await click("Next");
    await screen.findByLabelText(/add anything else/);
    await click("Next");
    await click("Submit");

    expect(await screen.findByText("Not a diagnosis.")).toBeInTheDocument();
    expect(api.submitQuestionnaire).toHaveBeenCalledWith({
      consent_to_process: true,
      language: "en",
      responses: { impact: 0 },
      follow_up_answers: {},
      reflection: null,
    });
  });
});

describe("audio", () => {
  it("refuses unsuitable files before upload", () => {
    expect(checkFile({ name: "a.exe", size: 5 }, 10)).toMatch(/file types/);
    expect(checkFile({ name: "a.wav", size: 0 }, 10)).toMatch(/empty/);
    expect(checkFile({ name: "a.wav", size: 11 * 1024 ** 2 }, 10)).toMatch(/10 MB/);
    expect(checkFile({ name: "A.WAV", size: 5 }, 10)).toBe("");
  });

  it("reports a transcription failure without a transcript", async () => {
    api.transcriptions.mockResolvedValue([]);
    api.transcribe.mockRejectedValue(httpError(503, { detail: "Model missing" }));
    const user = open("/audio");
    await user.selectOptions(
      screen.getByLabelText("Source"),
      "Bundled English sample"
    );
    await user.click(screen.getByRole("checkbox", { name: /is fictional/ }));
    await user.click(screen.getByRole("button", { name: "Transcribe" }));
    const alert = await screen.findByRole("alert");
    expect(within(alert).getByText("Model missing")).toBeInTheDocument();
    expect(screen.queryByLabelText(/edit to correct/)).not.toBeInTheDocument();
    expect(api.transcribe.mock.calls[0][0].get("sample_id")).toBe(
      "synthetic_whisper_smoke_test.wav"
    );
  });
});

describe("shared data", () => {
  it("gives every support resource an official source and both languages", () => {
    for (const item of SUPPORT_RESOURCES) {
      expect(new URL(item.source).hostname).toMatch(/\.gov\.in$/);
      for (const text of [item.name, item.description, item.caveat]) {
        if (text) expect(Object.keys(text)).toEqual(["en", "hi"]);
      }
    }
  });

  it("translates every string", () => {
    expect(LANGUAGE_KEYS.hi).toEqual(LANGUAGE_KEYS.en);
  });

  it("shows days without activity as zero", () => {
    expect(
      fillDays([
        { day: "2026-02-27", count: 1 },
        { day: "2026-03-01", count: 2 },
      ])
    ).toEqual([
      { day: "2026-02-27", count: 1 },
      { day: "2026-02-28", count: 0 },
      { day: "2026-03-01", count: 2 },
    ]);
  });

  it("explains unknown server errors", () => {
    expect(errorMessage(httpError(500, null))).toContain("HTTP 500");
  });
});
