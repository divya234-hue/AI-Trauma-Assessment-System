import { useState } from "react";
import { useNavigate } from "react-router";
import { AudioLines, Save, ScanText } from "lucide-react";

import { api, errorMessage, useApi } from "../api.js";
import {
  Card,
  Checkbox,
  EmptyState,
  ErrorState,
  Field,
  Loadable,
  PageHeader,
  Skeleton,
  formatDateTime,
} from "../components/ui.jsx";
import { useToast } from "../toast.jsx";

const EXTENSIONS = [".wav", ".mp3", ".m4a", ".flac", ".ogg", ".webm"];
const SAMPLES = {
  "synthetic_whisper_smoke_test.wav": "Bundled English sample",
  "synthetic_hindi_whisper_smoke_test.wav": "Bundled Hindi sample",
};

const LANGUAGE_NAMES = { en: "English", hi: "Hindi" };

/** Return a reason to refuse the file, or "". The server checks again. */
export function checkFile(file, maxMb) {
  const name = file.name.toLowerCase();
  if (!EXTENSIONS.some((extension) => name.endsWith(extension))) {
    return `Choose one of these file types: ${EXTENSIONS.join(", ")}`;
  }
  if (file.size === 0) return "This file is empty.";
  if (file.size > maxMb * 1024 * 1024) {
    return `This file is larger than ${maxMb} MB.`;
  }
  return "";
}

function Features({ features }) {
  const hertz = (value) => (value === null ? "Not measured" : `${value} Hz`);
  return (
    <details>
      <summary>Experimental sound measurements</summary>
      <dl className="facts">
        <dt>Duration</dt>
        <dd>{features.duration_seconds} s</dd>
        <dt>Pauses</dt>
        <dd>{features.internal_pause_count}</dd>
        <dt>Words per minute</dt>
        <dd>{features.words_per_minute ?? "Not measured"}</dd>
        <dt>Median pitch</dt>
        <dd>{hertz(features.pitch_median_hz)}</dd>
      </dl>
      <p className="hint">{features.limitations}</p>
    </details>
  );
}

