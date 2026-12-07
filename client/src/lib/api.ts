// API client (arch §4): the device id, the outbox, client logs, and requests to the rest of the
// App API (students, the session, parent login). The outbox (lib/outbox.ts) keeps what a student
// did (finished attempts, finished concept lessons, skipped items) through a Wi-Fi drop and sends
// it, in order, when the piano server is reachable again (§2.1). iPadOS may clear local storage
// when space is low; the device then registers again as a new device (§5), and practice never
// waits on the network.

import type { AttemptRewards } from "./awards";
import { Outbox, fromLegacy, validEntries, type OutboxEntry, type OutboxStore } from "./outbox";
import type { SongStage } from "./songs";

const API = "/api";
const DEVICE_KEY = "pm.device.v1";
const OUTBOX_KEY = "pm.outbox.v2";
const OLD_OUTBOX_KEY = "pm.outbox.v1";      // bare attempts, before v0.62
const STATE_KEY = "pm.state.v1";            // each student's last state (lib/app.svelte.ts): given up first when storage is full
const OUTBOX_MAX = 200;
/** This build (v0.62): the architecture's version and the git commit it was built from, e.g.
 *  "0.62+1a2b3c4" (vite.config.ts). Every attempt records it, so a score can be traced to the
 *  rules that gave it. */
export const CLIENT_VERSION: string = __APP_VERSION__;

/** An App API refusal: `detail` is the server's reason (a string, or e.g. {triesLeft}). */
export class ApiError extends Error {
  constructor(readonly status: number, readonly detail: unknown) {
    super(typeof detail === "string" ? detail : (detail as { message?: string })?.message ?? `HTTP ${status}`);
  }
}

function read<T>(key: string, fallback: T): T {
  try {
    const v = localStorage.getItem(key);
    return v ? (JSON.parse(v) as T) : fallback;
  } catch {
    return fallback;
  }
}

function write(key: string, value: unknown): boolean {
  try {
    localStorage.setItem(key, JSON.stringify(value));
    return true;
  } catch {
    return false;                        // storage full or blocked
  }
}

/** The outbox in this browser's storage; what an older app left there (bare attempts) comes first. */
const outboxStore: OutboxStore = {
  load(): OutboxEntry[] {
    const old = fromLegacy(read<unknown>(OLD_OUTBOX_KEY, []));
    const now = validEntries(read<unknown>(OUTBOX_KEY, []));
    const ids = new Set(now.map((e) => e.id));
    return [...old.filter((e) => !ids.has(e.id)), ...now];
  },
  save(entries: OutboxEntry[]): boolean {
    if (!write(OUTBOX_KEY, entries)) return false;
    try { localStorage.removeItem(OLD_OUTBOX_KEY); } catch { /* read again next time; ids make it harmless */ }
    return true;
  },
};

function newId(): string {
  if (typeof crypto !== "undefined" && "randomUUID" in crypto) return crypto.randomUUID();
  return "xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx".replace(/[xy]/g, (c) => {
    const r = (Math.random() * 16) | 0;
    return (c === "x" ? r : (r & 0x3) | 0x8).toString(16);
  });
}

async function send(path: string, method: string, body: unknown, headers: Record<string, string> = {}): Promise<Response> {
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 10000);
  try {
    return await fetch(API + path, {
      method,
      headers: { "Content-Type": "application/json", ...headers },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: ctrl.signal,
    });
  } finally {
    clearTimeout(timer);
  }
}

interface LogEntry { time: string; level: "info" | "warning" | "error"; message: string; context?: unknown }

/** What the lesson engine changed after a stored attempt (api students.after_attempt). */
export interface AttemptEffects extends Partial<AttemptRewards> {
  passed: string[]; mastered: string[]; reviewed: string[]; item: unknown;
  song?: { stage: SongStage; was: SongStage };     // the song reached a new stage (§8.12)
}

/** What the server answered a finished concept lesson (api students.lesson_done). */
export interface LessonStored { status: string; awards?: unknown[] }

class ApiClient {
  readonly deviceId: string;
  pending = 0;                         // what waits in the outbox: attempts, finished lessons, skips
  /** The outbox is in memory only (storage full or blocked): it would not survive a relaunch. */
  unsaved = false;
  online: boolean | null = null;       // null until the first request
  parentToken: string | null = null;   // the parent session, in memory only (arch §11.1)
  studentId: string | null = null;     // who is playing, for the client log
  private logs: LogEntry[] = [];
  private logTimer = 0;
  private listeners = new Set<() => void>();
  private storedListeners = new Set<(id: string, effects: AttemptEffects | null) => void>();
  private lessonListeners = new Set<(id: string, r: LessonStored | null) => void>();
  private readonly outbox: Outbox;

