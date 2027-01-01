// The moving staff: the whole piece in playback order rendered once by VexFlow into one wide SVG
// (arch §3; tested at 60 fps with glides on the iPad A16). Ported from the sync probe.
import {
  Accidental, Articulation, BarNote, Beam, Curve, Dot, Formatter, Fraction, FretHandFinger, GraceNote, GraceNoteGroup, Modifier, Renderer, Stave,
  StaveConnector, StaveNote, StaveTie, Tuplet, Voice, type RenderContext, type Tickable,
} from "vexflow/bravura";
import type { Grace, Notation, Piece, Spelled } from "./types";
import type { Timeline, TimelineNote } from "./timeline";

export interface StaffLayout {
  svg: SVGSVGElement;
  scale: number;
  width: number;
  height: number;
  map: [number, number][];                     // beat -> x in VexFlow units (note-head centres)
  noteEls: (Element | null)[];                  // by timeline note id: its note-head group
  lyrics: { beat: number; end: number; el: SVGTextElement }[];
  problems: string[];
  graces: number;                               // grace notes drawn
  renderMs: number;
  /** A key played wrong, or a right key off time, drawn where it was played (see renderStaff), in
   *  the staff's own units: for the caller to add to this SVG or to a copy of it over the staff. */
  playedNote(pitch: number, beat: number, staff: number, timing?: { written: number }): SVGGElement | null;
}

const DUR: [number, string, number][] = [[6, "w", 1], [4, "w", 0], [3, "h", 1], [2, "h", 0], [1.5, "q", 1], [1, "q", 0],
  [0.75, "8", 1], [0.5, "8", 0], [0.375, "16", 1], [0.25, "16", 0], [0.125, "32", 0]];
const ACC: Record<string, string> = { "-2": "bb", "-1": "b", "0": "", "1": "#", "2": "##" };
const MAJOR = ["Cb", "Gb", "Db", "Ab", "Eb", "Bb", "F", "C", "G", "D", "A", "E", "B", "F#", "C#"];
const SVG_NS = "http://www.w3.org/2000/svg";
const TOP = 70;
const GAP = 175;
export const LYRIC_FILL = "#2a2a2e";
const LETTER_FILL = "#1d5fa8";       // letter names under pre-staff note heads (finger numbers are black)

function durPieces(d: number): [number, string, number][] {
  const out: [number, string, number][] = [];
  let guard = 0;
  while (d > 1e-6 && guard++ < 12) {
    const p = DUR.find((e) => e[0] <= d + 1e-6) ?? DUR[DUR.length - 1];
    out.push(p);
    d -= p[0];
  }
  return out;
}

const vexKey = (n: { spelled: Spelled }) => n.spelled.step.toLowerCase() + ACC[String(n.spelled.alter)] + "/" + n.spelled.octave;
const keySpec = (fifths: number) => MAJOR[fifths + 7];

/** The alteration a key signature gives a step (F -> 1 in G major). */
function keyAlter(fifths: number, step: string): number {
  const sharps = "FCGDAEB", flats = "BEADGCF";
  if (fifths > 0) return sharps.indexOf(step) < fifths && sharps.includes(step) ? 1 : 0;
  if (fifths < 0) return flats.indexOf(step) < -fifths && flats.includes(step) ? -1 : 0;
  return 0;
}

/** A length that only a triplet can write (a third of a beat and its multiples). */
const isTriplet = (len: number) => Math.abs(len * 3 - Math.round(len * 3)) < 1e-6 && Math.abs(len * 32 - Math.round(len * 32)) > 1e-6;

type Clef = "treble" | "bass";

function centerX(n: StaveNote): number {
  try { return (n.getNoteHeadBeginX() + n.getNoteHeadEndX()) / 2; } catch { return n.getAbsoluteX() + 6; }
}

/** Before the first note (the count-in bar) the staff moves no faster than this, so a first bar
 *  packed with short notes can't push bar 1 off the screen while the Play screen waits. */
const LEAD_IN_SLOPE = 90;

export function xAt(map: [number, number][], beat: number): number {
  let lo = 0;
  let hi = map.length - 1;
  if (beat <= map[0][0]) return map[0][1] + (beat - map[0][0]) * Math.min(slope(map, 0), LEAD_IN_SLOPE);
  if (beat >= map[hi][0]) return map[hi][1];
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (map[mid][0] <= beat) lo = mid; else hi = mid;
  }
  const a = map[lo];
  const b = map[hi];
  return a[1] + (b[1] - a[1]) * (beat - a[0]) / (b[0] - a[0]);
}

/** The beat at staff position `x` (VexFlow units): xAt the other way round, for dragging the staff. */
export function beatAt(map: [number, number][], x: number): number {
  let lo = 0;
  let hi = map.length - 1;
  if (x <= map[0][1]) return map[0][0] + (x - map[0][1]) / Math.min(slope(map, 0), LEAD_IN_SLOPE);
  if (x >= map[hi][1]) return map[hi][0];
  while (hi - lo > 1) {
    const mid = (lo + hi) >> 1;
    if (map[mid][1] <= x) lo = mid; else hi = mid;
  }
  const a = map[lo];
  const b = map[hi];
  return a[0] + (b[0] - a[0]) * (x - a[1]) / (b[1] - a[1]);
}

function slope(map: [number, number][], i: number): number {
  return map.length > i + 1 ? (map[i + 1][1] - map[i][1]) / Math.max(map[i + 1][0] - map[i][0], 1e-6) : 40;
}

/** A full bar's length in quarter-note beats: "6/8" is 3. */
const beatsIn = (timeSig: string) => { const [n, d] = timeSig.split("/").map(Number); return n * 4 / d; };

