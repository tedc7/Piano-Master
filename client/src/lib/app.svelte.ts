// App-wide state shared by the screens: this device's settings, the audio engine, the piano input
// (MIDI, or for now the microphone),
// who is playing (a student, or the parent after the PIN), and the student's state from the lesson
// engine on the piano server (skills, today's session, today's practice time, favorites, and the
// rewards: the star collection and medals, M10).
//
// The server decides; the client keeps a copy of each student's last state in this browser and
// updates it straight away when an item is finished, so a Wi-Fi drop never stops practice. The
// copy is replaced by the server's as soon as every attempt in the outbox has been sent.
import { api, ApiError } from "./api";
import { AudioEngine } from "./audio";
import { groupHeadline, type Award, type AwardKind, type Rewards, type Tier } from "./awards";
import { PianoInput, type InputMode } from "./input";
import { MicInput } from "./mic";
import { MidiInput, type MidiStatus } from "./midi";
import type { ItemResult, Progress, Session, SessionItem, SkillProgress, StudentState } from "./progress";
import { go } from "./route";
import {
  loadDevice, loadParentSettings, saveDevice, saveParentSettings, toggleIn, withDefaults,
  type DeviceSettings, type Settings, type StudentSettings,
} from "./settings";
import type { SongState } from "./songs";
import type { Preset } from "./types";

/** Full-screen reminder threshold (arch §2.2): 87 px of app bars on the iPad A16, 0 in full
 *  screen. */
export const FULL_SCREEN_GAP_PX = 40;

/** A moment shown over any screen (Celebration.svelte): a unit or level medal, or what a concept
 *  lesson earned (it has no result screen of its own). */
export interface Celebration { headline: string; title: string; detail: string; kind: AwardKind | null; tier: Tier | null }

export interface Student { id: string; name: string; avatar: string; status?: string; settings: StudentSettings; targetMinutes?: number }

const STUDENTS_KEY = "pm.students.v1";
const STATE_KEY = "pm.state.v1";
const FAV_KEY = "pm.parent-favorites.v1";
const PING_MS = 60 * 1000;

function read<T>(key: string, fallback: T): T {
  try {
    const v = localStorage.getItem(key);
    return v ? (JSON.parse(v) as T) : fallback;
  } catch {
    return fallback;
  }
}

function write(key: string, value: unknown): void {
  try { localStorage.setItem(key, JSON.stringify(value)); } catch { /* not kept over a reload */ }
}

class AppState {
  device = $state<DeviceSettings>(loadDevice());
  /** The current player's settings: the student's, from the server, or the parent's own. */
  prefs = $state<StudentSettings>(loadParentSettings());
  inputStatus = $state<MidiStatus>("starting");
  pianoName = $state<string | null>(null);
  midiNames = $state<string[]>([]);
  screenGap = $state(0);
  students = $state<Student[]>(read<Student[]>(STUDENTS_KEY, []));
  studentsStatus = $state<"loading" | "ok" | "offline">("loading");
  student = $state<Student | null>(null);
  parentMode = $state(false);
  pinSet = $state<boolean | null>(null);
  /** The piano server works with a dev box (v0.51): its parent can ask the Claude skills for songs
   *  and fixes. Another family's server has none, and those parts of parent mode are hidden. */
  songTools = $state(false);
  autoLogoutMinutes = $state(10);
  // the student's state from the lesson engine
  progress = $state<Progress>(new Map());
  session = $state<Session | null>(null);
  day = $state<StudentState["day"] | null>(null);
  favorites = $state<string[]>([]);
  rewards = $state<Rewards | null>(null);
  /** Each song's progress (§8.12): its stage and next step, by piece id. */
  songs = $state<Record<string, SongState>>({});
  /** Each finished level's practice days, by level (v0.60, the Journey map). */
  levelDays = $state<Record<string, number>>({});
  celebrations = $state<Celebration[]>([]);
  stateStatus = $state<"none" | "loading" | "ok" | "offline">("none");
  stateError = $state("");
  /** Where the Play screen's Back button goes: the screen that opened the song. */
  returnTo = "session";
  /** Set by Back: the screen it returns to puts back how it was left (lib/keep.ts). */
  private returning: string | null = null;
  private lastTouch = 0;
  private lastPing = 0;
  private refreshTimer = 0;
  /** Finished lessons waiting in the outbox, by their id: what to celebrate when the server answers. */
  private lessonsSent = new Map<string, { studentId: string; was: string | undefined; name: string }>();
  readonly isIPad = /iPad|iPhone|Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1;
  readonly audio = new AudioEngine();
  readonly midi: MidiInput;
  readonly mic: MicInput;
  /** Where the screens hear the piano: the MIDI input or the microphone, as the parent chose. */
  readonly input: PianoInput;

