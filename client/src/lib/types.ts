// Content as written by tools/build_content.py: the arch §5 Arrangement notation plus piece metadata.

export type Hand = "R" | "L";
export type Preset = "100" | "90" | "75" | "50";
export const PRESETS: Preset[] = ["50", "75", "90", "100"];

export interface Spelled { step: string; alter: number; octave: number }

export interface Note {
  pitch: number;
  spelled: Spelled;
  start: number;       // beats (quarter notes) in the written score
  duration: number;
  staff: number;       // index into header.staves
  hand: Hand;
  voice: number;
  isMelody?: boolean;
  tieToNext?: boolean;
  finger?: number;
  fingerWritten?: boolean;     // the finger number was in the song's file, not generated (v0.58: Level 1 shows only these)
  fermata?: boolean;
  staccato?: boolean;          // a staccato dot: the app's piano plays it short (v0.58)
  accent?: boolean;            // an accent: the app's piano plays it louder (v0.58)
  tuplet?: [number, number];   // [actual, normal]: 3 in the time of 2 for a triplet
  velocity?: number;           // from the piece's dynamic marks: how hard the app's piano plays it
}

/** A grace note: drawn before the note it leads into, never scored or counted. */
export interface Grace { pitch: number; spelled: Spelled; start: number; staff: number; voice: number; hand: Hand; slash: boolean; order: number }

export interface Measure {
  number: number;
  start: number;
  duration: number;
  keySig?: number;
  timeSig?: string;
  repeatStart?: boolean;
  repeatEnd?: boolean;
  volta?: number[];
  clefs?: Record<string, "treble" | "bass">;   // clef changes at the start of this bar, by staff
}

export interface Lyric { note: number; verse: number; text: string; syllabic: string }

export interface Notation {
  header: {
    keySig: number;
    timeSig: string;
    barLength: number;
    tempo: number;
    pickupBeats: number;
    range: [number, number];
    staves: ("treble" | "bass")[];
    letters?: boolean;   // a pre-staff piece (Level 0 Units 1 to 3): each note shows its letter name under the head
  };
  measures: Measure[];
  notes: Note[];
  lyrics: Lyric[];
  chordSymbols: { beat: number; symbol: string; derived?: boolean }[];
  graces?: Grace[];
  dynamics?: { beat: number; mark: string }[];    // dynamic marks (f, mf, p...) from a written beat
  slurs?: { from: number; to: number }[];          // a slur from one note to another (indices into notes, v0.58)
  pedal?: { start: number; end: number }[];        // the damper pedal down to up, in written beats (v0.58)
  marks?: { beat: number; text: string }[];        // words of expression (rit., grow louder) from a written beat (v0.58)
  playbackOrder: { measure: number; verse: number; pass?: number }[];
  phrases: number[];   // phrase start beats on the playback timeline
  length: number;      // playback length in beats
}

export interface StemFile { url: string; bytes: number }

export interface Media {
  engine: string;
  take: string;
  padBeats: number;    // stem time 0 is this many beats before playback beat 0 (the muted lead-in)
  bpm: number;
  // either stem is optional: an instrumental backing (a FluidSynth render, say) has only accompaniment,
  // a curriculum song's vocal has no backing (the app's own piano plays the music)
  presets: Partial<Record<Preset, { ratio: number; vocals?: StemFile; accompaniment?: StemFile }>>;
  check?: {
    notesOnPitch: number;
    wordsOff: number;
    firstWordSung: boolean;
    wordStretches: string[];
    melodyStretches: string[];
  } | null;
}

/** A generated drill (arch §8.9): served by the piano server for one student. */
export interface DrillInfo {
  kind: string;               // reading, rhythm, scale…
  patternId?: string;         // the error pattern it remedies (§8.8)
  anyKey?: number;            // rhythm tapping: any key counts as this pitch; only timing matters
}

export interface Piece {
  id: string;
  title: string;
  composer?: string;
  kind: "song" | "drill";
  drill?: DrillInfo;
  genre?: string;
  level?: string;
  hands: "R" | "L" | "RL";
  skillId?: string | null;
  contentVersion?: string;
  keyboardSize?: 61 | 88;
  notation: Notation;
  media: Media | null;
  /** The parent's choice of helpers on this song's staff, for every child (v0.29); null = the default */
  display?: { fingers: boolean | null; letters: boolean | null };
}

export interface PieceSummary {
  id: string;
  title: string;
  composer?: string;
  kind: string;
  hands: "R" | "L" | "RL";
  skillId?: string | null;
  tempo: number;
  timeSig: string;
  measures: number;
  beats?: number;
  phrases?: number;
  requiredSkills?: string[];
  featuredSkills?: string[];
  mapPoint?: number | null;
  skillMeasures?: Record<string, number[]>;
  beyondMap?: string[];               // what no skill in the map covers yet (song analysis, §6.8)
  keyboardSize?: 61 | 88;
  level?: string;
  genre?: string;
  song?: string;                      // the song this is an arrangement of (several arrangements share it)
  songTitle?: string;
  version?: string | null;            // e.g. "Beginner", when a song has several arrangements
  hasMedia: boolean;
  words?: string;                     // its lyrics, verse after verse, for the library search (v0.35)
  new?: boolean;                      // approved in the last 14 days (the "New" badge)
  approvedAt?: string;
}

export interface Skill {
  id: string;
  name: string;
  sequence: number;
  track: string;
  staff: string;
  prerequisites: string[];
  description?: string;
  pieces?: string[];                               // its practice pieces: the songs in its Journey bubble
  featuring?: string[];                            // every piece the song analysis says features it
  requiredCapabilities?: string[];
  passNeeds?: string[];                            // the scorers its pass also needs 3 stars from (§7.7, v0.50)
  conceptLesson?: boolean;
  unit?: string;                                   // our own grouping, "Unit 3 · Naming the White Keys"
  map: string;
  level: string;
  placeholder: boolean;
}

export interface SkillMap {
  contentVersion?: string;
  placeholder: boolean;
  maps: { map: string; level: string; file: string }[];
  skills: Skill[];
}
