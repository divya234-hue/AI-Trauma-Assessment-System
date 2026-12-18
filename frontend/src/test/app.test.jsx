import { act, render, screen, waitFor, within } from "@testing-library/react";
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
  speech_model_download_mb: 1600,
  speech_device: "GPU",
  encryption: "AES-256-GCM",
  retention_days: null,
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

  it("still shows system health when only the dashboard fails", async () => {
    api.dashboard.mockRejectedValue(httpError(500, { detail: "Broken" }));
    api.system.mockResolvedValue({ ...SYSTEM, database: "unavailable" });
    open("/");
    expect(await screen.findByText("System health")).toBeInTheDocument();
    expect(await screen.findByText("Unavailable")).toBeInTheDocument();
  });
});

describe("navigation and preferences", () => {
  it("switches language and theme and remembers them", async () => {
    const user = open("/support");
    await user.click(screen.getByRole("button", { name: "हिन्दी" }));
    expect(
      screen.getByRole("heading", { name: "सहायता संसाधन" })
    ).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "गहरी थीम चुनें" }));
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

  it("replaces a crashed page with an error and keeps the menu", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    api.cases.mockResolvedValue({
      items: [{ ...CASE, review_status: "unknown" }],
      total: 1,
      page: 1,
      page_size: 8,
    });
    const user = open("/cases");
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "This page could not be shown"
    );
    await user.click(screen.getByRole("link", { name: "Support Resources" }));
    expect(
      screen.getByRole("heading", { name: "Support Resources" })
    ).toBeInTheDocument();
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

  it("keeps a filter chosen right after typing, and clears the box from the menu", async () => {
    api.cases.mockResolvedValue({ items: [], total: 0, page: 1, page_size: 8 });
    const user = open("/cases");
    const box = screen.getByLabelText("Search by case ID");
    await user.type(box, "HI");
    await user.selectOptions(screen.getByLabelText("Language"), "Hindi");
    await waitFor(() =>
      expect(api.cases).toHaveBeenLastCalledWith(
        expect.objectContaining({ search: "HI", language: "Hindi" })
      )
    );
    await user.click(screen.getByRole("link", { name: "Case Explorer" }));
    await waitFor(() => expect(box).toHaveValue(""));
    expect(api.cases.mock.lastCall[0]).not.toHaveProperty("search");
  });

  it("goes to the last page when the address is past it", async () => {
    api.cases.mockImplementation(async ({ page }) => ({
      items: page > 2 ? [] : [CASE],
      total: 12,
      page,
      page_size: 8,
    }));
    open("/cases?page=9");
    expect(await screen.findByText(/page 2 of 2/)).toBeInTheDocument();
    expect(screen.getByText("SYN-EN-001")).toBeInTheDocument();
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

  it("drops an answer for text that was edited while waiting", async () => {
    let answer;
    api.analyzeText.mockReturnValue(
      new Promise((resolve) => {
        answer = resolve;
      })
    );
    const user = open("/analysis");
    await user.type(screen.getByLabelText(/Fictional text/), "I am not afraid.");
    await user.click(screen.getByRole("checkbox"));
    await user.click(screen.getByRole("button", { name: "Analyze" }));
    await user.type(screen.getByLabelText(/Fictional text/), " More.");
    await act(async () => answer(ANALYSIS));
    expect(screen.getByText("No result yet")).toBeInTheDocument();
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

    // Without a file there is nothing to retry.
    await user.selectOptions(screen.getByLabelText("Source"), "upload");
    expect(
      screen.queryByRole("button", { name: "Try again" })
    ).not.toBeInTheDocument();
  });
});

describe("deletion", () => {
  beforeEach(() => {
    api.case.mockResolvedValue(detail("pending", ["in_review"]));
    api.cases.mockResolvedValue({ items: [], total: 0, page: 1, page_size: 8 });
  });

  it("explains what goes and stays, and needs the typed case ID", async () => {
    api.deleteCase.mockResolvedValue({ case_id: CASE.case_id, removed: {} });
    const user = open("/cases/SYN-EN-001");
    await user.click(await screen.findByRole("button", { name: "Delete case" }));
    const dialog = screen.getByRole("dialog", { name: "Delete SYN-EN-001?" });
    expect(dialog).toHaveTextContent("all AI analyses (1)");
    expect(dialog).toHaveTextContent("existing backups");

    const confirm = within(dialog).getByRole("button", {
      name: "Delete permanently",
    });
    const input = within(dialog).getByLabelText(/Type SYN-EN-001/);
    await user.type(input, "SYN-EN-002");
    expect(confirm).toBeDisabled();
    await user.clear(input);
    await user.type(input, "SYN-EN-001");
    await user.click(confirm);

    expect(api.deleteCase).toHaveBeenCalledExactlyOnceWith("SYN-EN-001");
    expect(await screen.findByText("SYN-EN-001 was deleted")).toBeInTheDocument();
    expect(
      await screen.findByRole("heading", { name: "Case Explorer" })
    ).toBeInTheDocument();
  });

  it("deletes nothing when cancelled", async () => {
    const user = open("/cases/SYN-EN-001");
    await user.click(await screen.findByRole("button", { name: "Delete case" }));
    await user.click(screen.getByRole("button", { name: "Cancel" }));
    expect(screen.queryByRole("dialog")).not.toBeInTheDocument();
    expect(api.deleteCase).not.toHaveBeenCalled();
  });

  it("keeps the dialog open and gives the reason when deletion fails", async () => {
    api.deleteCase.mockRejectedValue(httpError(500, { detail: "Disk problem" }));
    const user = open("/cases/SYN-EN-001");
    await user.click(await screen.findByRole("button", { name: "Delete case" }));
    await user.type(screen.getByLabelText(/Type SYN-EN-001/), "SYN-EN-001");
    await user.click(screen.getByRole("button", { name: "Delete permanently" }));
    expect(await screen.findByRole("alert")).toHaveTextContent(
      "Nothing was deleted. Disk problem"
    );
    expect(screen.getByRole("dialog")).toBeInTheDocument();
    expect(screen.getByText("I am not afraid.", { selector: ".prose" })).toBeInTheDocument();
  });
});

describe("saved transcripts", () => {
  const SAVED = {
    id: 7,
    source: "upload",
    language: "hinglish",
    model_size: "large-v3-turbo",
    machine_text: "machine words",
    corrected_text: null,
    created_at: CASE.created_at,
    corrected_at: null,
  };

  it("keeps the machine text, saves a correction and can undo edits", async () => {
    api.transcriptions.mockResolvedValue([SAVED]);
    api.correctTranscription.mockResolvedValue(SAVED);
    const user = open("/audio");
    await user.click(await screen.findByText(/Transcript 7 · Hinglish/));
    const box = screen.getByLabelText(/edit to correct/);
    await user.type(box, " fixed");
    expect(
      screen.getByText("machine words", { selector: "p" })
    ).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Undo my changes" }));
    expect(box).toHaveValue("machine words");
    await user.type(box, " fixed");
    await user.click(screen.getByRole("button", { name: "Save correction" }));
    expect(api.correctTranscription).toHaveBeenCalledWith(7, "machine words fixed");
  });

  it("is deleted after confirmation", async () => {
    api.transcriptions.mockResolvedValueOnce([SAVED]).mockResolvedValue([]);
    api.deleteTranscription.mockResolvedValue({ id: 7 });
    const user = open("/audio");
    await user.click(await screen.findByText(/Transcript 7/));
    await user.click(
      screen.getByRole("button", { name: "Delete transcript 7" })
    );
    await user.click(screen.getByRole("button", { name: "Delete permanently" }));
    expect(api.deleteTranscription).toHaveBeenCalledWith(7);
    expect(await screen.findByText("Nothing saved")).toBeInTheDocument();
  });

  it("sends the chosen language and shows the model", async () => {
    api.transcriptions.mockResolvedValue([]);
    api.transcribe.mockResolvedValue({
      ...SAVED,
      status: "completed",
      text: "machine words",
      notice: "Check it.",
      saved_id: null,
      save_message: null,
      audio_features: { pitch_median_hz: null },
    });
    const user = open("/audio");
    await user.selectOptions(screen.getByLabelText("Source"), "Bundled Hindi sample");
    await user.selectOptions(screen.getByLabelText("Spoken language"), "hinglish");
    await user.click(screen.getByRole("checkbox", { name: /is fictional/ }));
    await user.click(screen.getByRole("button", { name: "Transcribe" }));
    expect(await screen.findByText(/large-v3-turbo/)).toHaveTextContent("Hinglish");
    expect(api.transcribe.mock.calls[0][0].get("language")).toBe("hinglish");
    expect(screen.getByText(/changes are lost/)).toBeInTheDocument();
  });
});

describe("privacy", () => {
  it("states storage, limits and the real retention setting", async () => {
    api.system.mockResolvedValue({ ...SYSTEM, retention_days: 30 });
    const user = open("/support");
    await user.click(screen.getByRole("link", { name: "Privacy notice" }));
    expect(await screen.findByText(/after 30 days/)).toBeInTheDocument();
    expect(screen.getByText(/There is no login/)).toBeInTheDocument();
    expect(screen.getByText(/Backups made earlier/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "हिन्दी" }));
    expect(screen.getByText(/30 दिन/)).toBeInTheDocument();
  });

  it("shows check-in errors in Hindi", async () => {
    localStorage.setItem("sahaara_preferences", '{"language":"hi"}');
    const user = open("/check-in");
    await user.click(screen.getByRole("checkbox"));
    await user.click(screen.getByRole("button", { name: "चेक-इन शुरू करें" }));
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("ऐप के सर्वर से संपर्क नहीं");
    expect(alert).not.toHaveTextContent(/[a-z]/i);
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

  it("claims 24-hour service only where the source was checked", () => {
    for (const item of SUPPORT_RESOURCES) {
      expect(Object.keys(item.area)).toEqual(["en", "hi"]);
      if (item.open24Hours) expect(item.checked).toBeTruthy();
      expect(JSON.stringify(item)).not.toMatch(/24\s?[x×/]\s?7/i);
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