  constructor() {
    this.midi = new MidiInput(() => this.device.pianoName);
    this.mic = new MicInput(this.audio, () => this.device.micSensitivity, () => this.device.micVoiceProcessing,
                            () => this.device.keyboardSize);
    this.input = new PianoInput(this.midi, this.mic, () => this.device.inputMode);
    // the audio's state in the logs (v0.58): iPadOS stops it when the audio route changes (a USB
    // piano switched on, a call), and a stopped audio clock froze the Play screen; a new context
    // replaces a stopped one, and the microphone, which listens through it, starts again
    this.audio.onStateChange((state, rebuilt) => {
      api.log(state === "running" && !rebuilt ? "info" : "warning", rebuilt ? "audio restarted (a new audio context)" : `audio ${state}`,
              { input: this.input.inputName, hidden: document.hidden });
      if (rebuilt && this.micMode) void this.mic.restart();
    });
    this.input.onChange(() => {
      if (this.input.status !== this.inputStatus || this.input.inputName !== this.pianoName) {
        api.log("info", `${this.device.inputMode === "mic" ? "Microphone" : "MIDI"} ${this.input.status}`,
                { input: this.input.inputName, inputs: this.midi.names });
      }
      this.inputStatus = this.input.status;
      this.pianoName = this.input.inputName;
      this.midiNames = [...this.midi.names];
    });
    const measure = () => {
      // iOS reports screen.width/height in portrait terms whatever the orientation
      const landscape = window.innerWidth > window.innerHeight;
      const tall = landscape ? Math.min(screen.width, screen.height) : Math.max(screen.width, screen.height);
      this.screenGap = tall - window.innerHeight;
    };
    measure();
    window.addEventListener("resize", measure);
    window.addEventListener("pointerdown", () => this.touched(), { capture: true });
    // start the audio on the first tap anywhere (iPadOS only starts it from one), so a lesson that opens
    // after it can read its first card aloud
    for (const ev of ["touchend", "click"]) window.addEventListener(ev, () => this.audio.unlock(), { capture: true });
    document.addEventListener("visibilitychange", () => { if (document.hidden) this.leaveParent(); });
    setInterval(() => {
      if (this.parentMode && performance.now() - this.lastTouch > this.autoLogoutMinutes * 60000) this.leaveParent();
    }, 15000);
    // an attempt reached the server: its state now includes it
    const stored = () => {
      clearTimeout(this.refreshTimer);
      this.refreshTimer = window.setTimeout(() => void this.refresh(), 300);
    };
    api.onStored(stored);
    // a finished concept lesson reached the server (through the outbox, v0.62): what it earned
    api.onLessonStored((id, r) => {
      const sent = this.lessonsSent.get(id);
      this.lessonsSent.delete(id);
      if (sent && r && sent.studentId === this.student?.id) {
        // a theory skill passes (or is mastered) by its lesson's questions (arch §7.8)
        const moved = r.status !== sent.was && (r.status === "passed" || r.status === "mastered");
        const skill: Celebration[] = moved
          ? [{ headline: r.status === "mastered" ? "Skill mastered" : "Skill passed", title: sent.name, detail: "", kind: null, tier: null }]
          : [];
        this.celebrate([...skill, ...((r.awards ?? []) as Award[]).map(awardMoment)]);
      }
      stored();
    });
    this.applyMix();
  }

  /** This device's settings and the player's, as the Play screen and the player read them. The
   *  latency offset is the chosen input's. */
  get settings(): Settings {
    const mic = this.device.inputMode === "mic";
    return { ...this.device, ...this.prefs, latencyOffsetMs: mic ? this.device.micLatencyOffsetMs : this.device.latencyOffsetMs };
  }

