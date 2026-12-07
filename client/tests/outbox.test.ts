// The outbox (arch §2.1, v0.62): attempts, finished lessons and skips reach the piano server in
// order, through a Wi-Fi drop, a storage that won't save, and a relaunch.
import { describe, expect, it } from "vitest";
import { Outbox, fromLegacy, validEntries, type OutboxEntry, type OutboxReply, type OutboxStore } from "../src/lib/outbox";

function memoryStore(initial: OutboxEntry[] = [], full = false) {
  const s = { kept: [...initial], full, saves: 0 };
  const store: OutboxStore = {
    load: () => [...s.kept],
    save: (entries) => { s.saves++; if (s.full) return false; s.kept = [...entries]; return true; },
  };
  return { s, store };
}

const reply = (status: number, data: unknown = {}): OutboxReply =>
  ({ status, ok: status >= 200 && status < 300, json: async () => data, text: async () => JSON.stringify(data) });

const entry = (id: string, kind: OutboxEntry["kind"] = "attempt"): OutboxEntry =>
  ({ id, kind, path: kind === "attempt" ? "/attempts" : `/students/s/${kind}`, body: { id } });

describe("the outbox", () => {
  it("sends what is added, oldest first, and empties", async () => {
    const { s, store } = memoryStore();
    const sent: string[] = [];
    const stored: [string, unknown][] = [];
    const box = new Outbox(store, async (path, body) => { sent.push(`${path}:${(body as { id: string }).id}`); return reply(201, { effects: 1 }); },
      { stored: (e, d) => stored.push([e.id, d]) });
    box.add(entry("a"));
    box.add(entry("l", "lesson"));
    box.add(entry("b"));
    await box.flush();
    expect(sent).toEqual(["/attempts:a", "/students/s/lesson:l", "/attempts:b"]);
    expect(stored.map((x) => x[0])).toEqual(["a", "l", "b"]);
    expect(stored[0][1]).toEqual({ effects: 1 });
    expect(box.pending).toBe(0);
    expect(s.kept).toEqual([]);
    expect(box.online).toBe(true);
  });

  it("keeps everything through a Wi-Fi drop and sends it, in order, when the server is back", async () => {
    const { s, store } = memoryStore();
    let up = false;
    const sent: string[] = [];
    const box = new Outbox(store, async (_p, body) => {
      if (!up) throw new TypeError("offline");
      sent.push((body as { id: string }).id);
      return reply(200);
    });
    box.add(entry("lesson-1", "lesson"));
    box.add(entry("attempt-1"));
    await box.flush();
    expect(box.pending).toBe(2);
    expect(box.online).toBe(false);
    expect(s.kept.map((e) => e.id)).toEqual(["lesson-1", "attempt-1"]);      // saved for a relaunch
    up = true;
    await box.flush();
    expect(sent).toEqual(["lesson-1", "attempt-1"]);                          // the lesson before the song it opened
    expect(box.pending).toBe(0);
  });

  it("waits on a server error or a busy answer, and drops what the server will never take", async () => {
    const { store } = memoryStore();
    const answers: Record<string, number[]> = { a: [503, 429, 201], bad: [422], c: [200] };
    const rejected: [string, number][] = [];
    const box = new Outbox(store, async (_p, body) => reply(answers[(body as { id: string }).id].shift()!),
      { rejected: (e, status) => rejected.push([e.id, status]) });
    box.add(entry("a"));
    box.add(entry("bad"));
    box.add(entry("c"));
    await box.flush();
    expect(box.pending).toBe(3);            // 503: later (the add() calls' own flushes all end here)
    await box.flush();
    expect(box.pending).toBe(3);            // 429: later
    await box.flush();
    expect(box.pending).toBe(0);
    expect(rejected).toEqual([["bad", 422]]);
  });

  it("still sends when the storage won't save, and says the entries are in memory only", async () => {
    const { s, store } = memoryStore([], true);
    const sent: string[] = [];
    const saved: boolean[] = [];
    let up = false;
    let roomAsked = 0;
    const box = new Outbox(store, async (_p, body) => {
      if (!up) throw new TypeError("offline");
      sent.push((body as { id: string }).id);
      return reply(201);
    }, { saved: (ok) => saved.push(ok), makeRoom: () => { roomAsked++; return false; } });
    box.add(entry("a"));
    await box.flush();
    expect(box.unsaved).toBe(true);
    expect(saved).toEqual([false]);
    expect(roomAsked).toBe(1);
    expect(box.pending).toBe(1);            // not lost: before v0.62 it was dropped here without a word
    up = true;
    await box.flush();
    expect(sent).toEqual(["a"]);
    // once there's room again it is saved again, and says so
    s.full = false;
    box.add(entry("b"));
    await box.flush();
    expect(box.unsaved).toBe(false);
    expect(saved).toEqual([false, true]);
  });

  it("makes room when the storage is full, then saves", async () => {
    const { s, store } = memoryStore([], true);
    const box = new Outbox(store, async () => { throw new TypeError("offline"); }, { makeRoom: () => { s.full = false; return true; } });
    box.add(entry("a"));
    await box.flush();
    expect(box.unsaved).toBe(false);
    expect(s.kept.map((e) => e.id)).toEqual(["a"]);
  });

  it("loads what was saved before a relaunch", async () => {
    const { store } = memoryStore([entry("old-1"), entry("old-2", "lesson")]);
    const sent: string[] = [];
    const box = new Outbox(store, async (_p, body) => { sent.push((body as { id: string }).id); return reply(200); });
    expect(box.pending).toBe(2);
    expect(box.has("lesson")).toBe(true);
    await box.flush();
    expect(sent).toEqual(["old-1", "old-2"]);
  });

  it("keeps the newest when it is full, and says what it dropped", async () => {
    const { store } = memoryStore();
    const dropped: string[] = [];
    const box = new Outbox(store, async () => { throw new TypeError("offline"); }, { dropped: (es) => dropped.push(...es.map((e) => e.id)) }, 3);
    for (const id of ["1", "2", "3", "4", "5"]) box.add(entry(id));
    await box.flush();
    expect(box.pending).toBe(3);
    expect(dropped).toEqual(["1", "2"]);
  });

  it("takes in another tab's entries instead of writing over them, and never takes back what it sent", async () => {
    const { s, store } = memoryStore();
    const sent: string[] = [];
    let up = true;
    const box = new Outbox(store, async (_p, body) => {
      if (!up) throw new TypeError("offline");
      sent.push((body as { id: string }).id);
      return reply(200);
    });
    box.add(entry("mine"));
    await box.flush();
    expect(sent).toEqual(["mine"]);
    up = false;
    s.kept = [entry("mine"), entry("theirs")];        // another tab saved: its own, and a stale copy of ours
    box.add(entry("mine-2"));
    await box.flush();
    expect(s.kept.map((e) => e.id).sort()).toEqual(["mine-2", "theirs"]);
    up = true;
    await box.flush();
    expect(sent).toEqual(["mine", "mine-2", "theirs"]);
  });

  it("several flushes at once send each entry once", async () => {
    const { store } = memoryStore();
    const sent: string[] = [];
    const box = new Outbox(store, async (_p, body) => { await new Promise((r) => setTimeout(r, 1)); sent.push((body as { id: string }).id); return reply(200); });
    box.add(entry("a"));
    box.add(entry("b"));
    await Promise.all([box.flush(), box.flush(), box.flush()]);
    expect(sent).toEqual(["a", "b"]);
  });
});

describe("what the storage held", () => {
  it("reads the attempts an older app left (before v0.62) as entries", () => {
    expect(fromLegacy([{ id: "x", pieceId: "p" }, { nope: 1 }, null])).toEqual([{ id: "x", kind: "attempt", path: "/attempts", body: { id: "x", pieceId: "p" } }]);
    expect(fromLegacy("junk")).toEqual([]);
  });

  it("leaves out anything that isn't an entry", () => {
    expect(validEntries([entry("a"), { id: "b" }, 7, { id: "c", kind: "other", path: "/x" }])).toEqual([entry("a")]);
    expect(validEntries(null)).toEqual([]);
  });
});
