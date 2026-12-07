// The outbox (arch §2.1, v0.62): everything a student's device must get to the piano server, in the
// order it happened: finished attempts, finished concept lessons, skipped session items. It is
// held in memory first and saved to the browser's storage when that works, so a Wi-Fi drop, a full
// or blocked storage, or an app relaunch each lose as little as they can:
//   - Wi-Fi drop: entries wait here and are sent, oldest first, when the server answers again;
//   - storage full or blocked: entries stay in memory and are still sent; `unsaved` says they
//     would not survive a relaunch, and the API client logs it;
//   - relaunch: what was saved is loaded again.
// Every entry carries an id the server remembers, so sending one twice changes nothing.
// No DOM here: the storage and the sender are passed in (lib/api.ts), and tests use their own.

export type OutboxKind = "attempt" | "lesson" | "skip";

export interface OutboxEntry {
  id: string;
  kind: OutboxKind;
  path: string;        // under /api, e.g. /attempts
  body: unknown;
}

/** Where the outbox is kept between launches. `save` returns false when it could not be kept. */
export interface OutboxStore {
  load(): OutboxEntry[];
  save(entries: OutboxEntry[]): boolean;
}

export interface OutboxReply { status: number; ok: boolean; json(): Promise<unknown>; text(): Promise<string> }

export interface OutboxHooks {
  /** The server took the entry; `data` is its answer. */
  stored?(entry: OutboxEntry, data: unknown): void;
  /** The server will never take it (a 4xx): it is dropped. */
  rejected?(entry: OutboxEntry, status: number, body: string): void;
  /** Entries were dropped because the outbox was full (the oldest go first). */
  dropped?(entries: OutboxEntry[]): void;
  /** Whether the outbox is saved changed: false means it is in memory only. */
  saved?(ok: boolean): void;
  /** Called before giving up on a save, to make room (returns true if it freed anything). */
  makeRoom?(): boolean;
  changed?(): void;
}

/** Answers that mean "try again later", not "never": the server or the proxy is busy or restarting. */
const RETRY = new Set([408, 425, 429]);

export class Outbox {
  /** Whether the last request reached the server; null until the first one. */
  online: boolean | null = null;
  /** True while the entries are in memory only (the storage is full or blocked). */
  unsaved = false;
  private entries: OutboxEntry[];
  private gone = new Set<string>();      // sent or dropped here: never taken back from the storage
  private flushing: Promise<void> | null = null;

  constructor(private store: OutboxStore, private send: (path: string, body: unknown) => Promise<OutboxReply>,
              private hooks: OutboxHooks = {}, private max = 200) {
    this.entries = store.load();
  }

  get pending(): number {
    return this.entries.length;
  }

  has(kind: OutboxKind): boolean {
    return this.entries.some((e) => e.kind === kind);
  }

  /** Queue an entry and try to send everything now. */
  add(entry: OutboxEntry): void {
    this.entries.push(entry);
    if (this.entries.length > this.max) {
      // the server has been away a very long time: keep the newest
      const out = this.entries.splice(0, this.entries.length - this.max);
      for (const e of out) this.gone.add(e.id);
      this.hooks.dropped?.(out);
    }
    this.persist();
    this.hooks.changed?.();
    void this.flush();
  }

  /** Send what waits, oldest first, until the outbox is empty or the server can't be reached. */
  flush(): Promise<void> {
    this.flushing ??= this.run().finally(() => {
      this.flushing = null;
      this.hooks.changed?.();
    });
    return this.flushing;
  }

  private async run(): Promise<void> {
    while (this.entries.length) {
      const e = this.entries[0];
      let r: OutboxReply;
      try {
        r = await this.send(e.path, e.body);
      } catch {
        this.online = false;
        return;
      }
      this.online = true;
      // 2xx: stored; 5xx and "busy": later; any other 4xx: the server will never take it
      if (r.status >= 500 || RETRY.has(r.status)) return;
      if (r.ok) this.hooks.stored?.(e, await r.json().catch(() => null));
      else this.hooks.rejected?.(e, r.status, (await r.text().catch(() => "")).slice(0, 500));
      this.gone.add(e.id);
      this.entries = this.entries.filter((x) => x.id !== e.id);
      this.persist();
    }
  }

  /** Save the entries; another tab's entries found in the storage are taken in, so neither tab
   *  writes over the other's. When the storage won't take them they stay in memory. */
  private persist(): void {
    const mine = new Set(this.entries.map((e) => e.id));
    for (const e of this.store.load()) {
      if (!mine.has(e.id) && !this.gone.has(e.id)) this.entries.push(e);
    }
    let ok = this.store.save(this.entries);
    if (!ok && this.hooks.makeRoom?.()) ok = this.store.save(this.entries);
    if (ok === this.unsaved) {
      this.unsaved = !ok;
      this.hooks.saved?.(ok);
    }
  }
}

/** What the outbox held before v0.62: bare attempts, each with its `id`. */
export function fromLegacy(attempts: unknown): OutboxEntry[] {
  if (!Array.isArray(attempts)) return [];
  return attempts.filter((a): a is { id: string } => !!a && typeof (a as { id?: unknown }).id === "string")
    .map((a) => ({ id: a.id, kind: "attempt" as const, path: "/attempts", body: a }));
}

/** Entries read back from the storage: anything that isn't one is left out. */
export function validEntries(v: unknown): OutboxEntry[] {
  if (!Array.isArray(v)) return [];
  return v.filter((e): e is OutboxEntry => !!e && typeof e.id === "string" && typeof e.path === "string" &&
    (e.kind === "attempt" || e.kind === "lesson" || e.kind === "skip"));
}
