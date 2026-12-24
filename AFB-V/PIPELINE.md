# AFB — Player Pipeline (Hi3D → recolorable kits → rigged in-game)

**Source:** Captain, 2026-12-24. Design directive for building real in-game football players.
**Principle:** NOT 32 unique models / unique faces. One neutral mesh, recolored per team.

## Design approach

| Piece | What to generate | Why |
|-------|------------------|-----|
| 1 body | Neutral male football player, average pro build | One mesh to rig once |
| Optional variants | Slim (DB/WR), bulky (OL/DL), kicker | Same skeleton if proportions stay close |
| Texture | White/gray uniform + clean UVs | Game tints jersey/helmet/pants per team |
| Avoid | Team logos, real NFL marks, busy camo, unique face per team | Breaks recoloring + licensing |

- AFB-V code already treats players as role + team colors (`TEAMS[].a/b`).
  A gray hero mesh + color multiply matches that.

## Master Hi3D prompt (generic, recolor-friendly)

> Single American football player character, game-ready stylized realistic, neutral generic
> athlete not a celebrity. Standing A-pose or T-pose, feet flat, arms slightly out, fingers open,
> neutral face, eyes forward. Proportions for realtime game: athletic male, ~6'1", balanced muscle,
> not bodybuilder. Wear full pads look under jersey, standard NFL-style kit but BLANK: solid light
> gray jersey, solid medium gray pants, white socks, generic gray cleats, smooth gray helmet with
> dark visor, no logos, no numbers, no stripes, no brand marks, no team emblems. Clean topology
> intent, single mesh character preferred, minimal separate parts. Neutral studio lighting, plain
> gray background, full body visible head to toe, no cutting, no action pose, no ball in hands.
> Style consistent with sports video game character, symmetrical, centered, ready for UV and rigging.

**Negative / avoid list (if Hi3D has a negative box):**
team logo, NFL shield, Nike, Adidas, real player likeness, celebrity face, asymmetric armor, cape,
sci-fi, cartoon proportions, sitting, running, kneeling, missing limbs, extra fingers, helmet fusion
to neck, text, watermark, crowd, stadium

## Variant prompts (same blank kit, swap the build line only)

- **Skill (WR / DB / RB):** Lean athletic build, longer legs, lighter upper body, still padded
  football uniform, blank gray kit, A-pose…
- **Big men (OL / DL):** Heavy powerful build, wider shoulders and torso, thick legs, still realistic
  football pads under blank gray jersey, A-pose…
- **QB / hybrid (default):** keep the master prompt as-is.
- **Ball carrier prop (separate, NOT fused):** "American football ball only, brown leather, no hands,
  isolated, centered, game asset." Parent in-engine; don't generate "player holding ball" as base mesh.

## Recoloring in game — material slots, not 32 models

1. Helmet → team primary or secondary
2. Jersey → primary
3. Pants → secondary or primary
4. Socks / cleats → fixed or dark
5. Skin → fixed albedo (NEVER team-tint)
6. Visor / gloves → dark plastic

- Three.js: separate materials (or one atlas with tint masks).
- Existing "home wears a, away may wear b when same club" maps cleanly to jersey/helmet tints.
- Texture tip: ask Hi3D for **blank gray cloth** so `material.color.set(teamHex)` works.
  (If tool bakes dark folds, tint still works; if it bakes red/blue cloth, tint = muddy.)

## Rigging path (non-rigger friendly)

- **Step A** — clean mesh from Hi3D: A-pose or T-pose (required for auto-riggers), one character,
  full body, helmet on. Export GLB/GLTF or FBX if available.

### Step B — Auto-rig (Mixamo is the first stop)

| Tool | Notes |
|------|-------|
| [Mixamo](https://www.mixamo.com) | Upload char → Auto-Rigger → download FBX with skin. Free w/ Adobe account. **Best first stop.** |
| Ready Player Me / similar | More avatar-oriented; less ideal for helmeted football. |
| Blender + Rigify | More control, steeper learning curve. |

**Mixamo checklist:**
1. Upload OBJ/FBX from Hi3D.
2. Place markers (chin, wrists, elbows, knees, groin).
3. Auto-rig.
4. Download FBX, 30 fps, without extra mixamo anims first (or with a basic Idle).
5. Later: add Idle, Run, Jog, Jump if wanted. AFB-V currently moves "billboard/box men", so even a
   skinned idle + root motion from code is a big upgrade.

### Step C — Into the game
- Load GLTF/GLB with Three.js `GLTFLoader`.
- One shared skeleton/geometry for all 22 players.
- Per instance: position from `p.x/p.y/p.z`, tint materials by `TEAMS[side]`.
- Jersey number: decal/canvas texture on chest (we already do canvas numbers in R3D) — don't bake
  numbers into the Hi3D mesh.

### Step D — What "rigged" means (one sentence)
A skeleton (bones) is inside the mesh; skin weights say which bone moves which vertices; the game
rotates bones (or plays animations) so arms/legs bend instead of the whole player sliding like a
chess piece.

## Prompts optimized for Mixamo success

Add this sentence to every Hi3D player prompt:
> Strict T-pose or A-pose, feet separated shoulder width, arms horizontal or 40 degrees down, no
> crossed limbs, no helmet intersecting shoulders, clear crotch and armpit gaps for auto-rigging,
> single character only.

## "Set of five" pack (same style, blank gray kit)

1. Default QB/hybrid (master)
2. Lean skill
3. Heavy lineman
4. Same default, helmet dark visor slightly different (only if variety needed)
5. Optional: no-helmet head (celebrations only) — otherwise skip; AFB always helmets

Keep ONE successful Mixamo rig as the canonical skeleton; only change body textures/meshes if they
still fit that skeleton (similar limb length).

## Hero prompt (polished)

> Game-ready American football player, single generic male athlete, no likeness. T-pose, full body,
> centered, plain backdrop. Athletic build with visible shoulder pads under jersey. Blank recolor kit:
> pale gray jersey, medium gray pants, gray helmet, dark visor, white socks, simple cleats. Zero
> logos, zero numbers, zero stripes, zero brands. Symmetrical, clean silhouette, sports video game
> character art, neutral face, mouth closed. Realtime friendly forms, not ultra-high-poly scan.
> Studio soft light, no stadium, no other people, no football in hands.

## Practical order of work

1. Generate one blank gray T-pose player in Hi3D.
2. Auto-rig in Mixamo, download FBX/GLB.
3. Drop into a tiny Three.js test: load model, `scene.add`, tint jersey material.
4. Only then generate lean/heavy variants.
5. Wire into AFB-V `syncMen` as a mesh instead of boxes when ready.

## Open / to confirm
- Whether the actual stadium/player GLB file is still coming separately, or I generate the gray hero
  mesh via Hi3D first.