  get micMode(): boolean {
    return this.device.inputMode === "mic";
  }

  /** In Play mode with the microphone, the vocals and backing stay quiet while the child plays. */
  get quietMusic(): boolean {
    return this.micMode && this.device.micQuietMusic;
  }

  // ------------------------------------------------------------------ players

  async loadStudents(): Promise<void> {
    try {
      const r = await api.request<{ students: Student[] }>("/students");
      this.students = r.students.map((s) => ({ ...s, settings: withDefaults(s.settings) }));
      this.studentsStatus = "ok";
      write(STUDENTS_KEY, this.students);
    } catch {
      this.studentsStatus = "offline";
    }
    try {
      const p = await api.request<{ pinSet: boolean; autoLogoutMinutes: number; songTools?: boolean }>("/parent");
      this.pinSet = p.pinSet;
      this.songTools = !!p.songTools;
      this.autoLogoutMinutes = p.autoLogoutMinutes;
    } catch { /* asked again on the PIN screen */ }
  }

  chooseStudent(s: Student): void {
    this.leaveParent(false);
    this.student = s;
    this.prefs = withDefaults(s.settings);
    api.studentId = s.id;
    this.applyMix();
    const cached = read<Record<string, StudentState>>(STATE_KEY, {})[s.id];
    if (cached && cached.day?.date === new Date().toLocaleDateString("en-CA")) this.apply(cached, false);
    else this.clearState();
    go("session");
    void this.refresh();
  }

  /** Back to the player picker; the parent is logged out. */
  switchPlayer(): void {
    this.leaveParent(false);
    this.student = null;
    api.studentId = null;
    this.clearState();
    go("");
  }

  /** Parent login (arch §11.1): the server checks the PIN. Throws ApiError with the reason. */
  async enterParent(pin: string): Promise<void> {
    const r = await api.request<{ token: string; autoLogoutMinutes: number }>("/parent/login", "POST", { pin });
    this.startParent(r.token, r.autoLogoutMinutes);
  }

  /** The first PIN, on a new piano server: it also logs the parent in. */
  async setFirstPin(pin: string): Promise<void> {
    const r = await api.request<{ token: string; autoLogoutMinutes: number }>("/parent/pin", "POST", { pin });
    this.pinSet = true;
    this.startParent(r.token, r.autoLogoutMinutes);
  }

  private startParent(token: string, minutes: number): void {
    this.student = null;
    api.studentId = null;
    this.clearState();
    api.parentToken = token;
    this.autoLogoutMinutes = minutes;
    this.parentMode = true;
    this.prefs = loadParentSettings();
    this.applyMix();
    this.lastTouch = this.lastPing = performance.now();
    api.log("info", "parent mode on");
    go("config");
  }

  /** Log the parent out (after the idle time, when the device sleeps, or on Switch player). */
  leaveParent(toPicker = true): void {
    if (!this.parentMode) return;
    this.parentMode = false;
    void api.request("/parent/logout", "POST").catch(() => {});
    api.parentToken = null;
    api.log("info", "parent mode off");
    if (toPicker) go("");
  }

  private touched(): void {
    this.lastTouch = performance.now();
    // keep the server's parent session alive while the parent is using Config
    if (this.parentMode && this.lastTouch - this.lastPing > PING_MS) {
      this.lastPing = this.lastTouch;
      api.request("/parent/ping", "POST").catch((e) => { if (e instanceof ApiError && e.status === 401) this.leaveParent(); });
    }
  }

  /** A parent request refused because the server's session ended: log out here too. */
  parentRefused(e: unknown): boolean {
    if (e instanceof ApiError && e.status === 401 && this.parentMode) {
      this.leaveParent();
      return true;
    }
    return false;
  }

  openPiece(id: string, from: string): void {
    this.returnTo = from;
    go(`play/${id}`);
  }

