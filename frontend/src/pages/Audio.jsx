import { useState } from "react";
import { useNavigate } from "react-router";
import { AudioLines, RotateCcw, Save, ScanText, Trash2 } from "lucide-react";

import { api, errorMessage, useApi } from "../api.js";
import ConfirmDialog from "../components/ConfirmDialog.jsx";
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

const LANGUAGE_NAMES = { en: "English", hi: "Hindi", hinglish: "Hinglish" };
export const languageName = (code) => LANGUAGE_NAMES[code] ?? code;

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

export const QUALITY = {
  no_warnings: "No quality warnings",
  check_carefully: "Check carefully",
  unreliable: "Probably unreliable",
};

function Quality({ quality, segments }) {
  const uncertain = segments.filter((segment) => segment.uncertain);
  return (
    <div className={`callout column ${quality.level}`} role="status">
      <strong>{QUALITY[quality.level]}</strong>
      {quality.warnings.length > 0 && (
        <ul>
          {quality.warnings.map((warning) => (
            <li key={warning.code}>{warning.message}</li>
          ))}
        </ul>
      )}
      {uncertain.length > 0 && (
        <>
          <span>Listen again to these passages:</span>
          <ul>
            {uncertain.map((segment) => (
              <li key={segment.start}>
                {segment.start.toFixed(1)} to {segment.end.toFixed(1)} s: “
                {segment.text.trim()}”
              </li>
            ))}
          </ul>
        </>
      )}
      <small>{quality.explanation}</small>
    </div>
  );
}

function Features({ features }) {
  const hertz = (value) => (value === null ? "Not measured" : `${value} Hz`);
  return (
    <details>
      <summary>Sound measurements, separate from the text evidence</summary>
      <p className="hint">
        These describe the recording only. They do not show what the speaker
        feels, and no rule, model or review uses them.
      </p>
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
      <div>
        <h3>Machine transcript (unchanged)</h3>
        <p className="prose">{machineText}</p>
      </div>
      <Field
        label="Your transcript (edit to correct mistakes)"
        hint={
          savedId
            ? "Saved separately from the machine transcript."
            : "This transcript is not saved, so your changes are lost when you leave the page."
        }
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
          disabled={busy || text === machineText}
          onClick={() => setText(machineText)}
        >
          <RotateCcw size={16} aria-hidden /> Undo my changes
        </button>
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

function SavedTranscript({ item, onChanged, onDeleted }) {
  const toast = useToast();
  const [deleting, setDeleting] = useState(false);

  async function remove() {
    await api.deleteTranscription(item.id);
    toast(`Transcript ${item.id} was deleted`);
    onDeleted(item.id);
  }

  return (
    <details>
      <summary>
        Transcript {item.id}, {languageName(item.language)},{" "}
        {formatDateTime(item.created_at)},{" "}
        {item.corrected_text ? "corrected" : "not corrected"}
      </summary>
      <p className="hint">Made by the Whisper {item.model_size} model</p>
      <TranscriptEditor
        machineText={item.machine_text}
        initial={item.corrected_text}
        savedId={item.id}
        onSaved={onChanged}
      />
      <p>
        <button className="button small" onClick={() => setDeleting(true)}>
          <Trash2 size={14} aria-hidden /> Delete transcript {item.id}
        </button>
      </p>
      {deleting && (
        <ConfirmDialog
          title={`Delete transcript ${item.id}?`}
          confirmLabel="Delete permanently"
          onConfirm={remove}
          onClose={() => setDeleting(false)}
        >
          <p>
            This deletes the machine transcript and your correction, and cannot
            be undone in the app. A history entry with the number and time,
            existing backups, and any case made from this text stay.
          </p>
        </ConfirmDialog>
      )}
    </details>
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
      if (!system.data?.speech_model_downloaded) system.reload();
    } catch (error) {
      setJob({ status: "error", message: errorMessage(error) });
    }
  }

  function forget(id) {
    saved.reload();
    // The same transcript may still be open above; it is now unsaved.
    setJob((current) =>
      current.result?.saved_id === id
        ? { ...current, result: { ...current.result, saved_id: null } }
        : current
    );
  }

  return (
    <>
      <PageHeader title="Audio Transcription">
        Speech is transcribed on this computer by the open-source Whisper model.
        Mistakes are common, especially with names, noise and real
        conversation, so always check the result.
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
                <option value="hinglish">Hinglish (Hindi with English words)</option>
              </select>
            </Field>
            <p className="hint">
              Choose the language if you know it. Automatic detection never
              reports Hinglish.
            </p>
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
                The first run downloads the speech model (about{" "}
                {system.data.speech_model_download_mb} MB) and can take several
                minutes.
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
            <ErrorState
              message={job.message}
              onRetry={ready ? transcribe : undefined}
            />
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
                    Language: {languageName(job.result.language)}. Model:
                    Whisper {job.result.model_size}.
                    {job.result.saved_id ? " Saved." : " Not saved."}
                  </p>
                  <TranscriptEditor
                    machineText={job.result.text}
                    savedId={job.result.saved_id}
                    onSaved={saved.reload}
                  />
                </>
              )}
              <Quality
                quality={job.result.quality}
                segments={job.result.segments}
              />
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
                <SavedTranscript
                  key={`${item.id}-${item.corrected_at}`}
                  item={item}
                  onChanged={saved.reload}
                  onDeleted={forget}
                />
              ))
            )
          }
        </Loadable>
      </Card>
    </>
  );
}