/** Where a rest is drawn: a whole rest hangs from the fourth line, a line above the others, which
 *  are centred on the third (v0.63). A staff's second voice has its rests lower down. */
function restKey(clef: Clef, duration: string, lower = false): string {
  const whole = duration === "w";
  if (clef === "bass") return lower ? (whole ? "a/2" : "f/2") : whole ? "f/3" : "d/3";
  return lower ? (whole ? "g/4" : "e/4") : whole ? "d/5" : "b/4";
}

interface MeasureDraw {
  e: Timeline["entries"][number];
  perStaff: { voice: Voice; beams: Beam[]; tuplets: Tuplet[] }[][];
  fmt: Formatter;
  clefs: Clef[];
  clefChange: boolean[];
  fifths: number;                               // the key signature in force
  all: Voice[];
  width: number;
  first: boolean;
  change: boolean;
}

/** The helpers drawn on the staff: finger numbers above (right hand) or below (left hand) the heads,
 *  and letter names under them; `blackKeys` names the black keys too (C♯, B♭). `writtenFingers`
 *  (v0.58, Level 1 and up by default): only the finger numbers the song's file writes, such as a
 *  hand's first finger in a new position, not the generated ones on every note. */
export interface Helpers { fingers: boolean; letters: boolean; blackKeys?: boolean; writtenFingers?: boolean }

/** A song's helpers (v0.29): the parent's choice for the song (Song and settings, for every child),
 *  or by default finger numbers in Level 0 songs and drills (from Level 1, v0.58, only the ones the
 *  song's file writes), and letter names where the song's file
 *  asks for them (the pre-staff songs, Level 0 Units 1 to 3). By default black keys have no letter
 *  (the early units teach them by their groups, and their names come with sharps and flats); when
 *  the parent switches letter names on for a song, its black keys are named too, so the switch
 *  always shows something, even on a song played only on black keys. Such a song starts with letter
 *  names off, since by default it would have none to show. */
export function helpersFor(p: Piece): Helpers {
  const whiteKeys = p.notation.notes.some((n) => !n.spelled.alter);
  const levelZero = !p.level || p.level === "Level 0";
  return {
    fingers: p.display?.fingers ?? levelZero,
    writtenFingers: p.display?.fingers == null && !levelZero,      // null: the parent made no choice
    letters: p.display?.letters ?? (!!p.notation.header.letters && whiteKeys),
    blackKeys: p.display?.letters === true,
  };
}

const ACC_TEXT: Record<string, string> = { "-2": "𝄫", "-1": "♭", "1": "♯", "2": "𝄪" };

