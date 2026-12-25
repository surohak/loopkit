---
name: design
description: Decide the look and the screens before building - brand words, rendered options to pick from, colour, type and spacing tokens, a screen list and one reference screen. Use for "design the app", "what should it look like", "screens", "UI direction", "theme", "make it look good", or before building any user interface.
---

# design

Settles the look once, so screens built later match each other instead of each
being invented.

`KIT` below means `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/kit.py"`.

## Reads

The state file (key given, `launch` under `go`): `## Goal`, `## Done means`,
`## Decided - no`, `## Owner list` (how bold, sites they like). Also
`.loopkit/notes/design.md` if any, and the stack profile
(`.loopkit/stack.md`, else
`${CLAUDE_PLUGIN_ROOT}/stacks/<stack.profile>.md`) for the component library and
token format. No screens at all (an API, a command line tool): say so and go to
`/loopkit:plan`.

## Steps

1. `KIT stage set design`. **Existing look?** Tokens or components already in the
   project are the design. Write them down in the notes, add only what is
   missing, and change nothing the owner did not ask to change.
2. **How bold, asked first** (from the owner list if already answered), then
   **brand words:** three or four that would change a choice ("calm, dense,
   precise"), plus one thing it must not look like. Under `go` and
   not answered: take your recommendation, write `Decided:`.
3. **Screen list.** Each screen: name, its one job, its main action, how a user
   gets there. A screen with two jobs is two screens, or one job too many.
   Include empty, loading and error states: that is where new products look broken.
4. **Tokens** in the stack's own format (theme file, CSS variables): colours with
   a role each (background, text, muted, primary, danger), one or two typefaces
   with a size scale, a spacing step, corner radius. Components use token names,
   never raw values, so one edit changes the whole product.
5. **Taste choice.** Show 3-5 rendered options that differ in structure and idea
   (layout, navigation, the concept of the hero), not only in colour and type, on
   one private page with your recommendation, and ask which. One question, one
   time. Keep the other options until the picked one is live. Under `go`, do not
   wait: take your recommendation, write `Decided:` and a row under
   `## Review later`. An existing look or a clear direction skips this.
6. **Reference screen first.** Build the most used screen, at phone width first,
   then wider. Use the profile's component library; write a new component only
   when none fits. Pages share one layout shell; never a new layout per page.
   It shows made-up data: no server code or API yet, `build` wires it.
7. **Look at it** at about 375 and 1440 px wide, in a browser if you have one,
   and apply the floor below. Run the dev server as the profile's "Look at it
   locally" says (background, 60-second wait, stop it and its children). After the
   first run, check `AGENTS.md` and `CLAUDE.md` still hold the kit's rules.
   No browser: say "not looked at".
8. **Compare with the pick.** Once the picked design is built and deployed, set it
   beside the live page at phone and desktop width, in both themes, icons
   included, and fix the drift. `ship` does this in its live look.

## Public pages

Each public page gets its own hero and pictures, named in the Done means, because
a page left to chance ships as text on a blank box. Pictures are honest: a
generated example is labelled, and no real business or person appears.

## Accessibility floor

- Body text contrast at least 4.5:1, large text 3:1, muted text included. Test
  it by script on every background, both themes, and look at numerals and prices
  in the chosen font: a ratio does not show a digit that reads badly.
- Touch targets at least 44 by 44 px on a phone.
- Every control shows a focus ring and works by keyboard.
- Every input has a label; an icon-only button has an accessible name.
- No sideways scroll at phone width; nothing reachable only by hover.
- Meaning is never carried by colour alone.

A miss on the floor is fixed now, not listed for later.

## Words on screen

Buttons say the action ("Save note"). Cut text that only describes the interface.
Error messages say what happened and what to do.

## Writes

- `.loopkit/notes/design.md`: brand words, where the tokens live, the screen
  table, shared components, the reference screen's path, the floor.
- The token file and the reference screen in the code.
- State file: `## Decided` (the look), `## Position`, `## Review later` for
  choices you made that the owner may want to change.

## Next

`/loopkit:plan`. Later screens copy the reference screen.

## Ask the owner

Only how bold and the pick (steps 2 and 5) and anything that costs money (paid fonts, images,
icons). Spacing, shades and component choices are yours. Never use a real
person's photo or another company's logo as filler.
