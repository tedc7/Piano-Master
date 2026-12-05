<script lang="ts">
  // The Play screen (arch §3): status strip (display only), moving staff with the play line and
  // lyrics, control strip, on-screen keyboard. Play and Loop need the MIDI piano; Listen doesn't.
  import { onMount, tick, untrack } from "svelte";
  import DeviceSettings from "../components/DeviceSettings.svelte";
  import { RECORD_S, micRecorder } from "../lib/micRecording.svelte.js";
  import Medal from "../components/Medal.svelte";
  import PlayerSettings from "../components/PlayerSettings.svelte";
  import Stars from "../components/Stars.svelte";
  import Status from "../components/Status.svelte";
  import { api } from "../lib/api";
  import { loadContent } from "../lib/content";
  import { app, awardMoment } from "../lib/app.svelte.js";
  import { starText, type AttemptRewards } from "../lib/awards";
  import { stageMoment } from "../lib/songs";
  import { KeyboardView, keyboardRange, noteName, type Target } from "../lib/keyboard";
  import { Player, type AttemptRecord, type Hands, type Mode, type State } from "../lib/player";
  import { STAR_MEANING } from "../lib/scoring";
  import { TRY_ANOTHER_WAY } from "../lib/progress";
  import { beatAt, helpersFor, LYRIC_FILL, renderStaff, xAt, type Helpers, type StaffLayout } from "../lib/staff";
  import { go } from "../lib/route";
  import { buildTimeline, phraseIndexAt, type Timeline } from "../lib/timeline";
  import { PRESETS, type Piece, type Preset } from "../lib/types";
  import type { MidiNote, MidiPedal } from "../lib/midi";

  let { id }: { id: string } = $props();

  const LINE_FRAC = 0.25;       // the play line sits a quarter of the way across the staff
  const DRAG_PX = 8;            // a touch that moves less than this is a tap, not a drag

  let piece = $state<Piece | null>(null);
  let error = $state("");
  let uiState = $state<State>("idle");
  let mode = $state<Mode>("play");
  let preset = $state<Preset>("100");
  let loadingFrac = $state(0);
  let result = $state<AttemptRecord | null>(null);
  let loopNote = $state<{ text: string; stars: number } | null>(null);
  // what the last play earned (M10), once the server has it: skills passed or mastered, medals, a
  // new best on this song, and the stars it added to the collection. A unit or level medal shows
  // over the screen (Celebration.svelte); the rest on the result card.
  let earned = $state<{ passed: string[]; mastered: string[]; rewards: AttemptRewards; song: string | null } | null>(null);
  let savedId = "";
  let hands = $state<Hands>("both");
  let section = $state<[number, number] | null>(null);   // null = all bars
  let phraseCount = $state(1);
  let pending = $state(api.pending);
  let sheet = $state(false);
  // Needs improvement, for a song in the library (v0.27): the parent's note goes to the skills; the
  // live song stays as it is until the fix is approved in the Review list
  interface Update { itemId: string; status: "needs-work" | "staged"; feedback: string; asked: string | null }
  const isSong = $derived(!id.startsWith("drill-") && !id.startsWith("staged--"));
  let update = $state<Update | null>(null);
  let note = $state("");
  let noteMsg = $state("");
  let show = $state<Helpers>({ fingers: true, letters: false });   // finger numbers and letter names on the staff
  let showMsg = $state("");
  let another = $state(false);          // the "Try it another way" choices (arch §8.1)
  let countIn = $state<{ total: number; current: number } | null>(null);
  let recent = $state<{ text: string; key: number }[]>([]);
  let stats = $state({ fps: 0, worst: 0, over25: 0, renderMs: 0, problems: 0, measures: 0 });
  // dragging the staff (v0.33): where the touch began, and the bar at the play line while it moves
  // and after it's let go, until Play starts from there (v0.55)
  let drag: { id: number; x0: number; beat0: number; moved: boolean } | null = null;
  let dragging = $state(false);
  let dragBar = $state<string | null>(null);

  let stageEl: HTMLDivElement;
  let stripEl: HTMLDivElement;
  let marksEl: HTMLDivElement;          // keys as played (wrong, or off time), over the fade, moving with the staff
  let kbHost: HTMLDivElement;
  let progressEl: HTMLDivElement;

  let tl!: Timeline;
  let layout: StaffLayout | null = null;
  let player: Player | null = null;
  let kb: KeyboardView | null = null;
  let litLyric: SVGTextElement | null = null;
  let glowing: Element[] = [];
  let lastStageH = 0;
  let recentKey = 0;
  let loopTimer = 0;

  const hasVocals = $derived(!!piece?.media && Object.values(piece.media.presets).some((p) => p?.vocals));
  const hasBacking = $derived(!!piece?.media && Object.values(piece.media.presets).some((p) => p?.accompaniment));
  const vocalsOn = $derived(piece ? !app.prefs.vocalsOff.includes(piece.id) : true);
  // the metronome is the student's one choice for every song (v0.29); until they first make it, songs
  // with singing have no click during play. The count-in always clicks.
  let clickOverride = $state<boolean | null>(null);      // a remedy item's metronome, until the student changes it
  const clickOn = $derived(clickOverride ?? app.prefs.metronome ?? (piece ? !piece.media : true));
  // chord symbols on the staff: the student's one choice for every song, like the metronome (v0.35);
  // off until they first turn them on, since the children start as beginners
  const hasChords = $derived(!!piece?.notation.chordSymbols?.length);
  const chordsOn = $derived(app.prefs.chords ?? false);
  const running = $derived(uiState === "countin" || uiState === "playing" || uiState === "gliding");
  const needPiano = $derived(mode !== "listen" && app.inputStatus !== "connected");
  // why the song stopped by itself (v0.58): the audio stopped, or the piano disconnected mid-play
  let stopNotice = $state("");
  let wasConnected = untrack(() => app.inputStatus === "connected");
  $effect(() => {
    const connected = app.inputStatus === "connected";
    if (wasConnected && !connected && !app.micMode) {
      if (player && mode === "play" && running) player.pause();
      stopNotice = "The piano disconnected. Check that it's switched on and its USB cable is plugged in; play carries on when you tap Play.";
    } else if (connected && !wasConnected && stopNotice.startsWith("The piano disconnected")) {
      stopNotice = "";
    }
    wasConnected = connected;
  });
  const sectionLabel = $derived(section && tl && piece ? barsOf(section[0], section[1]) : "All bars");
  const flats = $derived((piece?.notation.header.keySig ?? 0) < 0);
  // In a Guided session, "Next" moves on after the result (arch §8.5); a reward pick counts too.
  // The session item this song was opened for is fixed when the screen opens: it stays the same
  // after the item is checked off, so "Play again" can still improve its stars.
  const opened = untrack(() => {
    const it = app.sessionItem;
    return it && app.student && (it.pieceId === id || it.kind === "pick") ? { ...it } : null;
  });
  const inSession = opened !== null;
  const sectionItem = (opened?.section !== null && opened?.section !== undefined) || !!opened?.bars;
  let itemSection: [number, number] | null = null;       // the phrases the item plays
  const itemNow = $derived(opened ? app.item(opened.id) : null);
  const itemSkill = $derived(opened?.skillId ?? piece?.skillId ?? null);
  const stillLearning = $derived(!!itemSkill && app.progress.get(itemSkill)?.status === "current");
  const offerAnother = $derived(inSession && stillLearning && (itemNow?.tries ?? 0) >= TRY_ANOTHER_WAY);

  onMount(() => {
    let raf = 0;
    let lastFrame = 0;
    const frames: number[] = [];
    let alive = true;
    const offMidi = app.input.onEvent(onMidi);
    const offApi = api.onChange(() => { pending = api.pending; });
    const offStored = api.onStored((aid, fx) => {
      if (aid !== savedId || !fx || !fx.stars || app.parentMode) return;
      const rewards: AttemptRewards = { awards: fx.awards ?? [], stars: fx.stars, best: fx.best ?? null };
      void loadContent().catch(() => null).then((c) => {
        const name = (sid: string) => c?.map.skills.find((k) => k.id === sid)?.name ?? sid;
        if (aid !== savedId) return;
        earned = { passed: fx.passed.map(name), mastered: fx.mastered.map(name), rewards, song: fx.song ? stageMoment(fx.song.stage) : null };
        const big = rewards.awards.filter((a) => a.kind === "unit" || a.kind === "level");
        if (big.length) app.celebrate(big.map(awardMoment));
        else if (fx.passed.length || fx.mastered.length || rewards.awards.length || rewards.best || fx.song) app.chime();
      });
    });
    const onVis = () => { if (document.hidden) player?.pause(); };
    const onResize = () => { if (!player?.running && stageEl && Math.abs(stageEl.clientHeight - lastStageH) > 20) drawStaff(); };
    document.addEventListener("visibilitychange", onVis);
    window.addEventListener("resize", onResize);

    (async () => {
      try {
        if (id.startsWith("drill-")) {
          // a generated drill belongs to one student (arch §8.9)
          if (!app.student) throw new Error("drills are made for a student");
          piece = await api.request<Piece>(`/students/${app.student.id}/drills/${id}`);
        } else if (id.startsWith("staged--")) {
          // a song waiting in the review list: the parent's only (arch §10.7)
          piece = await api.request<Piece>(`/review/items/${id.slice("staged--".length)}/piece`);
        } else {
          // every song is in the piano server's library (v0.27)
          const r = await fetch(`/api/library/pieces/${id}`);
          if (!r.ok) throw new Error(`HTTP ${r.status}`);
          piece = await r.json();
        }
      } catch (e) {
        error = `Can't load this song (${(e as Error).message}).`;
        return;
      }
      const p = piece!;
      tl = buildTimeline(p.notation);
      phraseCount = tl.phrases.length;
      show = helpersFor(p);
      const saved = (opened?.preset as Preset | null) ?? app.prefs.presets[p.id];
      preset = saved && (!p.media || p.media.presets[saved]) ? saved : "100";
      applyMix();
      await tick();
      if (!alive) return;
      drawStaff();
      const [lo, hi] = keyboardRange(p.notation.header.range[0], p.notation.header.range[1]);
      kb = new KeyboardView(kbHost, lo, hi);
      player = new Player(p, tl, app.audio, () => app.settings, {
        state: (s) => {
          uiState = s;
          if (s === "countin" || s === "gliding") stopNotice = "";
          if (s === "playing") clearGlow();
          // a stop, a start, a resume after a pause, a rewind or a loop: the marks of keys as played
          // go (a pause and the end keep them, to look at)
          if (s === "idle" || s === "gliding" || s === "countin") clearMarks();
          if (s !== "paused" && s !== "finished") dragBar = null;
        },
        verdict: (v, pitch) => {
          if (v.kind === "hit") {
            layout?.noteEls[v.noteId]?.classList.add(v.onTime ? "pm-ok" : "pm-late");
            kb?.press(pitch, v.onTime ? "ok" : "late");
            if (!v.onTime) showOffTime(v.noteId, v.beat);
            octaveRun = [];
            octaveHint = "";
          } else if (v.kind === "wrong") {
            kb?.press(pitch, "wrong");
            showWrong(pitch, v.beat);
            wrongOctave(pitch, v.beat);
          }
        },
        keyDown: (pitch) => kb?.press(pitch, "neutral"),
        keyUp: (pitch) => kb?.release(pitch),
        missed: () => {},
        pass: (from, phrase) => {
          for (const n of tl.notes) if (n.beat >= from - 1e-6) layout?.noteEls[n.id]?.classList.remove("pm-ok", "pm-late");
          clearMarks();
          clearGlow();
          if (phrase !== null && layout) {
            // the first note of the phrase glows softly through the glide and count-in
            const ids = tl.phrases[phrase].noteIds;
            const first = Math.min(...ids.map((i) => tl.notes[i].beat));
            glowing = ids.filter((i) => tl.notes[i].beat === first).map((i) => layout!.noteEls[i]).filter((e): e is Element => !!e);
            for (const e of glowing) e.classList.add("pm-glow");
          }
          result = null;
        },
        finished: (r) => {
          result = r;
          another = false;
          // a play from a dragged-to bar is practice of part of the song: it doesn't check off the item
          if (opened && !sectionItem && r.mode === "play") {
            const e = r.evaluation;
            app.completeItem(opened.id, { accuracyStars: e.accuracyStars, timingStars: e.timingStars, title: opened.kind === "pick" ? piece?.title : undefined });
          }
        },
        sectionDone: (r, well) => {
          const e = r.evaluation;
          // a tricky-spot or Focus item is done at the end of its bars, with the result card and its
          // Next; other bars played well just show how it went and are ready to play again (v0.48)
          const mine = !!opened && sectionItem && !!section && !!itemSection && section[0] === itemSection[0] && section[1] === itemSection[1];
          if (mine) app.completeItem(opened!.id, { accuracyStars: e.accuracyStars, timingStars: e.timingStars });
          if (!well || mine) {
            result = r;
            another = false;
            return;
          }
          loopNote = { text: `${e.matched} of ${e.expected} notes`, stars: e.accuracyStars };
          clearTimeout(loopTimer);
          loopTimer = window.setTimeout(() => { loopNote = null; }, 3000);
        },
        save: (r) => {
          // the parent's plays are never recorded to a student (arch §3)
          savedId = r.id;
          earned = null;
          api.saveAttempt({
            ...r, contentVersion: piece?.contentVersion, studentId: app.student?.id ?? null,
            skillId: itemSkill, itemId: opened?.id ?? null, context: opened ? "guided" : "free",
          });
          app.addPractice(r.durationSec, inSession);
        },
        loading: (f) => { loadingFrac = f; },
        error: (m) => { error = m; api.log("error", "play screen: " + m, { piece: id }); },
        stalled: (state) => {
          stopNotice = "The sound stopped: the iPad paused its audio, which can happen when the piano is switched on or plugged in. Tap Play or Listen to carry on.";
          api.log("warning", "play screen: the audio stopped while playing", { piece: id, audioState: state, input: app.pianoName });
        },
      }, preset);
      if (opened?.bars) itemSection = phrasesFor(opened.bars);
      else if (sectionItem && opened!.section! < tl.phrases.length) itemSection = [opened!.section!, opened!.section!];
      if (itemSection) {
        section = itemSection;
        player.setSection(section);
      }
      if (opened?.hands && opened.hands !== "both" && p.hands === "RL") {
        hands = opened.hands;
        player.handsAsked = opened.hands;        // a planned one-hand step: no one-hand aid (v0.40)
        player.setHands(hands);
        markHands();
      }
      if (opened?.click !== undefined) {
        clickOverride = opened.click;
        player.forceClick = opened.click;
      }
      // the scorers the skill being learned needs for its pass run in this play too (§7.7)
      void loadContent().then((c) => {
        const sk = c.map.skills.find((k) => k.id === itemSkill);
        if (player && sk?.passNeeds?.length) player.needs = sk.passNeeds;
      }).catch(() => {});
      void player.preload();
      (window as unknown as { __pm: unknown }).__pm = { player, tl, audio: app.audio, get layout() { return layout; } };

      const loop = (now: number) => {
        raf = requestAnimationFrame(loop);
        if (!player || !layout) return;
        const f = player.frame(now);
        place(f.beat);
        if (player.running) {
          if (lastFrame) frames.push(now - lastFrame);
          lastFrame = now;
          if (frames.length >= 60) {
            const total = frames.reduce((a, b) => a + b, 0);
            stats.fps = Math.round(frames.length / (total / 1000));
            stats.worst = Math.max(stats.worst, ...frames);
            stats.over25 += frames.filter((d) => d > 25).length;
            frames.length = 0;
          }
        } else {
          lastFrame = 0;
        }
        countIn = f.countIn;
        highlight(f.beat, f.logicBeat);
        progressEl.style.width = `${Math.max(0, Math.min(1, f.beat / tl.length)) * 100}%`;
      };
      raf = requestAnimationFrame(loop);
    })();

    return () => {
      alive = false;
      cancelAnimationFrame(raf);
      offMidi();
      offApi();
      offStored();
      clearTimeout(loopTimer);
      document.removeEventListener("visibilitychange", onVis);
      window.removeEventListener("resize", onResize);
      player?.stop();
      kb?.destroy();
      delete (window as unknown as { __pm?: unknown }).__pm;
    };
  });

  function drawStaff(): void {
    if (!piece) return;
    lastStageH = stageEl.clientHeight;
    layout = renderStaff(stripEl, tl, piece.notation, stageEl.clientHeight, show);
    marksEl.replaceChildren(layout.svg.cloneNode(false));
    stripEl.style.top = marksEl.style.top = `${Math.max(0, (stageEl.clientHeight - layout.height) / 2)}px`;
    stats.renderMs = Math.round(layout.renderMs);
    stats.problems = layout.problems.length;
    stats.measures = tl.entries.length;
    litLyric = null;
    if (layout.problems.length) console.warn("staff problems", layout.problems);
    place(player ? player.position.display : -tl.barLength);
    markHands();
  }

  /** Practising one hand: the other hand's notes are shown faintly. */
  function markHands(): void {
    if (!layout) return;
    for (const n of tl.notes) layout.noteEls[n.id]?.classList.toggle("pm-other", hands !== "both" && n.hand !== hands);
  }

  /** The bar the staff is at (the one being played, or where it's paused), for the parent's note;
   *  null before the song has moved past its start. */
  function currentBar(): number | null {
    if (!tl || !player || player.position.display <= 0) return null;
    const beat = player.position.display;
    const e = [...tl.entries].reverse().find((x) => x.start <= beat + 1e-6) ?? tl.entries[0];
    return e?.m.number ?? null;
  }

  async function toggleSheet(): Promise<void> {
    sheet = !sheet;
    if (!sheet || !isSong || !app.parentMode) return;
    noteMsg = "";
    showMsg = "";
    const bar = currentBar();
    note = bar ? `Bar ${bar}: ` : "";
    try { update = (await api.request<{ update: Update | null }>(`/library/pieces/${id}/improve`)).update; } catch (e) { app.parentRefused(e); }
  }

  async function askForUpdate(): Promise<void> {
    try {
      update = (await api.request<{ update: Update }>(`/library/pieces/${id}/improve`, "POST", { feedback: note.trim() })).update;
      noteMsg = "Sent. The children keep this version until you approve the fix in Config › Review list.";
    } catch (e) {
      if (!app.parentRefused(e)) noteMsg = (e as Error).message;
    }
  }

  async function cancelUpdate(): Promise<void> {
    if (!update) return;
    try {
      await api.request(`/review/items/${update.itemId}/discard`, "POST");
      update = null;
      noteMsg = "Request cancelled.";
    } catch (e) {
      if (!app.parentRefused(e)) noteMsg = (e as Error).message;
    }
  }

  /** Finger numbers or letter names on or off for this song, for every child (v0.29). Letter names
   *  switched on by the parent name the black keys too (helpersFor). */
  async function setHelper(k: "fingers" | "letters", on: boolean): Promise<void> {
    if (!piece) return;
    const was = show;
    show = { ...show, [k]: on, ...(k === "letters" ? { blackKeys: on } : {}) };
    drawStaff();
    try {
      const r = await api.request<{ display: NonNullable<Piece["display"]> }>(`/library/pieces/${id}/display`, "PUT", { [k]: on });
      piece.display = r.display;
      showMsg = "Saved.";
    } catch (e) {
      show = was;
      drawStaff();
      if (!app.parentRefused(e)) showMsg = (e as Error).message;
    }
  }

  function barsOf(a: number, b: number): string {
    const ph = tl.phrases;
    const inside = tl.entries.filter((e) => e.start >= ph[a].start - 1e-6 && e.start < ph[b].end - 1e-6);
    if (!inside.length) return "";
    const x = inside[0].m.number, y = inside[inside.length - 1].m.number;
    const verse = inside[0].verse > 1 ? ` (verse ${inside[0].verse})` : "";
    return (x === y ? `Bar ${x}` : `Bars ${x}–${y}`) + verse;
  }

  function place(beat: number): void {
    if (!layout) return;
    const lineX = stageEl.clientWidth * LINE_FRAC;
    const x = xAt(layout.map, beat) * layout.scale;
    stripEl.style.transform = marksEl.style.transform = `translate3d(${(lineX - x).toFixed(2)}px,0,0)`;
  }

  // ------------------------------------------------------------------ dragging the staff
  /** A touch on the staff: a drag moves it (the music pauses), and letting go leaves it there; Play
   *  then starts from the nearest bar line (v0.55; until then letting go played on by itself, and
   *  the student and the app pulled the staff against each other). A tap does nothing. Pop-ups on
   *  the staff keep their taps. */
  function dragStart(e: PointerEvent): void {
    if (!player || !layout || drag || uiState === "loading" || !e.isPrimary) return;
    if ((e.target as Element).closest(".result, .message, button")) return;
    drag = { id: e.pointerId, x0: e.clientX, beat0: player.position.display, moved: false };
  }

  function dragMove(e: PointerEvent): void {
    if (!drag || e.pointerId !== drag.id || !player || !layout) return;
    if (!drag.moved) {
      if (Math.abs(e.clientX - drag.x0) < DRAG_PX) return;
      drag.moved = true;
      dragging = true;
      stageEl.setPointerCapture(e.pointerId);
      if (player.running) player.pause();
      // from here the staff follows the finger, without jumping the distance that made it a drag
      drag.x0 = e.clientX;
      drag.beat0 = player.position.display;
      result = null;
      loopNote = null;
    }
    // dragging right goes back in the song
    const x = xAt(layout.map, drag.beat0) * layout.scale - (e.clientX - drag.x0);
    player.scrub(beatAt(layout.map, x / layout.scale));
    dragBar = barLabel(player.barNear(player.position.display));
  }

  function dragEnd(e: PointerEvent): void {
    if (!drag || e.pointerId !== drag.id) return;
    const moved = drag.moved;
    drag = null;
    dragging = false;
    if (stageEl.hasPointerCapture(e.pointerId)) stageEl.releasePointerCapture(e.pointerId);
    // the staff stays put, its bar still showing at the play line, until Play starts from there
    if (moved && player) player.dragTo(player.position.display);
    showDragged();
  }

  /** The bar label at the play line while the dragged staff waits for Play. */
  function showDragged(): void {
    const b = player?.draggedTo;
    dragBar = b == null ? null : barLabel(b);
  }

  /** "Bar 7" (and its verse) for the bar line at `beat`. */
  function barLabel(beat: number): string {
    const en = tl.entries.find((x) => Math.abs(x.start - beat) < 1e-6) ?? tl.entries[0];
    return `Bar ${en.m.number}` + (en.verse > 1 ? ` (verse ${en.verse})` : "");
  }

  function highlight(beat: number, logicBeat: number): void {
    if (!layout || !kb || !player) return;
    // the lyric syllable being sung
    let ly: SVGTextElement | null = null;
    for (const l of layout.lyrics) {
      if (l.beat > beat) break;
      if (beat < l.end + 0.25) ly = l.el;
    }
    if (ly !== litLyric) {
      if (litLyric) { litLyric.setAttribute("fill", LYRIC_FILL); litLyric.removeAttribute("font-weight"); }
      if (ly) { ly.setAttribute("fill", "#d05a00"); ly.setAttribute("font-weight", "bold"); }
      litLyric = ly;
    }
    // keys: in Listen, the notes sounding; in Play, the next notes to play
    let targets: Target[] = [];
    if (mode === "listen" && player.running) {
      targets = tl.notes.filter((n) => n.beat <= beat && beat < n.beat + n.duration)
        .map((n) => ({ pitch: n.pitch, hand: n.hand, finger: n.finger }));
    } else if (mode !== "listen" && uiState !== "finished") {
      // while gliding back, show the notes play resumes on, not the ones sliding past
      const from = player.resumeBeat ?? (uiState === "idle" || uiState === "paused" ? Math.max(0, beat) : logicBeat - 0.25);
      const next = player.nextTargets(from);
      targets = next.map((n) => ({ pitch: n.pitch, hand: n.hand, finger: n.finger }));
    }
    kb.setTargets(targets);
  }

  function clearGlow(): void {
    for (const e of glowing) e.classList.remove("pm-glow");
    glowing = [];
  }

  /** A wrong key: its note head on the staff where it was played, moving off with the music, so
   *  the student sees how far it was from the right note. On a grand staff it goes on the staff of
   *  the note it was most likely meant for (the nearest in pitch about then). */
  function showWrong(pitch: number, beat: number): void {
    if (!layout || !piece) return;
    let staff = 0;
    if (piece.notation.header.staves.length > 1) {
      staff = pitch >= 60 ? 0 : 1;
      let best = Infinity;
      for (const n of tl.notes) {
        if (Math.abs(n.beat - beat) > 1 || (hands !== "both" && n.hand !== hands)) continue;
        const far = Math.abs(n.pitch - pitch) + Math.abs(n.beat - beat);
        if (far < best) { best = far; staff = n.staff; }
      }
    }
    addMark(layout.playedNote(pitch, beat, staff));
  }

  // Right keys in the wrong octave (a bass-clef song played up in the treble, say): after three
  // wrong keys in a row that are each a written note's key an octave or more away, the same way,
  // say so. A right key clears it.
  const OCTAVE_RUN = 3;
  let octaveRun: number[] = [];
  let octaveHint = $state("");

  function wrongOctave(pitch: number, beat: number): void {
    let off = 0, best = Infinity;
    for (const n of tl.notes) {
      if (hands !== "both" && n.hand !== hands) continue;
      const d = Math.abs(n.beat - beat);
      if (d > 1 || n.pitch === pitch || (pitch - n.pitch) % 12 !== 0 || d >= best) continue;
      best = d;
      off = (pitch - n.pitch) / 12;
    }
    octaveRun = off ? [...octaveRun, off].slice(-OCTAVE_RUN) : [];
    if (octaveRun.length === OCTAVE_RUN && octaveRun.every((o) => o === off)) octaveHint = octaveText(off);
  }

  function octaveText(off: number): string {
    const n = Math.abs(off);
    const how = n === 1 ? "one octave" : n === 2 ? "two octaves" : `${n} octaves`;
    const staves = piece?.notation.header.staves ?? [];
    const clef = staves.length === 1 && staves[0] === "bass" && off > 0 ? " This song is in the bass clef: play the keys below middle C."
      : staves.length === 1 && staves[0] === "treble" && off < 0 ? " This song is in the treble clef: play the keys above middle C." : "";
    return `Right keys, ${how} too ${off > 0 ? "high" : "low"}.${clef}`;
  }

  /** A right key outside the on-time window (the same one that turns its note amber): its note head
   *  where it was played, with a line back to the written note, so the student sees early or late
   *  and by how much. */
  function showOffTime(noteId: number, beat: number): void {
    const n = tl.notes[noteId];
    if (layout) addMark(layout.playedNote(n.pitch, beat, n.staff, { written: n.beat }));
  }

  function addMark(el: SVGGElement | null): void {
    if (el) marksEl.firstElementChild?.appendChild(el);
  }

  function clearMarks(): void {
    marksEl?.firstElementChild?.replaceChildren();
  }

  function onMidi(ev: MidiNote | MidiPedal): void {
    player?.onMidi(ev);
    if (sheet) {
      const text = ev.type === "pedal" ? `pedal ${ev.value}` :
        `${ev.type === "on" ? "▼" : "▲"} ${noteName(ev.pitch, flats)}${Math.floor(ev.pitch / 12) - 1}` +
        (ev.type === "on" ? `  vel ${ev.velocity}  delay ${ev.delayMs.toFixed(1)} ms` : "");
      recent = [{ text, key: recentKey++ }, ...recent].slice(0, 8);
    }
  }

  function applyMix(): void {
    if (!piece) return;
    // listening by microphone, the vocals and backing would be heard as keys: quiet in Play mode
    const quiet = app.quietMusic && mode === "play";
    app.audio.mix.vocals = vocalsOn && !quiet;
    app.audio.mix.backing = !quiet;
    app.audio.mix.backingVolume = app.prefs.backingVolume;
    app.audio.applyMix();
  }

  // ------------------------------------------------------------------ controls
  /** Play and Listen each start and pause their own mode: tapping the current mode pauses or
   *  resumes it (or plays again after the end); tapping the other mode switches and starts it. */
  function tapMode(m: Mode): void {
    if (!player) return;
    if (m === mode) {
      if (running) player.pause(); else void player.play();
      return;
    }
    mode = m;
    result = null;
    loopNote = null;
    applyMix();
    player.setMode(m);
    void player.play();
  }
  function rewind(): void { player?.rewindBars(app.prefs.rewindBars); showDragged(); }
  function playAgain(): void { another = false; void player?.play(); }
  function setHands(): void {
    const order: Hands[] = ["both", "R", "L"];
    hands = order[(order.indexOf(hands) + 1) % 3];
    player?.setHands(hands);
    showDragged();
    markHands();
    result = null;
  }
  /** Step through "All bars" and each phrase's bars. */
  function moveSection(by: number): void {
    const cur = section ? section[0] : -1;
    const next = Math.max(-1, Math.min(tl.phrases.length - 1, cur + by));
    section = next < 0 ? null : [next, next];
    result = null;
    loopNote = null;
    player?.setSection(section);
  }
  async function practiceTricky(): Promise<void> {
    if (!player || !result?.tricky) return;
    const phrase = result.tricky.phrase;
    result = null;
    mode = "play";
    applyMix();
    section = [phrase, phrase];
    preset = await player.practiceTricky(phrase);
  }
  function setPreset(p: Preset): void {
    if (!piece || !player) return;
    preset = p;
    app.setSongPref(piece.id, { preset: p });
    void player.setPreset(p);
  }
  function toggleVocals(): void {
    if (!piece) return;
    app.setSongPref(piece.id, { vocalsOff: vocalsOn });
    applyMix();
  }
  function toggleChords(): void {
    if (piece) app.setSongPref(piece.id, { chords: !chordsOn });
  }
  function toggleClick(): void {
    if (!piece) return;
    const on = !clickOn;
    clickOverride = null;
    if (player) player.forceClick = null;
    app.setSongPref(piece.id, { click: on });
  }
  /** The phrases covering written bars a..b (their first time through). */
  function phrasesFor([a, b]: [number, number]): [number, number] | null {
    const inBars = tl.entries.filter((e) => e.m.number >= a && e.m.number <= b);
    if (!inBars.length) return null;
    const from = inBars[0].start;
    const last = inBars.find((e, i) => i + 1 === inBars.length || inBars[i + 1].start !== e.start + e.duration) ?? inBars[inBars.length - 1];
    const to = last.start + last.duration;
    return [phraseIndexAt(tl.phrases, from), phraseIndexAt(tl.phrases, to - 1e-6)];
  }
  /** "Try it another way" (arch §8.1): gentle practice choices after 3 tries without passing. */
  function listenFirst(): void { result = null; another = false; tapMode("listen"); }
  function slower(): void {
    const next: Record<Preset, Preset> = { "100": "90", "90": "75", "75": "50", "50": "50" };
    result = null;
    another = false;
    setPreset(next[preset]);
    if (mode !== "play") tapMode("play"); else void player?.play();
  }
  function oneHand(): void { result = null; another = false; hands = "both"; setHands(); }
  /** Back to the screen that opened the song (the session, the song library, the map...), as it was left. */
  function back(): void {
    player?.stop();
    app.back();
  }
  function next(): void {
    player?.stop();
    go("session");
  }
  function delayStats(): string {
    const d = [...app.input.delays].sort((a, b) => a - b);
    if (!d.length) return "no notes yet";
    return `median ${d[d.length >> 1].toFixed(1)} ms, worst ${d[d.length - 1].toFixed(1)} ms (${d.length} notes)`;
  }

  /** The chosen mode, paused or stopped, waiting for a tap to start: its button flashes (solid
   *  blue only while it plays). */
  const ready = (m: Mode) => m === mode && !running && uiState !== "loading" && !needPiano;
  const modeLabel = (m: Mode) => m !== mode ? (m === "play" ? "Play" : "Listen") :
    uiState === "loading" ? `Loading ${Math.round(loadingFrac * 100)}%` :
    running ? "Pause" : m === "play" ? "Play" : "Listen";