export function renderStaff(host: HTMLElement, tl: Timeline, nota: Notation, boxHeight: number,
                            show: Helpers = { fingers: true, letters: !!nota.header.letters }): StaffLayout {
  const h = nota.header;
  const staves = h.staves;
  const grand = staves.length > 1;
  const H = grand ? 400 : 250;
  const ts = h.timeSig;
  const key = keySpec(h.keySig);
  const t0 = performance.now();
  const problems: string[] = [];
  const byEntry: number[][] = tl.entries.map(() => []);
  tl.notes.forEach((x) => byEntry[x.entry].push(x.id));
  const tickInfo: { vf: StaveNote; beat: number }[] = [];
  const splitTies: { a: StaveNote; b: StaveNote; idx: number[] }[] = [];
  const vfFirst: (StaveNote | null)[] = tl.notes.map(() => null);
  const vfLast: (StaveNote | null)[] = tl.notes.map(() => null);
  const keyIdx: number[] = tl.notes.map(() => 0);
  const measures: MeasureDraw[] = [];
  // the clef of each staff in each written bar (clef changes carry on until the next)
  const clefAt: Clef[][] = [];
  let cur: Clef[] = [...staves];
  for (const m of nota.measures) {
    if (m.clefs) { cur = [...cur]; for (const [st, c] of Object.entries(m.clefs)) cur[Number(st)] = c; }
    clefAt.push(cur);
  }
  const graceAt = new Map<string, Grace[]>();
  for (const g of nota.graces ?? []) {
    const k = `${g.staff}/${g.voice}/${Number(g.start).toFixed(4)}`;
    graceAt.set(k, [...(graceAt.get(k) ?? []), g]);
  }
  let drawnClefs: Clef[] = [...staves];
  let fifths = h.keySig;
  let barBeats = beatsIn(ts);                   // a full bar's length in the time signature in force
  let graceCount = 0;

  // pass 1: notes, voices and widths
  tl.entries.forEach((e, k) => {
    const entryNotes = byEntry[k].map((i) => tl.notes[i]);
    const clefs = clefAt[e.measure] ?? [...staves];
    const clefChange = clefs.map((c, i) => k > 0 && c !== drawnClefs[i]);
    drawnClefs = clefs;
    if (e.m.keySig !== undefined) fifths = e.m.keySig;
    if (e.m.timeSig !== undefined) barBeats = beatsIn(e.m.timeSig);
    const perStaff = staves.map((_, s) => {
      const clef = clefs[s];
      const voices = new Map<number, TimelineNote[]>();
      for (const x of entryNotes) {
        if (x.staff !== s) continue;
        if (!voices.has(x.voice)) voices.set(x.voice, []);
        voices.get(x.voice)!.push(x);
      }
      let voiceNums = [...voices.keys()].sort((a, b) => a - b);
      if (!voiceNums.length) { voiceNums = [1]; voices.set(1, []); }
      const multi = voiceNums.length > 1;
      return voiceNums.map((v, vi) => {
        const groups = new Map<string, TimelineNote[]>();
        const starts: number[] = [];
        for (const x of voices.get(v)!) {
          const g = x.beat.toFixed(4);
          if (!groups.has(g)) { groups.set(g, []); starts.push(x.beat); }
          groups.get(g)!.push(x);
        }
        starts.sort((a, b) => a - b);
        const tick: StaveNote[] = [];
        let cursor = e.start;
        const end = e.start + e.duration;
        const dir = multi ? (vi === 0 ? 1 : -1) : 0;
        // tuplets: consecutive tuplet notes grouped until they fill their span (3 eighths in a beat)
        const tuplets: Tuplet[] = [];
        let run: { notes: StaveNote[]; acc: number; base: number; tup: [number, number] } | null = null;
        const flush = () => {
          if (run) tuplets.push(new Tuplet(run.notes, { num_notes: run.tup[0], notes_occupied: run.tup[1] }));
          run = null;
        };
        const inTuplet = (n: StaveNote, actual: number, written: number, tup: [number, number]) => {
          run ??= { notes: [], acc: 0, base: written, tup };
          run.notes.push(n);
          run.acc += actual;
          run.base = Math.min(run.base, written);
          if (run.acc >= run.base * run.tup[1] - 1e-6) flush();
        };
        const rest = (len: number) => {
          // a whole bar of silence is a whole rest in any time signature (v0.63), not a dotted half in 3/4
          if (Math.abs(len - e.duration) < 1e-6 && Math.abs(len - barBeats) < 1e-6) {
            const r = new StaveNote({ keys: [restKey(clef, "w", vi > 0)], duration: "wr", clef, duration_override: new Fraction(Math.round(len * 4096), 1) });
            tick.push(r);
            tickInfo.push({ vf: r, beat: cursor });
            cursor += len;
            return;
          }
          const tup: [number, number] | null = isTriplet(len) ? [3, 2] : null;
          const f = tup ? 2 / 3 : 1;
          for (const p of durPieces(len / f)) {
            const r = new StaveNote({ keys: [restKey(clef, p[1], vi > 0)], duration: p[1] + "r", dots: p[2], clef });
            if (p[2]) Dot.buildAndAttach([r], { all: true });
            tick.push(r);
            tickInfo.push({ vf: r, beat: cursor });
            cursor += p[0] * f;
            if (tup) inTuplet(r, p[0] * f, p[0], tup); else flush();
          }
        };
        starts.forEach((s0, gi) => {
          if (s0 > cursor + 1e-6) rest(s0 - cursor);
          if (s0 < cursor - 1e-6) { problems.push(`m${e.m.number} ${clef} voice ${v}: overlapping notes`); return; }
          const g = groups.get(s0.toFixed(4))!;
          const next = gi + 1 < starts.length ? starts[gi + 1] : end;
          const len = Math.min(Math.min(...g.map((x) => x.duration)), next - s0, end - s0);
          const keys = g.slice().sort((a, b) => a.pitch - b.pitch);
          const tup = keys[0].tuplet ?? (isTriplet(len) ? [3, 2] as [number, number] : null);
          const f = tup ? tup[1] / tup[0] : 1;
          let prev: StaveNote | null = null;
          durPieces(len / f).forEach((p, pi) => {
            const opts: ConstructorParameters<typeof StaveNote>[0] = {
              keys: keys.map(vexKey), duration: p[1], dots: p[2], clef,
            };
            if (dir) opts.stem_direction = dir; else opts.auto_stem = true;
            const n = new StaveNote(opts);
            if (p[2]) Dot.buildAndAttach([n], { all: true });
            if (pi === 0) {
              const gs = graceAt.get(`${s}/${v}/${keys[0].start.toFixed(4)}`);
              if (gs) {
                const gn = gs.sort((a, b) => a.order - b.order).map((x) => {
                  const q = new GraceNote({ keys: [vexKey(x)], duration: "8", slash: x.slash, clef });
                  if (x.spelled.alter !== keyAlter(h.keySig, x.spelled.step)) q.addModifier(new Accidental(ACC[String(x.spelled.alter)] || "n"), 0);
                  return q;
                });
                graceCount += gn.length;
                const group = new GraceNoteGroup(gn, true);
                if (gn.length > 1) group.beamNotes();
                n.addModifier(group, 0);
              }
              if (keys.some((x) => x.fermata)) n.addModifier(new Articulation("a@a").setPosition(dir < 0 ? 4 : 3), 0);
              // staccato dots and accents (v0.58) on the note-head side, away from the stem
              const headSide = n.getStemDirection() > 0 ? Modifier.Position.BELOW : Modifier.Position.ABOVE;
              if (keys.some((x) => x.staccato)) n.addModifier(new Articulation("a.").setPosition(headSide), 0);
              if (keys.some((x) => x.accent)) n.addModifier(new Articulation("a>").setPosition(headSide), 0);
              keys.forEach((x, ki) => {
                if (x.finger && (show.fingers || (show.writtenFingers && x.fingerWritten))) {
                  const f = new FretHandFinger(String(x.finger));
                  f.setPosition(x.hand === "L" ? Modifier.Position.BELOW : Modifier.Position.ABOVE);
                  n.addModifier(f, ki);
                }
                vfFirst[x.id] = n;
                keyIdx[x.id] = ki;
              });
            }
            tick.push(n);
            tickInfo.push({ vf: n, beat: cursor });
            if (prev) splitTies.push({ a: prev, b: n, idx: keys.map((_, i) => i) });
            prev = n;
            cursor += p[0] * f;
            if (tup) inTuplet(n, p[0] * f, p[0], tup); else flush();
          });
          for (const x of keys) vfLast[x.id] = prev;
        });
        if (cursor < end - 1e-6 && (vi === 0 || starts.length)) rest(end - cursor);
        flush();
        const voice = new Voice({ num_beats: Math.max(1, Math.round(e.duration * 8)), beat_value: 32 }).setMode(Voice.Mode.SOFT);
        voice.addTickables(tick as Tickable[]);
        let beams: Beam[] = [];
        try {
          const notes = tick.filter((t) => !t.isRest());
          beams = Beam.generateBeams(notes, dir
            ? { groups: Beam.getDefaultBeamGroups(ts), stem_direction: dir, maintain_stem_directions: true }
            : { groups: Beam.getDefaultBeamGroups(ts) });
        } catch (err) { problems.push(`m${e.m.number} beams: ${(err as Error).message}`); }
        return { voice, beams, tuplets };
      });
    });
    const all = perStaff.flatMap((vs) => vs.map((v) => v.voice));
    try { Accidental.applyAccidentals(all, key); } catch (err) { problems.push(`m${e.m.number} accidentals: ${(err as Error).message}`); }
    const fmt = new Formatter();
    for (const vs of perStaff) fmt.joinVoices(vs.map((v) => v.voice));
    let minW = 60;
    try { minW = fmt.preCalculateMinTotalWidth(all); } catch (err) { problems.push(`m${e.m.number} width: ${(err as Error).message}`); }
    let lyricW = 0;
    for (const x of entryNotes) {
      if (!x.isMelody) continue;
      const tail = x.lyric && (x.lyric.syllabic === "begin" || x.lyric.syllabic === "middle") ? 2 : 0;
      lyricW += Math.max(30, (x.lyric ? x.lyric.text.length + tail : 0) * 9 + 16);
    }
    const first = k === 0;
    const change = !first && (e.m.keySig !== undefined || e.m.timeSig !== undefined);
    const extra = (first ? (grand ? 95 : 85) + Math.abs(h.keySig) * 10 : (change ? 50 : 0)) + (clefChange.some(Boolean) ? 40 : 0);
    const width = Math.max(minW * 1.35 + 40, lyricW + 20, 100) + extra;
    measures.push({ e, perStaff, fmt, all, width, first, change, clefs, clefChange, fifths });
  });

  // pass 2: draw
  const PAD = 30;
  const total = PAD * 2 + measures.reduce((a, m) => a + m.width, 0);
  const scale = Math.min(boxHeight / H, 1.5);
  host.innerHTML = "";
  const renderer = new Renderer(host as HTMLDivElement, Renderer.Backends.SVG);
  renderer.resize(Math.ceil(total * scale), Math.ceil(H * scale));
  const ctx: RenderContext = renderer.getContext();
  ctx.scale(scale, scale);
  let x = PAD;
  let topLines: number[] = [];                  // each staff's top line (y)
  let lastVerse: number | null = null;
  const verses = new Set(tl.entries.map((e) => e.verse)).size;
  for (const m of measures) {
    const treble = new Stave(x, TOP, m.width);
    const bass = grand ? new Stave(x, TOP + GAP, m.width) : null;
    const st = bass ? [treble, bass] : [treble];
    if (m.first) topLines = st.map((s) => s.getYForLine(0));
    st.forEach((s, i) => {
      if (m.first) s.addClef(m.clefs[i]).addKeySignature(key).addTimeSignature(ts);
      else if (m.clefChange[i]) s.addClef(m.clefs[i]);
      if (!m.first && m.change) {
        if (m.e.m.keySig !== undefined) s.addKeySignature(keySpec(m.e.m.keySig));
        if (m.e.m.timeSig !== undefined) s.addTimeSignature(m.e.m.timeSig);
      }
      s.setContext(ctx).draw();
    });
    if (bass) {
      if (m.first) {
        new StaveConnector(treble, bass).setType(StaveConnector.type.BRACE).setContext(ctx).draw();
        new StaveConnector(treble, bass).setType(StaveConnector.type.SINGLE_LEFT).setContext(ctx).draw();
      }
      new StaveConnector(treble, bass).setType(StaveConnector.type.SINGLE_RIGHT).setContext(ctx).draw();
    }
    if (verses > 1 && m.e.verse !== lastVerse) {
      ctx.save();
      ctx.setFont("Arial", 12, "bold");
      ctx.fillText("verse " + m.e.verse, x + 4, TOP - 44);
      ctx.restore();
      lastVerse = m.e.verse;
    }
    try {
      m.perStaff.forEach((vs, i) => vs.forEach((v) => v.voice.setStave(st[i])));
      m.fmt.format(m.all, m.width - (treble.getNoteStartX() - x) - 14);
      m.perStaff.forEach((vs, i) => vs.forEach((v) => {
        v.voice.draw(ctx, st[i]);
        v.beams.forEach((b) => b.setContext(ctx).draw());
        v.tuplets.forEach((t) => t.setContext(ctx).draw());
      }));
    } catch (err) { problems.push(`m${m.e.m.number} draw: ${(err as Error).message}`); }
    x += m.width;
  }
  // ties: split pieces, then written ties to the next note of the same pitch, staff and voice
  for (const t of splitTies) {
    try { new StaveTie({ first_note: t.a, last_note: t.b, first_indices: t.idx, last_indices: t.idx }).setContext(ctx).draw(); }
    catch (err) { problems.push(`tie: ${(err as Error).message}`); }
  }
  const prevOf = new Map<string, TimelineNote>();
  for (const n of tl.notes) {
    if (!vfFirst[n.id]) continue;
    const k = `${n.staff}/${n.voice}/${n.pitch}`;
    const prev = prevOf.get(k);
    if (prev && prev.tieToNext && Math.abs(prev.beat + prev.duration - n.beat) < 1e-6) {
      try {
        new StaveTie({ first_note: vfLast[prev.id]!, last_note: vfFirst[n.id]!, first_indices: [keyIdx[prev.id]], last_indices: [keyIdx[n.id]] })
          .setContext(ctx).draw();
      } catch (err) { problems.push(`tie: ${(err as Error).message}`); }
    }
    prevOf.set(k, n);
  }
  // slurs (v0.58): from each time the first note is played to the next time its last note is
  for (const sl of nota.slurs ?? []) {
    for (const a of tl.notes) {
      if (a.index !== sl.from || a.tieContinuation || !vfFirst[a.id]) continue;
      const b = tl.notes.find((y) => y.index === sl.to && y.beat > a.beat + 1e-6 && vfLast[y.id]);
      if (!b) continue;
      try {
        new Curve(vfFirst[a.id]!, vfLast[b.id]!, { cps: [{ x: 0, y: 12 }, { x: 0, y: 12 }] }).setContext(ctx).draw();
      } catch (err) { problems.push(`slur: ${(err as Error).message}`); }
    }
  }

  // beat -> x through the note-head centres
  const pts: [number, number][] = [];
  for (const t of tickInfo) { try { pts.push([t.beat, centerX(t.vf)]); } catch { /* not drawn */ } }
  pts.sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const map: [number, number][] = [];
  for (const p of pts) {
    const last = map[map.length - 1];
    if (last && (Math.abs(last[0] - p[0]) < 1e-6 || p[1] <= last[1])) continue;
    map.push(p);
  }
  map.push([tl.length, x - 6]);

  const svg = host.querySelector("svg") as SVGSVGElement;
  const addText = (txt: string, tx: number, ty: number, size: number, weight?: string, fill = LYRIC_FILL) => {
    const el = document.createElementNS(SVG_NS, "text");
    el.setAttribute("x", String(tx));
    el.setAttribute("y", String(ty));
    el.setAttribute("font-size", String(size));
    el.setAttribute("font-family", "-apple-system, 'Segoe UI', Roboto, sans-serif");
    el.setAttribute("text-anchor", "middle");
    if (weight) el.setAttribute("font-weight", weight);
    el.setAttribute("fill", fill);
    el.textContent = txt;
    svg.appendChild(el);
    return el;
  };
  // lyrics under the upper staff, each syllable its own element so it can light up
  const lyricY = TOP + 150;
  const lyrics: StaffLayout["lyrics"] = [];
  for (const n of tl.melody) {
    const vf = vfFirst[n.id];
    if (!n.lyric || !vf) continue;
    let tx: number;
    try { tx = centerX(vf); } catch { continue; }
    const txt = n.lyric.text + (n.lyric.syllabic === "begin" || n.lyric.syllabic === "middle" ? " -" : "");
    lyrics.push({ beat: n.beat, end: n.beat + n.duration, el: addText(txt, tx, lyricY, 15) });
  }
  for (const c of nota.chordSymbols ?? []) {
    for (const e of tl.entries) {
      if (c.beat >= e.m.start - 1e-6 && c.beat < e.m.start + e.m.duration - 1e-6) {
        // class "chord": the Play screen hides them while the student has Chords off (v0.35)
        addText(c.symbol, xAt(map, e.start + c.beat - e.m.start), TOP - 22, 13, "bold", "#6b5a2e").classList.add("chord");
      }
    }
  }
  // dynamic marks (f, mf, p...) under the upper staff at the note they start from, in the bold
  // italic of printed music; between the lyrics and the bass staff on a grand staff
  for (const d of nota.dynamics ?? []) {
    for (const e of tl.entries) {
      if (d.beat >= e.m.start - 1e-6 && d.beat < e.m.start + e.m.duration - 1e-6) {
        const t = addText(d.mark, xAt(map, e.start + d.beat - e.m.start) - 8, grand ? TOP + 182 : TOP + 120, 22, "bold");
        t.setAttribute("font-family", "'Times New Roman', Georgia, serif");
        t.setAttribute("font-style", "italic");
        t.classList.add("dynamic");
      }
    }
  }
  // words above the upper staff (v0.58): expression (rit., grow louder) in italics, and a tempo word,
  // which has a capital (Allegro), upright, as in printed music (v0.63)
  for (const mk of nota.marks ?? []) {
    for (const e of tl.entries) {
      if (mk.beat >= e.m.start - 1e-6 && mk.beat < e.m.start + e.m.duration - 1e-6) {
        const t = addText(mk.text, xAt(map, e.start + mk.beat - e.m.start), TOP - 40, 15, "bold");
        if (!/^[A-Z]/.test(mk.text)) t.setAttribute("font-style", "italic");
        t.setAttribute("text-anchor", "start");
        t.classList.add("mark");
      }
    }
  }
  // the damper pedal (v0.58): "Ped." where it goes down, a line while it's held, a tick up where
  // it comes up, under the lowest staff, each time the bars are played
  const pedY = grand ? TOP + GAP + 120 : TOP + 168;   // under the lyrics on one staff
  for (const pd of nota.pedal ?? []) {
    for (const e of tl.entries) {
      const from = Math.max(pd.start, e.m.start), to = Math.min(pd.end, e.m.start + e.m.duration);
      if (to <= from + 1e-6) continue;
      const x1 = xAt(map, e.start + from - e.m.start), x2 = xAt(map, e.start + to - e.m.start);
      const down = Math.abs(from - pd.start) < 1e-6, up = Math.abs(to - pd.end) < 1e-6;
      const line = document.createElementNS(SVG_NS, "path");
      const startX = down ? x1 + 34 : x1, endX = up ? x2 - 8 : x2;
      line.setAttribute("d", `M${startX},${pedY - 4} L${endX},${pedY - 4}` + (up ? ` L${endX},${pedY - 16}` : ""));
      line.setAttribute("stroke", LYRIC_FILL);
      line.setAttribute("stroke-width", "1.5");
      line.setAttribute("fill", "none");
      line.classList.add("pedal");
      svg.appendChild(line);
      if (down) {
        const t = addText("Ped.", x1 + 14, pedY, 15, "bold");
        t.setAttribute("font-family", "'Times New Roman', Georgia, serif");
        t.setAttribute("font-style", "italic");
        t.classList.add("pedal");
      }
    }
  }
  const noteEls = tl.notes.map((n) => {
    const vf = vfFirst[n.id];
    if (!vf) return null;
    return vf.noteHeads[keyIdx[n.id]]?.getSVGElement() ?? null;
  });
  // letter names (a pre-staff piece, or the parent's choice): each white key's letter name just under its note head, so the heads look the
  // same with or without it and a half note still reads as a half note. The right hand's finger
  // number is above the head; the left hand's is below it, so there the letter goes under the
  // finger number. Two notes at once in one hand stack their letters under the lower head, high to
  // low like the heads. Black keys are named (C♯) only when the parent switched letter names on for the song.
  if (show.letters) {
    const under = new Map<StaveNote, Map<string, TimelineNote[]>>();
    for (const n of tl.notes) {
      const vf = vfFirst[n.id];
      if (!vf || n.tieContinuation || (n.spelled.alter && !show.blackKeys)) continue;
      const byHand = under.get(vf) ?? new Map<string, TimelineNote[]>();
      byHand.set(n.hand, [...(byHand.get(n.hand) ?? []), n]);
      under.set(vf, byHand);
    }
    for (const [vf, byHand] of under) {
      for (const [hand, ns] of byHand) {
        try {
          ns.sort((a, b) => b.pitch - a.pitch);
          const lowest = Math.max(...ns.map((n) => vf.getYs()[keyIdx[n.id]]));
          const base = lowest + (hand === "L" && show.fingers && ns.some((n) => n.finger) ? 29 : 18);
          // a stem down the head's left side: clear of it (a named black key is wider)
          const dx = vf.getStemDirection() < 0 ? (ns.some((n) => n.spelled.alter) ? 8 : 4) : 0;
          ns.forEach((n, i) => {
            const el = addText(n.spelled.step.toUpperCase() + (ACC_TEXT[String(n.spelled.alter)] ?? ""), centerX(vf) + dx, base + i * 13, 13, "bold", LETTER_FILL);
            el.setAttribute("pointer-events", "none");
            el.classList.add("note-letter");
          });
        } catch { /* not laid out */ }
      }
    }
  }
  // a key as played (the Play screen): a note head at the beat it was played, on the staff's clef
  // there, with its ledger lines, drawn over the notes, so the student sees how far off it was. A
  // wrong key (class pm-wrong) gets the accidental the key signature needs (sharps, or flats in a
  // flat key). A right key off time (`timing`, class pm-timing) has a line back to its written note,
  // showing early or late and by how much.
  const playedNote = (pitch: number, beat: number, staff: number, timing?: { written: number }): SVGGElement | null => {
    const m = measures.find((q) => beat < q.e.start + q.e.duration - 1e-6) ?? measures[measures.length - 1];
    const top = topLines[staff];
    if (!m || top === undefined) return null;
    const pc = ((pitch % 12) + 12) % 12;
    const flat = m.fifths < 0;
    const step = (flat ? [0, 1, 1, 2, 2, 3, 4, 4, 5, 5, 6, 6] : [0, 0, 1, 1, 2, 3, 3, 4, 4, 5, 5, 6])[pc];
    const alter = [1, 3, 6, 8, 10].includes(pc) ? (flat ? -1 : 1) : 0;
    const d = (Math.floor(pitch / 12) - 1) * 7 + step;                // diatonic steps from C-1
    const topD = m.clefs[staff] === "bass" ? 3 * 7 + 5 : 5 * 7 + 3;  // A3 or F5 on the top line
    const y = (k: number) => top + (topD - k) * 5;
    const nx = xAt(map, beat);
    const g = document.createElementNS(SVG_NS, "g");
    g.classList.add(timing ? "pm-timing" : "pm-wrong");
    const add = (tag: string, attrs: Record<string, string | number>) => {
      const el = document.createElementNS(SVG_NS, tag);
      for (const [k, v] of Object.entries(attrs)) el.setAttribute(k, String(v));
      g.appendChild(el);
      return el;
    };
    for (let k = topD + 2; k <= d; k += 2) add("line", { x1: nx - 11, x2: nx + 11, y1: y(k), y2: y(k) });
    for (let k = topD - 10; k >= d; k -= 2) add("line", { x1: nx - 11, x2: nx + 11, y1: y(k), y2: y(k) });
    if (timing) add("line", { x1: xAt(map, timing.written), x2: nx, y1: y(d), y2: y(d), class: "pm-offset" });
    add("ellipse", { cx: nx, cy: y(d), rx: 6.8, ry: 5, transform: `rotate(-20 ${nx} ${y(d)})` });
    if (!timing && alter !== keyAlter(m.fifths, "CDEFGAB"[step])) {
      add("text", { x: nx - 11, y: y(d) + 6, "font-size": 18, "text-anchor": "end" }).textContent = alter ? ACC_TEXT[String(alter)] : "♮";
    }
    return g;
  };
  return {
    svg, scale, map, noteEls, lyrics, problems, graces: graceCount,
    width: Math.round(total * scale), height: Math.round(H * scale),
    renderMs: performance.now() - t0, playedNote,
  };
}


