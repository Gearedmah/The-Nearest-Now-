# The triangle with I at the center: predictions, written before any run (29 Dec 2026)

Sean's shape: WAS, IS and WILL BE are the corners of a triangle, all running at
once, WAS to IS, IS to WILL BE, WILL BE to WAS. A center dot, the persistent
node of I, joins them, and any corner can reach any corner through it, itself
included. (The earlier WAS = IS test stays a miss; its marks don't change.)

    corner'  = ½ S(corner before it, one side ago) + ½ S(I, one spoke ago) − drain · corner
    I'       = r · (average of the three corners, one spoke ago − I)

One side takes T; a spoke takes T/√3, from the triangle's own geometry (so
through the center is 1.15 sides). S is the overload rule, x/(1+|x|^n).
300 random settings: drain 0.05 to 0.5, T 0.5 to 30, n 2 to 10, r 0.05 to 0.5.

## Readings I took where the description is open

- **One-way arrows.** Each corner is fed only by the one before it. The old triad
  also had the next corner pushing back; that is left out (tried separately).
- **WILL BE is a corner like the others**, not a running count as in was_is.py
  (there it never looked ahead or drained). All three drain alike.
- **I is persistent**: it is not drained by time. It keeps a running memory of
  what the corners send and moves toward it at rate r.
- **Half and half**: half of a corner's feed by the side, half through I. The
  total is the same as with no center, so a difference is the route, not strength.

## Pass marks (overload version; from both of two starts)

1. At least 30 of 300 never repeat, from each start. (Same bar as last time.)
2. At least half of the first start's settings do it from the second too.
3. None runs away, and under 30 go to rest.
4. With the delays taken out, none never repeats.
5. **Three stay three**: in at least half of the never-repeating settings the
   corners stay different (spread over 1% of size). If they merge, the triangle
   has turned into a single point and is not doing anything.
6. **The center earns its place**: at least 20 more never-repeating settings
   with I than with the plain ring, from each start.

## What I expect

- 1 to 4 pass. This is a loop with delay and overload, known to do this, so 1 is
  weaker evidence than it looks. 4 is not free this time: four parts could do it.
- 5: a coin toss. 6: fails. An averaging center should calm things, not stir them.
- Center only shares (no overload at I, still at the sides): less that is new.
- Everything only shares, nothing gained: fades to one flat, equal level. (The
  other chat's prediction; I agree, since it is linear and loses nothing.)
- Levels off instead of overloads: nothing new.
- With the old push-back added: no guess.

No setting, range or cut will be changed after seeing results. About this model,
not the physical world.