  /** A concept lesson opened from a screen (the Journey): its Back returns there as it was left. */
  lessonFrom: string | null = null;
  openLesson(skillId: string, from: string): void {
    this.returnTo = from;
    this.lessonFrom = from;
    go(`lesson/${encodeURIComponent(skillId)}`);
  }

  /** The Play screen's Back: to the screen that opened the song, as it was left. */
  back(): void {
    this.returning = this.returnTo;
    go(this.returnTo);
  }

  /** Whether the screen at `key` is being returned to by Back (asked once, as it opens). */
  takeReturn(key: string): boolean {
    const yes = this.returning === key;
    if (yes) this.returning = null;
    return yes;
  }

  // ------------------------------------------------------------------ the student's state

  private clearState(): void {
    this.progress = new Map();
    this.session = null;
    this.day = null;
    this.favorites = this.parentMode ? read<string[]>(FAV_KEY, []) : [];
    this.rewards = null;
    this.songs = {};
    this.levelDays = {};
    this.celebrations = [];
    this.stateStatus = "none";
    this.stateError = "";
  }

  private apply(st: StudentState, fresh: boolean): void {
    this.progress = new Map(st.skills.map((k) => [k.skillId, k]));
    this.session = st.session;
    this.day = st.day;
    this.favorites = st.favorites;
    this.rewards = st.rewards ?? null;
    this.songs = st.songs ?? {};
    this.levelDays = st.levelDays ?? {};
    this.stateStatus = fresh ? "ok" : "offline";
    if (fresh) this.cache();
  }

  private cache(): void {
    if (!this.student || !this.session || !this.day) return;
    const all = read<Record<string, StudentState>>(STATE_KEY, {});
    all[this.student.id] = {
      student: $state.snapshot(this.student) as StudentState["student"], contentVersion: "",
      skills: [...this.progress.values()].map((p) => $state.snapshot(p) as SkillProgress),
      session: $state.snapshot(this.session) as Session, day: $state.snapshot(this.day) as StudentState["day"],
      favorites: [...this.favorites],
      rewards: this.rewards ? ($state.snapshot(this.rewards) as Rewards) : undefined,
      songs: $state.snapshot(this.songs) as Record<string, SongState>,
      levelDays: { ...this.levelDays },
    };
    write(STATE_KEY, all);
  }

  /** The server's state for the student, once the outbox is empty (so nothing played is lost). */
  async refresh(): Promise<void> {
    const s = this.student;
    if (!s) return;
    if (this.stateStatus === "none") this.stateStatus = "loading";
    await api.flush();
    if (api.pending > 0) {
      this.stateStatus = this.session ? "offline" : "none";
      this.stateError = "The piano server can't be reached; plays are kept and sent later.";
      return;
    }
    try {
      const st = await api.request<StudentState>(`/students/${s.id}/state?device_id=${api.deviceId}`);
      if (this.student?.id !== s.id) return;
      this.apply(st, true);
      this.stateError = "";
    } catch (e) {
      this.stateStatus = this.session ? "offline" : "none";
      this.stateError = `Can't reach the piano server (${(e as Error).message}).`;
    }
  }

  get sessionItem(): SessionItem | null {
    return this.session?.items.find((i) => !i.done) ?? null;
  }

  item(id: string | null | undefined): SessionItem | null {
    return (id && this.session?.items.find((i) => i.id === id)) || null;
  }

  /** Item finished: a song played to the end (or once round its section), or a concept lesson.
   *  It is checked off straight away, however the student leaves the screen; the server does the
   *  same when the attempt reaches it. Playing it again keeps the better stars. */
  completeItem(id: string, r: ItemResult | null): void {
    const it = this.item(id);
    if (!it) return;
    it.done = true;
    if (r && (!it.result || (r.accuracyStars ?? 0) >= (it.result.accuracyStars ?? 0))) it.result = r;
    const skill = it.skillId ? this.progress.get(it.skillId) : undefined;
    if (r && skill && skill.status === "current" && (r.accuracyStars ?? 0) < 3) it.tries++;
    this.cache();
  }

