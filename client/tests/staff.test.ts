import { describe, expect, it } from "vitest";
import { beatAt, helpersFor, xAt } from "../src/lib/staff";
import type { Piece } from "../src/lib/types";

describe("Dragging the staff (v0.33)", () => {
  const map: [number, number][] = [[0, 100], [1, 160], [1.5, 175], [4, 300], [8, 520]];

  it("finds the beat at a staff position: xAt the other way round", () => {
    for (const b of [-2, -0.5, 0, 0.3, 1, 1.2, 2.75, 4, 6.1, 8]) expect(beatAt(map, xAt(map, b))).toBeCloseTo(b, 6);
  });

  it("stops at the end of the piece", () => {
    expect(beatAt(map, 900)).toBe(8);
  });
});

describe("Finger numbers by level (v0.58)", () => {
  const piece = (level: string, fingers: boolean | null | undefined) => ({
    level, display: fingers === undefined ? undefined : { fingers, letters: null },
    notation: { notes: [{ spelled: { step: "C", alter: 0, octave: 4 } }], header: {} },
  }) as unknown as Piece;

  it("shows every finger number in Level 0 songs", () => {
    expect(helpersFor(piece("Level 0", null))).toMatchObject({ fingers: true, writtenFingers: false });
  });

  it("shows only the song file's own finger numbers from Level 1, when the parent made no choice", () => {
    expect(helpersFor(piece("Level 1", null))).toMatchObject({ fingers: false, writtenFingers: true });
    expect(helpersFor(piece("Level 1", undefined))).toMatchObject({ fingers: false, writtenFingers: true });
  });

  it("follows the parent's choice for the song", () => {
    expect(helpersFor(piece("Level 1", true))).toMatchObject({ fingers: true, writtenFingers: false });
    expect(helpersFor(piece("Level 1", false))).toMatchObject({ fingers: false, writtenFingers: false });
  });
});