  constructor() {
    let id = read<string | null>(DEVICE_KEY, null);
    if (!id) {
      id = newId();
      write(DEVICE_KEY, id);
    }
    this.deviceId = id;
    this.outbox = new Outbox(outboxStore, (path, body) => send(path, "POST", body), {
      stored: (e, data) => {
        if (e.kind === "attempt") for (const fn of this.storedListeners) fn(e.id, (data as { effects?: AttemptEffects } | null)?.effects ?? null);
        if (e.kind === "lesson") for (const fn of this.lessonListeners) fn(e.id, data as LessonStored | null);
      },
      rejected: (e, status, body) => this.log("error", `${e.kind} rejected: HTTP ${status}`, { id: e.id, path: e.path, body }),
      dropped: (es) => this.log("error", `outbox full: ${es.length} unsent ${es.length === 1 ? "entry" : "entries"} dropped`,
                                { ids: es.map((e) => e.id), kinds: es.map((e) => e.kind) }),
      saved: (ok) => {
        this.unsaved = !ok;
        this.log(ok ? "info" : "error", ok ? "outbox saved again" :
          "outbox not saved: this browser's storage is full or blocked; plays are kept in memory and sent, but would be lost if the app closed first",
          { pending: this.outbox.pending });
      },
      // the copy of each student's last state is only a convenience offline: it goes first
      makeRoom: () => {
        try {
          if (localStorage.getItem(STATE_KEY) === null) return false;
          localStorage.removeItem(STATE_KEY);
          return true;
        } catch {
          return false;
        }
      },
      changed: () => this.sync(),
    }, OUTBOX_MAX);
    this.pending = this.outbox.pending;
  }

  private sync(): void {
    this.pending = this.outbox.pending;
    if (this.outbox.online !== null) this.online = this.outbox.online;
    this.changed();
  }

  onChange(fn: () => void): () => void {
    this.listeners.add(fn);
    return () => this.listeners.delete(fn);
  }

  private changed(): void {
    for (const fn of this.listeners) fn();
  }

  /** Called when the server has stored an attempt from the outbox, with what it changed. */
  onStored(fn: (id: string, effects: AttemptEffects | null) => void): () => void {
    this.storedListeners.add(fn);
    return () => this.storedListeners.delete(fn);
  }

  /** Called when the server has counted a finished concept lesson from the outbox. */
  onLessonStored(fn: (id: string, r: LessonStored | null) => void): () => void {
    this.lessonListeners.add(fn);
    return () => this.lessonListeners.delete(fn);
  }

  /** A JSON request to the App API; throws ApiError for a refusal, TypeError when unreachable. */
  async request<T>(path: string, method = "GET", body?: unknown): Promise<T> {
    const headers: Record<string, string> = this.parentToken ? { "X-Parent-Token": this.parentToken } : {};
    let r: Response;
    try {
      r = await send(path, method, body, headers);
    } catch (e) {
      this.online = false;
      this.changed();
      throw e;
    }
    this.online = true;
    const data = await r.json().catch(() => null);
    if (!r.ok) throw new ApiError(r.status, data?.detail ?? null);
    return data as T;
  }

  /** Register (or refresh) this device, then send anything left in the outbox. */
  async start(): Promise<void> {
    try {
      const r = await send(`/devices/${this.deviceId}`, "PUT", { userAgent: navigator.userAgent, clientVersion: CLIENT_VERSION });
      this.online = r.ok;
    } catch {
      this.online = false;
    }
    this.changed();
    window.addEventListener("online", () => void this.flush());
    setInterval(() => void this.flush(), 30000);
    await this.flush();
  }

  /** Queue an attempt and try to send it now. Attempt ids make resends harmless. */
  saveAttempt(attempt: { id: string } & Record<string, unknown>): void {
    this.outbox.add({ id: attempt.id, kind: "attempt", path: "/attempts",
                      body: { ...attempt, deviceId: this.deviceId, clientVersion: CLIENT_VERSION } });
  }

  /** Queue a finished concept lesson (v0.62: it used to be sent once, and a Wi-Fi drop at that
   *  moment lost it). Returns its id, which `onLessonStored` reports when the server has it. */
  saveLesson(studentId: string, skillId: string, body: { itemId: string | null; seconds: number; check?: { questions: number; points: number } }): string {
    const id = newId();
    this.outbox.add({ id, kind: "lesson", path: `/students/${studentId}/lessons/${encodeURIComponent(skillId)}/done`,
                      body: { ...body, id, at: new Date().toISOString(), deviceId: this.deviceId } });
    return id;
  }

  /** Queue a skipped session item. */
  saveSkip(studentId: string, itemId: string): void {
    this.outbox.add({ id: newId(), kind: "skip", path: `/students/${studentId}/session/skip`,
                      body: { itemId, at: new Date().toISOString() } });
  }

  /** Send what waits in the outbox; resolves when it is empty or the server can't be reached. */
  flush(): Promise<void> {
    return this.outbox.flush();
  }

  /** A recording's part for the dev box (lib/micRecording.svelte.ts): a file on the piano server,
   *  sent with the parent's session (v0.62; it was a client log entry). */
  async sendRecordingPart(id: string, part: number, body: unknown): Promise<boolean> {
    try {
      const r = await send(`/recordings/${id}/parts/${part}`, "PUT", body, this.parentToken ? { "X-Parent-Token": this.parentToken } : {});
      return r.ok;
    } catch {
      return false;
    }
  }

  /** Client events and errors for the parent's "Recent problems" list (§11.3); sent in batches. */
  log(level: LogEntry["level"], message: string, context?: unknown): void {
    this.logs.push({ time: new Date().toISOString(), level, message, context });
    if (this.logs.length > 100) this.logs.shift();
    clearTimeout(this.logTimer);
    this.logTimer = window.setTimeout(() => void this.sendLogs(), 2000);
  }

  private async sendLogs(): Promise<void> {
    if (!this.logs.length) return;
    const batch = this.logs.splice(0);
    try {
      const r = await send("/logs", "POST", { deviceId: this.deviceId, studentId: this.studentId, entries: batch });
      if (!r.ok && r.status >= 500) this.logs.unshift(...batch);
    } catch {
      this.logs.unshift(...batch);
    }
  }
}

export const api = new ApiClient();