  /** Skip once: the item moves to the end of the queue (§8.5). */
  skipItem(id: string): void {
    const s = this.session;
    const i = s?.items.findIndex((x) => x.id === id && !x.done) ?? -1;
    if (!s || i < 0) return;
    const [it] = s.items.splice(i, 1);
    it.skipped = true;
    s.items.push(it);
    this.cache();
    if (this.student) api.saveSkip(this.student.id, id);     // through the outbox: a Wi-Fi drop doesn't lose it
  }

  /** A concept lesson gone through: its skill becomes Current (§8.1). Parent reviews record nothing. */
  /** `check`: the lesson's Check and Echo cards (arch §7.8), kept on the server; a theory skill
   *  passes on them. */
  lessonDone(skillId: string, itemId: string | null, seconds: number, check?: { questions: number; points: number },
             skillName?: string): void {
    if (!this.student) return;
    if (itemId) this.completeItem(itemId, null);
    const p = this.progress.get(skillId);
    if (p) {
      p.conceptDone = true;
      if (p.status === "locked" && p.lessonOpen) p.status = "current";
    }
    this.addPractice(seconds, !!itemId);
    // through the outbox (v0.62), ahead of any song played after it: sent once it used to be lost in
    // a Wi-Fi drop, and the next state from the server closed the lesson's skill again
    const was = p?.status;
    const id = api.saveLesson(this.student.id, skillId, { itemId, seconds: Math.round(seconds), ...(check ? { check } : {}) });
    this.lessonsSent.set(id, { studentId: this.student.id, was, name: skillName ?? skillId });
  }

  /** Show these moments over the screen, one after another, with a short chime. */
  celebrate(moments: Celebration[]): void {
    if (!moments.length || this.parentMode) return;
    this.celebrations = [...this.celebrations, ...moments];
    this.chime();
  }

  /** A soft rising arpeggio on the app's piano: the sound of something earned. */
  chime(): void {
    const a = this.audio;
    const notes = [72, 76, 79, 84];
    void a.loadPiano(notes).then(() => {
      if (!a.ctx || a.ctx.state !== "running") return;
      const t = a.ctx.currentTime + 0.05;
      notes.forEach((n, i) => a.piano(n, t + i * 0.09, 1.2 - i * 0.1, 0.32));
    });
  }

  /** Practice time today, shown straight away (the server adds it when the attempt arrives). */
  addPractice(seconds: number, guided: boolean): void {
    if (!this.day) return;
    if (guided) this.day.guidedSec += seconds; else this.day.freeSec += seconds;
    this.cache();
  }

  toggleFavorite(pieceId: string): void {
    const on = !this.favorites.includes(pieceId);
    this.favorites = toggleIn(this.favorites, pieceId, on);
    if (this.student) {
      api.request(`/students/${this.student.id}/favorites/${pieceId}`, on ? "PUT" : "DELETE").catch(() => {});
      this.cache();
    } else {
      write(FAV_KEY, this.favorites);
    }
  }

  // ------------------------------------------------------------------ settings

  /** A choice on the Play screen, remembered for this player (arch §3): vocals and the tempo preset
   *  for this song; the metronome (`click`) for every song (v0.29). */
  setSongPref(pieceId: string, p: { vocalsOff?: boolean; click?: boolean; chords?: boolean; preset?: Preset }): void {
    if (p.vocalsOff !== undefined) this.prefs.vocalsOff = toggleIn(this.prefs.vocalsOff, pieceId, p.vocalsOff);
    if (p.click !== undefined) this.prefs.metronome = p.click;
    if (p.chords !== undefined) this.prefs.chords = p.chords;
    if (p.preset !== undefined) this.prefs.presets = { ...this.prefs.presets, [pieceId]: p.preset };
    if (this.student) {
      this.student.settings = $state.snapshot(this.prefs) as StudentSettings;
      api.request(`/students/${this.student.id}/prefs`, "PATCH", { pieceId, ...p }).catch(() => {});
    } else {
      saveParentSettings($state.snapshot(this.prefs) as StudentSettings);
    }
  }

  /** The lesson screen's Auto-read, remembered for this player for every lesson (v0.34). */
  setAutoRead(on: boolean): void {
    this.prefs.autoRead = on;
    if (this.student) {
      this.student.settings = $state.snapshot(this.prefs) as StudentSettings;
      api.request(`/students/${this.student.id}/prefs`, "PATCH", { autoRead: on }).catch(() => {});
    } else {
      saveParentSettings($state.snapshot(this.prefs) as StudentSettings);
    }
  }