/** One step of a lesson card: a note, a chord, or (no pitches) a rest. On Show and Try cards (v0.63):
 *  `holds` gives each pitch its own length when they differ (one hand holding while the other goes
 *  on), `tie` joins it to the next note, and `bar` puts a bar line before it. */
export interface MiniNote { pitches: number[]; spelled: Spelled[]; beats: number; holds?: number[]; tie?: boolean; bar?: boolean }

/** The marks on a lesson card's staff (v0.63), drawn as the songs draw them. Numbers are places in
 *  the card's notes, from 0. */
export interface MiniMarks {
  time?: string;                                // the time signature, "3/4"
  slurs?: [number, number][];
  staccato?: number[];
  accent?: number[];
  fermata?: number[];
  dynamic?: [number, string][];                 // under the note it starts from: f, mp
  tempo?: string;                               // a tempo word above the start: Allegro
  words?: [number, string][];                   // words of expression above a note: rit.
  pedal?: boolean;                              // held down for the whole card
  fingers?: boolean;                            // the card's finger numbers, at the note heads
  letters?: boolean;                            // letter names under the heads, as in the pre-staff songs
  labels?: string[];                            // a word under each note: I, V7
}

const MINI_DUR: Record<number, [string, number]> = { 0.5: ["8", 0], 1: ["q", 0], 1.5: ["q", 1], 2: ["h", 0], 3: ["h", 1], 4: ["w", 0] };