</script>

<div class="play">
  <Status title={piece?.title ?? "…"}>
    <div class="progress"><div class="bar" bind:this={progressEl}></div></div>
    <span>{mode === "play" ? "Play" : "Listen"} · {sectionLabel} · {preset}%{hands !== "both" ? (hands === "R" ? " · right hand" : " · left hand") : ""}</span>
    {#if pending}<span class="muted">{pending} to send</span>{/if}
    {#if micRecorder.busy}<span class="rec">● {micRecorder.label}</span>{:else if micRecorder.note && micRecorder.state !== "sent"}<span class="muted">{micRecorder.note}</span>{/if}
  </Status>

  <div class="stage" class:dragging bind:this={stageEl} role="presentation"
       onpointerdown={dragStart} onpointermove={dragMove} onpointerup={dragEnd} onpointercancel={dragEnd}>
    <div class="strip" class:no-chords={!chordsOn} bind:this={stripEl}></div>
    <div class="fade" style:width="{LINE_FRAC * 100}%"></div>
    <div class="strip marks" bind:this={marksEl}></div>
    <div class="playline" style:left="{LINE_FRAC * 100}%"></div>
    {#if countIn}
      <div class="countin" style:left="{LINE_FRAC * 100}%">
        {#each Array(countIn.total) as _, i}
          <span class="dot" class:on={i <= countIn.current}></span>
        {/each}
      </div>
    {/if}
    {#if dragBar}
      <div class="dragbar" style:left="{LINE_FRAC * 100}%">{dragBar}</div>
    {/if}
    {#if error}
      <div class="message error">{error}</div>
    {:else if stopNotice && !running && !result}
      <div class="message stop-notice">{stopNotice}</div>
    {:else if needPiano && !running && !result}
      <div class="message">{app.micMode ? "The microphone isn't on: see Config › Device settings, or choose Listen." : "Connect the piano to play along, or choose Listen."}</div>
    {/if}
    {#if octaveHint}
      <div class="octave-hint">{octaveHint}</div>
    {/if}
    {#if loopNote}
      <div class="loopnote">{loopNote.text} · {"★".repeat(Math.floor(loopNote.stars))}{loopNote.stars % 1 ? "½" : ""}</div>
    {/if}
    {#if result}
      {@const e = result.evaluation}
      {@const tapping = piece?.drill?.anyKey !== undefined}
      {@const main = tapping ? e.timingStars ?? 0 : e.accuracyStars}
      <!-- the buttons stay in sight; on a short stage only the card's middle scrolls -->
      <div class="result">
        <div class="result-body">
          <h2>{main >= 4.5 ? "Beautiful!" : main >= 3 ? "Well played!" : "Nice work, keep going!"}</h2>
          <!-- rhythm tapping scores timing only (§7.8) -->
          {#if !tapping}<Stars label="Notes" value={e.accuracyStars} />{/if}
          <Stars label="Timing" value={e.timingStars} />
          <!-- the later scorers the level and the piano allow (§7.7, v0.50): a row each -->
          {#each (e.scorers ?? []).filter((x) => x.id !== "notes" && x.id !== "timing") as x (x.id)}
            <Stars label={x.label} value={x.stars} />
          {/each}
          <!-- under the stars, two lines: how it went and the counts (rewinds are in the practice mode), then
               any practice mode and its hint -->
          <p><b class="meaning">{STAR_MEANING[main]}{e.tendency === "early" ? " · a little rushed" : e.tendency === "late" ? " · a little behind the beat" : ""}</b>
            <span class="detail"> · {e.matched} of {e.expected} notes{e.extra ? ` · ${e.extra} extra` : ""}{result.tricky ? ` · tricky spot: ${result.tricky.bars[0] === result.tricky.bars[1] ? `bar ${result.tricky.bars[0]}` : `bars ${result.tricky.bars[0]}–${result.tricky.bars[1]}`}` : ""}</span></p>
          {#if (e.scorers ?? []).some((x) => x.advice)}
            <p class="aids"><span class="hint">{(e.scorers ?? []).filter((x) => x.advice).map((x) => x.advice).join(" ")}</span></p>
          {/if}
          {#if e.aids.length}
            <p class="aids"><span class="chip">Practice mode: {e.aids.map((a) => a.label).join(", ")}</span>{#if e.hint}<span class="hint">{e.hint}</span>{/if}</p>
          {/if}
          {#if earned}
            {@const rw = earned.rewards}
            {@const medals = rw.awards.filter((a) => a.kind !== "unit" && a.kind !== "level").slice(0, 3)}
            <div class="earned">
              {#each earned.mastered as n (n)}<div class="win"><span class="mark mastered">🏆</span><b>Skill mastered</b><span>{n}</span></div>{/each}
              {#each earned.passed as n (n)}<div class="win"><span class="mark passed">✓</span><b>Skill passed</b><span>{n}</span></div>{/each}
              {#if earned.song}<div class="win"><span class="mark best">♪</span><b>{earned.song.split(":")[0]}</b><span>{earned.song.split(":").slice(1).join(":").trim() || piece?.title}</span></div>{/if}
              {#each medals as a (a.id)}<div class="win"><Medal kind={a.kind} tier={a.tier} size={34} /><b>New medal</b><span>{a.title}: {a.detail}</span></div>{/each}
              {#if rw.best}<div class="win"><span class="mark best">★</span><b>New best</b><span>{starText(rw.best.previous)} → {starText(rw.best.now)} stars</span></div>{/if}
              {#if rw.stars.gained > 0}<p class="added">+{starText(rw.stars.gained)} ★ to your collection · {starText(rw.stars.total)} ★ in all</p>{/if}
            </div>
          {/if}
          {#if another}<p class="meaning">This one's tricky! Want to try it another way?</p>{/if}
        </div>
        {#if another}
          <div class="choices">
            <button class="quiet" onclick={listenFirst}>👂 Listen first</button>
            {#if result.tricky}<button class="quiet" onclick={practiceTricky}>🎯 Practice the tricky part</button>{/if}
            {#if preset !== "50"}<button class="quiet" onclick={slower}>🐢 Slower</button>{/if}
            {#if piece?.hands === "RL"}<button class="quiet" onclick={oneHand}>✋ One hand at a time</button>{/if}
            {#if itemSkill}<button class="quiet" onclick={() => { player?.stop(); go(`lesson/${encodeURIComponent(itemSkill)}`); }}>💡 See the idea again</button>{/if}
            <button class="quiet" onclick={next}>🔀 Try something else</button>
            <button class="quiet" onclick={() => { player?.stop(); go("library"); }}>🎵 Free Play</button>
          </div>
        {:else}
          <!-- one button is suggested, in the ready look (like Play's), never solid blue as if chosen
               (v0.52): Try it another way after 3 tries, else Next in a session, else Play again -->
          {@const suggest = offerAnother ? "another" : inSession ? "next" : "again"}
          <div class="row">
            {#if offerAnother}
              <button class="quiet" class:ready={suggest === "another"} onclick={() => { another = true; }}>Try it another way</button>
            {:else if result.tricky}
              <button class="quiet" onclick={practiceTricky}>Practice tricky part</button>
            {/if}
            <button class="quiet" class:ready={suggest === "again"} onclick={playAgain}>Play again</button>
            {#if inSession}
              <button class="quiet" class:ready={suggest === "next"} onclick={next}>Next ›</button>
            {:else}
              <button class="quiet" onclick={back}>Done</button>
            {/if}
          </div>
        {/if}
      </div>
    {/if}
  </div>

  <div class="controls">
    <button class="quiet" onclick={back}>‹ Back</button>
    <div class="seg modes">
      <button class:sel={mode === "play" && !ready("play")} class:ready={ready("play")} onclick={() => tapMode("play")}
              disabled={!piece || (uiState === "loading" && mode !== "play") || (needPiano && !(mode === "play" && running))}>{modeLabel("play")}</button>
      <button class:sel={mode === "listen" && !ready("listen")} class:ready={ready("listen")} onclick={() => tapMode("listen")}
              disabled={!piece || (uiState === "loading" && mode !== "listen")}>{modeLabel("listen")}</button>
    </div>
    <button class="quiet" onclick={rewind} disabled={!piece || uiState === "idle" || uiState === "loading"} aria-label="Rewind">
      <svg class="restart" viewBox="0 0 24 24" aria-hidden="true"><path d="M4.5 12a7.5 7.5 0 1 0 2.2-5.3" /><path d="M4 3.5v4.2h4.2" /></svg>
    </button>
    <div class="seg">
      <button onclick={() => moveSection(-1)} disabled={!section} aria-label="Earlier bars">‹</button>
      <span class="loopbars">{sectionLabel}</span>
      <button onclick={() => moveSection(1)} disabled={!!section && section[0] >= phraseCount - 1} aria-label="Later bars">›</button>
    </div>
    {#if piece?.hands === "RL"}
      <button class="quiet hands" onclick={setHands}>{hands === "both" ? "Both hands" : hands === "R" ? "Right hand" : "Left hand"}</button>
    {/if}
    <div class="seg">
      {#each PRESETS as p}
        <button class:sel={preset === p} onclick={() => setPreset(p)}>{p}%</button>
      {/each}
    </div>
    {#if hasVocals}
      <button class="toggle" class:off={!vocalsOn} onclick={toggleVocals}>Vocals</button>
    {/if}
    {#if hasChords}
      <button class="toggle" class:off={!chordsOn} onclick={toggleChords}>Chords</button>
    {/if}
    <button class="toggle" class:off={!clickOn} onclick={toggleClick}>Metro</button>
    {#if app.parentMode}
      <button class="quiet gear" onclick={toggleSheet} aria-label="Song and settings">⚙</button>
    {/if}
  </div>

  <div class="keys" bind:this={kbHost}></div>

  {#if sheet}
    <!-- a tap anywhere outside the pop-up closes it, and does nothing else -->
    <div class="backdrop" role="presentation" onclick={() => { sheet = false; }}></div>
    <div class="sheet">
      <div class="sheet-head"><h2>Song and settings</h2><button onclick={() => { sheet = false; }}>Close</button></div>
      {#if isSong}
        {#if app.songTools}
        <div class="improve">
          {#if update}
            <p><b>Needs improvement:</b> “{update.feedback}”</p>
            <p class="muted small">{update.status === "staged" ? "A fix is waiting for you in Config › Review list." : "Waiting for the Claude skills to fix it."}
              The children keep playing this version until you approve the fix.</p>
            {#if update.status === "needs-work"}<button class="quiet" onclick={cancelUpdate}>Cancel request</button>{/if}
          {:else}
            <label for="improve-note"><b>Needs improvement?</b> Say what should change; the Claude skills fix it and you approve
              the fix in the Review list. The children keep this version until then.</label>
            <textarea id="improve-note" bind:value={note} rows="2" maxlength="4000"></textarea>
            <button onclick={askForUpdate} disabled={note.trim().length < 3 || /^Bar \d+:$/.test(note.trim())}>Needs improvement</button>
          {/if}
          {#if noteMsg}<p class="small">{noteMsg}</p>{/if}
        </div>
        {/if}
        <div class="helpers">
          <b>On the staff</b>
          <label><input type="checkbox" checked={show.fingers} onchange={(e) => setHelper("fingers", e.currentTarget.checked)} /> Finger numbers</label>
          <label><input type="checkbox" checked={show.letters} onchange={(e) => setHelper("letters", e.currentTarget.checked)} /> Letter names</label>
          <span class="muted small">For this song, for every child.{showMsg ? ` ${showMsg}` : ""}</span>
        </div>
      {/if}
      {#if app.micMode && app.songTools}
        <div class="improve">
          <p><b>Microphone recording:</b> records the next {RECORD_S} seconds of what the microphone hears and what the app
            plays, with the keys it heard, and sends them for tuning the note detection. Press it, close this, and play the song.</p>
          <button onclick={() => { void micRecorder.start({ screen: "play", pieceId: piece?.id, mode, preset, hands, vocals: vocalsOn,
                                                             latencyOffsetMs: app.settings.latencyOffsetMs }); sheet = false; }}
                  disabled={micRecorder.busy || app.inputStatus !== "connected"}>{micRecorder.label}</button>
          {#if micRecorder.note}<span class="muted small">{micRecorder.note}</span>{/if}
        </div>
      {/if}
      <p class="muted small">Settings for the parent. Students' own settings are under Config › Students.</p>
      <div class="grid">
        <DeviceSettings />
        <PlayerSettings settings={app.prefs} backing={hasBacking} onchange={(p) => { app.setParentPrefs(p); applyMix(); }} />
        <span>MIDI delivery delay</span>
        <span>{delayStats()}</span>
        <span>Last MIDI events</span>
        <span class="mono">{#each recent as r (r.key)}<div>{r.text}</div>{:else}press a key{/each}</span>
        <span>Staff</span>
        <span>{stats.measures} bars, rendered in {stats.renderMs} ms{stats.problems ? `, ${stats.problems} problems` : ""}</span>
        <span>Frames</span>
        <span>{stats.fps} fps, worst {Math.round(stats.worst)} ms, {stats.over25} over 25 ms</span>
      </div>
    </div>
  {/if}
</div>

<style>
  .rec { color: #b42318; font-weight: 700; }
  .play { display: flex; flex-direction: column; height: 100%; }
  .progress { flex: 1; height: 8px; background: #ebe9e3; border-radius: 4px; overflow: hidden; min-width: 120px; }
  .bar { height: 100%; width: 0; background: var(--accent); }
  .stage { position: relative; flex: 1 1 auto; min-height: 200px; overflow: hidden; background: var(--staff-bg); touch-action: none; cursor: grab; }
  .stage.dragging { cursor: grabbing; }
  .dragbar {
    position: absolute; top: 12px; transform: translateX(-50%); pointer-events: none;
    background: var(--accent); color: var(--accent-fg); border-radius: 999px; padding: 4px 14px; font-weight: 750;
  }
  .strip { position: absolute; left: 0; top: 0; will-change: transform; }
  .strip.no-chords :global(.chord) { display: none; }
  .fade { position: absolute; left: 0; top: 0; bottom: 0; background: rgba(255, 255, 255, 0.55); pointer-events: none; }
  .playline { position: absolute; top: 0; bottom: 0; width: 4px; margin-left: -2px; background: var(--accent); opacity: 0.55; pointer-events: none; }
  .countin { position: absolute; top: 14px; transform: translateX(-50%); display: flex; gap: 10px; pointer-events: none; }
  .dot { width: 18px; height: 18px; border-radius: 50%; background: #dfe6f5; }
  .dot.on { background: var(--accent); }
  .marks { pointer-events: none; }
  /* keys as played: wrong (red, with its accidental) or right but off time (amber, with a line back to the written note) */
  .strip :global(.pm-wrong) { fill: var(--wrong); stroke: var(--wrong); }
  .strip :global(.pm-timing) { fill: var(--late); stroke: var(--late); }
  .strip :global(:is(.pm-wrong, .pm-timing)) { animation: mark-in 0.15s ease-out; pointer-events: none; }
  .strip :global(:is(.pm-wrong, .pm-timing) line) { stroke-width: 1.6; }
  .strip :global(:is(.pm-wrong, .pm-timing) ellipse) { stroke: #fff; stroke-width: 1.2; }
  .strip :global(.pm-wrong text) { stroke: none; font-weight: 700; }
  .strip :global(.pm-timing .pm-offset) { stroke-width: 2.5; stroke-dasharray: 3 2; }
  @keyframes mark-in { from { opacity: 0; } }
  .message { position: absolute; left: 50%; bottom: 18px; transform: translateX(-50%); background: #fff4d6; border: 1px solid #efd58a; border-radius: 12px; padding: 10px 16px; }
  .message.error { background: #fde8e6; border-color: #f0b3ac; }
  .message.stop-notice { max-width: 80%; text-align: center; font-weight: 700; }
  .octave-hint {
    position: absolute; left: 50%; top: 10px; transform: translateX(-50%); max-width: 80%; text-align: center;
    background: #fff4d6; border: 1px solid #efd58a; border-radius: 12px; padding: 8px 16px; font-weight: 700;
  }
  .result {
    position: absolute; left: 50%; top: 50%; transform: translate(-50%, -50%);
    display: flex; flex-direction: column; max-height: calc(100% - 16px); width: min(720px, calc(100% - 24px));
    background: var(--panel); border: 1px solid var(--line); border-radius: 18px; padding: 14px 24px 16px;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.12); text-align: center;
  }
  .result-body { flex: 1 1 auto; min-height: 0; overflow: auto; touch-action: pan-y; }
  .result h2 { margin: 0 0 6px; }
  .result p { margin: 5px 0; }
  .meaning { font-weight: 650; }
  .earned { display: grid; grid-template-columns: repeat(auto-fit, minmax(260px, 1fr)); gap: 6px; margin: 8px 0 4px; animation: earn 0.4s ease-out; }
  .earned .added { grid-column: 1 / -1; }
  .win { display: flex; align-items: center; gap: 10px; background: #f6f4ee; border-radius: 12px; padding: 5px 12px; text-align: left; }
  .win b { white-space: nowrap; }
  .win span:last-child { color: var(--muted); font-weight: 650; }
  .mark { flex: 0 0 34px; height: 34px; border-radius: 50%; display: grid; place-items: center; color: #fff; font-weight: 800; font-size: 18px; }
  .mark.passed { background: var(--ok); }
  .mark.mastered { background: #f2b01e; }
  .mark.best { background: #fff3cc; color: #c98a00; font-size: 22px; }
  .added { color: #8a6200; font-weight: 700; }
  @keyframes earn { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
  .detail { color: var(--muted); }
  .chip { display: inline-block; background: #eef3fd; border: 1px solid #cfdcf6; border-radius: 999px; padding: 2px 12px; font-size: 15px; }
  .hint { color: var(--muted); font-size: 15px; }
  .aids { display: flex; flex-wrap: wrap; justify-content: center; align-items: center; gap: 4px 10px; }
  .loopnote {
    position: absolute; right: 18px; bottom: 16px; background: var(--panel); border: 1px solid var(--line);
    border-radius: 12px; padding: 8px 14px; font-weight: 650; box-shadow: 0 4px 14px rgba(0, 0, 0, 0.1); pointer-events: none;
  }
  .loopbars { background: #ecebe6; display: flex; align-items: center; padding: 0 8px; font-weight: 650; min-width: 104px; justify-content: center; }
  .hands { min-width: 118px; }
  .muted { color: var(--muted); }
  .row { flex: 0 0 auto; display: flex; gap: 12px; justify-content: center; margin-top: 10px; }
  .row button.ready {
    background: #dde8fb; color: var(--accent); outline: 3px dashed var(--accent); outline-offset: -6px;
    animation: ready 1.2s ease-in-out infinite;
  }
  .choices { flex: 0 0 auto; display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px; margin-top: 10px; }
  .small { font-size: 14px; margin: 4px 0 0; }
  .controls {
    flex: 0 0 auto; display: flex; flex-wrap: wrap; align-items: center; gap: 7px;
    padding: 10px 10px; background: var(--panel); border-top: 1px solid var(--line); border-bottom: 1px solid var(--line);
  }
  .modes button { min-width: 100px; }
  .modes button.ready {
    background: #dde8fb; color: var(--accent); outline: 3px dashed var(--accent); outline-offset: -6px;
    animation: ready 1.2s ease-in-out infinite;
  }
  @keyframes ready { 50% { outline-color: transparent; } }
  .controls > button { padding: 8px 13px; }
  .restart { width: 34px; height: 34px; display: block; fill: none; stroke: currentColor; stroke-width: 2.6; stroke-linecap: round; stroke-linejoin: round; }
  .seg { display: flex; border-radius: 12px; overflow: hidden; }
  .seg button { border-radius: 0; background: #ecebe6; color: var(--fg); padding: 8px 11px; }
  .seg button.sel { background: var(--accent); color: var(--accent-fg); }
  .keys { position: relative; flex: 0 0 28%; min-height: 150px; background: #2a2a2e; margin: 0 10px 10px; }
  .sheet {
    position: fixed; left: 50%; top: var(--deadzone); transform: translateX(-50%);
    width: min(820px, 96vw); max-height: calc(100% - var(--deadzone) - 16px); overflow: auto;
    background: var(--panel); border: 1px solid var(--line); border-radius: 16px; padding: 14px 20px 20px;
    box-shadow: 0 10px 30px rgba(0, 0, 0, 0.18); z-index: 10; touch-action: pan-y;
  }
  .sheet-head { display: flex; justify-content: space-between; align-items: center; }
  .sheet-head h2 { margin: 0; font-size: 20px; }
  .backdrop { position: fixed; inset: 0; z-index: 9; }
  .helpers { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 18px; margin: 10px 0; padding: 10px 12px; background: #f7f5f0; border-radius: 12px; }
  .helpers label { display: flex; align-items: center; gap: 6px; }
  .helpers input { width: 22px; height: 22px; }
  .helpers .small { margin: 0; }
  .improve { margin: 10px 0; padding: 10px 12px; background: #f7f5f0; border-radius: 12px; }
  .improve p { margin: 4px 0; }
  .improve label { display: block; margin-bottom: 6px; }
  .improve textarea { width: 100%; box-sizing: border-box; font: inherit; padding: 8px 10px; border-radius: 10px; border: 1px solid var(--line); margin-bottom: 8px; }
  .grid { display: grid; grid-template-columns: 190px 1fr; gap: 10px 16px; align-items: center; margin-top: 10px; }
  .sel { outline: 3px solid var(--accent); }
  .mono { font: 14px/1.4 ui-monospace, Menlo, monospace; }
</style>