function TranscriptEditor({ machineText, initial, savedId, onSaved }) {
  const toast = useToast();
  const navigate = useNavigate();
  const [text, setText] = useState(initial ?? machineText);
  const [busy, setBusy] = useState(false);

  async function save() {
    setBusy(true);
    try {
      await api.correctTranscription(savedId, text);
      toast("Correction saved");
      onSaved();
    } catch (error) {
      toast(errorMessage(error), "error");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="stack">
      <Field
        label="Transcript (edit to correct mistakes)"
        hint="The original machine transcript is kept separately."
      >
        <textarea
          rows={5}
          value={text}
          maxLength={5000}
          onChange={(event) => setText(event.target.value)}
        />
      </Field>
      <div className="actions">
        {savedId && (
          <button
            className="button primary"
            disabled={busy || !text.trim()}
            onClick={save}
          >
            <Save size={16} aria-hidden /> Save correction
          </button>
        )}
        <button
          className="button"
          disabled={!text.trim()}
          onClick={() => navigate("/analysis", { state: { text } })}
        >
          <ScanText size={16} aria-hidden /> Use in AI Analysis
        </button>
      </div>
    </div>
  );
}

export default function Audio() {
  const system = useApi(api.system);
  const saved = useApi(api.transcriptions);
  const [source, setSource] = useState("upload");
  const [file, setFile] = useState(null);
  const [language, setLanguage] = useState("");
  const [confirmed, setConfirmed] = useState(false);
  const [save, setSave] = useState(false);
  const [job, setJob] = useState({ status: "idle" });

  const maxMb = system.data?.max_upload_mb ?? 10;
  const maxSeconds = system.data?.max_audio_seconds ?? 120;
  const uploading = source === "upload";
  const problem = uploading && file ? checkFile(file, maxMb) : "";
  const working = job.status === "working";
  const ready = confirmed && !working && (!uploading || (file && !problem));

  async function transcribe(event) {
    event?.preventDefault();
    const form = new FormData();
    if (uploading) form.append("file", file);
    else form.append("sample_id", source);
    form.append("confirm_synthetic", String(confirmed));
    form.append("save", String(save));
    if (language) form.append("language", language);

    setJob({ status: "working" });
    try {
      const result = await api.transcribe(form);
      setJob({ status: "done", result, id: Date.now() });
      if (result.saved_id) saved.reload();
    } catch (error) {
      setJob({ status: "error", message: errorMessage(error) });
    }
  }

  return (
    <>
      <PageHeader title="Audio Transcription">
        Speech is transcribed on this computer by the open-source Whisper model.
        Mistakes are common, so always check the result.
      </PageHeader>
      <div className="grid two">
        <Card title="Recording">
          <form className="stack" onSubmit={transcribe}>
            <Field label="Source">
              <select
                value={source}
                onChange={(event) => setSource(event.target.value)}
              >
                <option value="upload">Upload a fictional recording</option>
                {Object.entries(SAMPLES).map(([id, label]) => (
                  <option key={id} value={id}>
                    {label}
                  </option>
                ))}
              </select>
            </Field>
            {uploading && (
              <Field
                label="Audio file"
                hint={`WAV, MP3, M4A, FLAC, OGG or WebM. Up to ${maxMb} MB and ${maxSeconds} seconds.`}
              >
                <input
                  type="file"
                  accept={EXTENSIONS.join(",")}
                  onChange={(event) => setFile(event.target.files[0] ?? null)}
                />
              </Field>
            )}
            {problem && (
              <p className="field-error" role="alert">
                {problem}
              </p>
            )}
            <Field label="Spoken language">
              <select
                value={language}
                onChange={(event) => setLanguage(event.target.value)}
              >
                <option value="">Detect automatically</option>
                <option value="en">English</option>
                <option value="hi">Hindi</option>
              </select>
            </Field>
            <Checkbox checked={confirmed} onChange={setConfirmed}>
              This recording is fictional and contains no real person’s story.
            </Checkbox>
            <Checkbox checked={save} onChange={setSave}>
              Save the transcript on this computer (the audio is never saved).
            </Checkbox>
            <button className="button primary" disabled={!ready}>
              <AudioLines size={16} aria-hidden />
              {working ? "Transcribing…" : "Transcribe"}
            </button>
            {system.data && !system.data.speech_model_downloaded && (
              <p className="hint">
                The first run downloads the speech model (about 460 MB) and can
                take several minutes.
              </p>
            )}
          </form>
        </Card>

        <Card title="Transcript">
          {job.status === "idle" && (
            <EmptyState title="No transcript yet">
              Choose a recording and select Transcribe.
            </EmptyState>
          )}
          {working && <Skeleton rows={4} />}
          {job.status === "error" && (
            <ErrorState message={job.message} onRetry={transcribe} />
          )}
          {job.status === "done" && (
            <div className="stack" key={job.id}>
              {job.result.save_message && (
                <p className="field-error">{job.result.save_message}</p>
              )}
              {job.result.status === "no_speech_detected" ? (
                <EmptyState title="No speech detected">
                  Try a clearer recording or choose the language yourself.
                </EmptyState>
              ) : (
                <>
                  <p className="hint">
                    Language: {LANGUAGE_NAMES[job.result.language] ?? job.result.language}
                    {job.result.saved_id ? " · saved" : " · not saved"}
                  </p>
                  <TranscriptEditor
                    machineText={job.result.text}
                    savedId={job.result.saved_id}
                    onSaved={saved.reload}
                  />
                </>
              )}
              <Features features={job.result.audio_features} />
              <p className="hint">{job.result.notice}</p>
            </div>
          )}
        </Card>
      </div>

      <Card title="Saved transcripts" hint="Latest 50">
        <Loadable state={saved} rows={2}>
          {(items) =>
            items.length === 0 ? (
              <EmptyState title="Nothing saved" />
            ) : (
              items.map((item) => (
                <details key={`${item.id}-${item.corrected_at}`}>
                  <summary>
                    Transcript {item.id} · {formatDateTime(item.created_at)} ·{" "}
                    {item.corrected_text ? "corrected" : "not corrected"}
                  </summary>
                  <p className="hint">Machine transcript: {item.machine_text}</p>
                  <TranscriptEditor
                    machineText={item.machine_text}
                    initial={item.corrected_text}
                    savedId={item.id}
                    onSaved={saved.reload}
                  />
                </details>
              ))
            )
          }
        </Loadable>
      </Card>
    </>
  );
}