/** A small staff for a concept lesson's Show and Try cards: the notes in order, on the treble, bass
 *  or grand staff (there, pitches below middle C go on the bass staff), with the marks the lesson
 *  teaches. Returns each note's note-head group, to light up in turn. */
export function renderMini(host: HTMLElement, notes: MiniNote[], clef: "treble" | "bass" | "grand", marks: MiniMarks = {},
                           fingers?: (number | number[] | null)[] | null, hand: "R" | "L" | "RL" = "R"): Element[][] {
  host.innerHTML = "";
  const grand = clef === "grand";
  const before = marks.time ? 130 : 100;        // the clef, and the time signature
  const width = Math.max(260, before - 10 + notes.length * 62 + notes.filter((n) => n.bar).length * 20);
  const renderer = new Renderer(host as HTMLDivElement, Renderer.Backends.SVG);
  renderer.resize(width, grand ? 250 : 150);
  const ctx = renderer.getContext();
  const staves = grand ? [new Stave(10, 10, width - 20), new Stave(10, 120, width - 20)] : [new Stave(10, 20, width - 20)];
  const clefs: ("treble" | "bass")[] = grand ? ["treble", "bass"] : [clef];
  staves.forEach((st, i) => {
    st.addClef(clefs[i]);
    if (marks.time) st.addTimeSignature(marks.time);
    st.setContext(ctx).draw();
  });
  if (grand) {
    for (const t of [StaveConnector.type.BRACE, StaveConnector.type.SINGLE_LEFT, StaveConnector.type.SINGLE_RIGHT]) {
      new StaveConnector(staves[0], staves[1]).setType(t).setContext(ctx).draw();
    }
  }
  const staffOf = (p: number) => (grand && p < 60 ? 1 : 0);
  const starts: number[] = [];
  notes.reduce((t, n) => { starts.push(t); return t + n.beats; }, 0);
  const voices = staves.map((_, si) => {
    const ticks: Tickable[] = [];
    const at: (StaveNote | null)[] = [];        // each step's note on this staff
    const heads: number[][] = [];               // its pitches there, as places in the step's pitches
    const silent = !notes.some((n) => n.pitches.some((p) => staffOf(p) === si));
    let until = 0;                              // this staff is taken up to here by a held note
    notes.forEach((n, i) => {
      if (n.bar) ticks.push(new BarNote());
      const mine = n.pitches.map((_p, k) => k).filter((k) => staffOf(n.pitches[k]) === si);
      heads.push(mine);
      at.push(null);
      if ((!mine.length && starts[i] < until - 1e-6) || (silent && si > 0)) return;
      const beats = mine.length ? n.holds?.[mine[0]] ?? n.beats : n.beats;
      const [d, dots] = MINI_DUR[beats] ?? ["q", 0];
      const vn = mine.length
        ? new StaveNote({ keys: mine.map((k) => vexKey({ spelled: n.spelled[k] })), duration: d, dots, clef: clefs[si], auto_stem: true })
        : new StaveNote({ keys: [restKey(clefs[si], d)], duration: d + "r", dots, clef: clefs[si] });
      if (dots) Dot.buildAndAttach([vn], { all: true });
      const headSide = vn.getStemDirection() > 0 ? Modifier.Position.BELOW : Modifier.Position.ABOVE;
      if (mine.length) {
        if (marks.fermata?.includes(i)) vn.addModifier(new Articulation("a@a").setPosition(Modifier.Position.ABOVE), 0);
        if (marks.staccato?.includes(i)) vn.addModifier(new Articulation("a.").setPosition(headSide), 0);
        if (marks.accent?.includes(i)) vn.addModifier(new Articulation("a>").setPosition(headSide), 0);
      }
      mine.forEach((k, ki) => {
        if (n.spelled[k].alter) vn.addModifier(new Accidental(ACC[String(n.spelled[k].alter)]), ki);
        const f = fingers?.[i];
        const number = Array.isArray(f) ? f[k] : k === 0 ? f : null;
        if (marks.fingers && number) {
          const left = hand === "L" || (hand === "RL" && n.pitches[k] < 60);
          vn.addModifier(new FretHandFinger(String(number)).setPosition(left ? Modifier.Position.BELOW : Modifier.Position.ABOVE), ki);
        }
      });
      at[i] = vn;
      ticks.push(vn);
      until = starts[i] + beats;
    });
    const v = new Voice({ num_beats: 4, beat_value: 4 }).setMode(Voice.Mode.SOFT);
    v.addTickables(ticks);
    return { v, at, heads, drawn: ticks.length > 0 };
  });
  const drawn = voices.filter((x) => x.drawn).map((x) => x.v);
  const fmt = new Formatter();
  for (const v of drawn) fmt.joinVoices([v]);   // each staff by itself, so the hands' notes line up
  fmt.format(drawn, width - before);
  voices.forEach((x, i) => { if (x.drawn) x.v.draw(ctx, staves[i]); });
  const noteAt = (i: number) => voices.map((x) => x.at[i]).find((n) => n) ?? null;
  notes.forEach((n, i) => {
    const a = noteAt(i), b = noteAt(i + 1);
    if (!n.tie || !a || !b) return;
    const all = n.pitches.map((_p, k) => k);
    new StaveTie({ first_note: a, last_note: b, first_indices: all, last_indices: all }).setContext(ctx).draw();
  });
  for (const [from, to] of marks.slurs ?? []) {
    const a = noteAt(from), b = noteAt(to);
    if (!a || !b) continue;
    // under the heads when every stem goes up, otherwise over everything, clear of the stems
    const over = notes.slice(from, to + 1).some((_n, k) => noteAt(from + k)?.getStemDirection() === -1);
    const end = (n: StaveNote) => (over && n.getStemDirection() > 0 ? Curve.Position.NEAR_TOP : Curve.Position.NEAR_HEAD);
    new Curve(a, b, { cps: [{ x: 0, y: 12 }, { x: 0, y: 12 }], position: end(a), position_end: end(b),
      invert: over && b.getStemDirection() > 0 }).setContext(ctx).draw();
  }
  const svg = host.querySelector("svg");
  if (svg) {
    drawMiniText(svg, notes, marks, noteAt);
    // cropped to what was drawn (v0.52): the canvas leaves room for notes far above or below the
    // staff, which most cards don't have, and the blank space pushed a card's Next off the screen
    const bb = svg.getBBox(), pad = 8;
    if (bb.height > 0) {
      const top = Math.floor(bb.y - pad), h = Math.ceil(bb.height + 2 * pad);
      const left = Math.min(0, Math.floor(bb.x - 2));   // a grand staff's brace is left of the canvas
      svg.setAttribute("viewBox", `${left} ${top} ${width - left} ${h}`);
      svg.setAttribute("width", String(width - left));
      svg.style.width = `${width - left}px`;
      svg.setAttribute("height", String(h));
      svg.style.height = `${h}px`;
    }
  }
  // a step's own note heads; the rest the other hand has meanwhile doesn't light up with them
  return notes.map((n, i) => voices.flatMap((x) => (x.heads[i].length || !n.pitches.length ? x.at[i]?.noteHeads ?? [] : []))
    .map((h) => h.getSVGElement()).filter((e): e is SVGElement => !!e));
}