  /** The parent's own playing settings (auto-rewind, rewind bars, backing volume). */
  setParentPrefs(p: Partial<StudentSettings>): void {
    Object.assign(this.prefs, p);
    saveParentSettings($state.snapshot(this.prefs) as StudentSettings);
    this.applyMix();
  }

  /** This device's settings (parent only): kept here and copied to the DeviceProfile. */
  setDevice(p: Partial<DeviceSettings>): void {
    Object.assign(this.device, p);
    const snap = $state.snapshot(this.device) as DeviceSettings;
    saveDevice(snap);
    if (this.parentMode) {
      api.request(`/devices/${api.deviceId}`, "PUT", { profile: { ...snap, fullScreenGapPx: FULL_SCREEN_GAP_PX } })
        .catch((e) => this.parentRefused(e));
    }
  }

  choosePiano(name: string | null): void {
    this.setDevice({ pianoName: name });
    this.midi.select();
  }

  /** Listen to the MIDI piano or the microphone. */
  chooseInput(mode: InputMode): void {
    this.setDevice({ inputMode: mode });
    void this.input.apply();
  }

  setMicVoiceProcessing(on: boolean): void {
    this.setDevice({ micVoiceProcessing: on });
    void this.mic.restart();
  }

  setMicSensitivity(s: 1 | 2 | 3): void {
    this.setDevice({ micSensitivity: s });
    this.mic.select();
  }

  /** The chosen input's latency offset (the tap-along calibration, or the parent's nudges). */
  get latency(): { offsetMs: number; spreadMs: number | null; checkedAt: string | null } {
    const d = this.device;
    return this.micMode
      ? { offsetMs: d.micLatencyOffsetMs, spreadMs: d.micLatencySpreadMs, checkedAt: d.micLatencyCheckedAt }
      : { offsetMs: d.latencyOffsetMs, spreadMs: d.latencySpreadMs, checkedAt: d.latencyCheckedAt };
  }

  setLatency(offsetMs: number, calibrated?: { spreadMs: number; checkedAt: string }): void {
    if (this.micMode) {
      this.setDevice({ micLatencyOffsetMs: offsetMs, ...(calibrated && { micLatencySpreadMs: calibrated.spreadMs, micLatencyCheckedAt: calibrated.checkedAt }) });
    } else {
      this.setDevice({ latencyOffsetMs: offsetMs, ...(calibrated && { latencySpreadMs: calibrated.spreadMs, latencyCheckedAt: calibrated.checkedAt }) });
    }
  }

  applyMix(): void {
    this.audio.mix.backingVolume = this.prefs.backingVolume;
    this.audio.applyMix();
  }

  get needsFullScreen(): boolean {
    return this.isIPad && this.screenGap > FULL_SCREEN_GAP_PX;
  }
}

export const app = new AppState();

export function pianoLabel(status: MidiStatus, name: string | null, mic = false): string {
  if (mic) {
    switch (status) {
      case "connected": return "🎤 Microphone";
      case "starting": return "Starting the microphone…";
      case "unsupported": return "No microphone in this browser";
      case "denied": return "Microphone not allowed";
      case "silent": return "Microphone silent: close other apps using it, or reload";
      default: return "No microphone found";
    }
  }
  switch (status) {
    case "connected": return name ?? "Piano";
    case "starting": return "Looking for the piano…";
    case "unsupported": return "No MIDI in this browser";
    case "denied": return "MIDI not allowed";
    default: return "No piano connected";
  }
}

export const AVATARS = ["🦊", "🐢", "🐼", "🦁", "🐸", "🦉", "🐙", "🦄", "🐝", "🐬", "🐯", "🐨"];

/** A medal as a moment to show. */
export function awardMoment(a: Award): Celebration {
  const group = a.kind === "unit" || a.kind === "level";
  return { headline: group ? groupHeadline(a) : "New medal", title: a.title, detail: group ? "" : a.detail, kind: a.kind, tier: a.tier };
}