/** A lesson staff's words: letter names, the dynamic mark, labels and the pedal line below what is
 *  drawn so far, one under the other, and the tempo word above it. */
function drawMiniText(svg: SVGSVGElement, notes: MiniNote[], marks: MiniMarks, noteAt: (i: number) => StaveNote | null): void {
  const serif = "'Times New Roman', Georgia, serif";
  const text = (txt: string, x: number, y: number, size: number, cls: string, attrs: Record<string, string> = {}) => {
    const el = document.createElementNS(SVG_NS, "text");
    for (const [k, v] of Object.entries({ x: String(x), y: String(y), "font-size": String(size), "font-weight": "bold",
      "font-family": "-apple-system, 'Segoe UI', Roboto, sans-serif", "text-anchor": "middle", fill: LYRIC_FILL, ...attrs })) el.setAttribute(k, v);
    el.textContent = txt;
    el.classList.add(cls);
    svg.appendChild(el);
  };
  const below = () => { const b = svg.getBBox(); return b.y + b.height; };
  const each = (fn: (vn: StaveNote, n: MiniNote, i: number) => void) => notes.forEach((n, i) => { const vn = noteAt(i); if (vn) fn(vn, n, i); });
  if (marks.letters) {
    each((vn, n) => {
      if (n.pitches.length !== 1 || n.spelled[0].alter) return;
      text(n.spelled[0].step, centerX(vn) + (vn.getStemDirection() < 0 ? 4 : 0), vn.getYs()[0] + 18, 13, "note-letter", { fill: LETTER_FILL });
    });
  }
  if (marks.dynamic) {
    const y = below() + 18;
    for (const [i, mark] of marks.dynamic) {
      const vn = noteAt(i);
      if (vn) text(mark, centerX(vn), y, 24, "dynamic", { "font-family": serif, "font-style": "italic" });
    }
  }
  if (marks.labels) {
    const y = below() + 18;
    each((vn, _n, i) => { if (marks.labels![i]) text(marks.labels![i], centerX(vn), y, 16, "label", { "font-family": serif }); });
  }
  if (marks.pedal) {
    const first = noteAt(0), y = below() + 18;
    if (first) {
      const x1 = centerX(first), x2 = svg.getBBox().x + svg.getBBox().width - 10;
      text("Ped.", x1, y, 16, "pedal", { "font-family": serif, "font-style": "italic" });
      const line = document.createElementNS(SVG_NS, "path");
      for (const [k, v] of Object.entries({ d: `M${x1 + 22},${y - 4} L${x2},${y - 4} L${x2},${y - 16}`, stroke: LYRIC_FILL, "stroke-width": "1.5", fill: "none" })) line.setAttribute(k, v);
      line.classList.add("pedal");
      svg.appendChild(line);
    }
  }
  if (marks.words) {
    const y = svg.getBBox().y - 4;
    for (const [i, w] of marks.words) {
      const vn = noteAt(i);
      if (vn) text(w, centerX(vn) - 6, y, 18, "mark", { "font-family": serif, "font-style": "italic", "text-anchor": "start" });
    }
  }
  if (marks.tempo) text(marks.tempo, 12, svg.getBBox().y - 4, 18, "tempo", { "font-family": serif, "text-anchor": "start" });
}
