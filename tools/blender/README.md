# Blender character pipeline

Turns a Blender character rig (e.g. Blender Studio's Rain or Snow, CC-BY) into a game-ready GLB for three.js.

    B=~/Applications/Blender.app/Contents/MacOS/Blender
    $B -b --disable-autoexec rig.blend --python inspect.py            # what's in the file
    $B -b --disable-autoexec rig.blend --python materials.py          # what drives each material's colour
    $B -b --disable-autoexec rig.blend --python export_rig.py -- out.glb RIG-name _nomask eyes_viewport cornea eye_dots
    python3 fix_glb.py out.glb game.glb                                # drop texture slots whose image failed to export

export_rig.py keeps only the deforming bones, drops Blender-only deformers (lattices, smoothing, subdivision, masks),
applies mirror modifiers, and bakes every material's final colour into a plain texture (bake_colors.py) so the colours
survive export. Tiled (UDIM) skin textures are written next to the export as bake-<name>/BAKE-*.100N.png; the loader
attaches them to the matching body.100N materials.

Credit when used: "Rain Rig (CC) Blender Foundation | studio.blender.org" (likewise for Snow).

## A bare realistic body, and its clothes sewn to the model sheet (MPFB, MakeHuman CC0)

    $B -b --python make_body.py -- thea ../../public/play/assets/bare/thea.glb      # (or mikon) body, web-ready (WebP, sparse shape keys)
    $B -b --python sew.py -- thea body.glb pose.json thea_sim.blend [preview]        # cut, pin, simulate: one bake per garment
    $B -b thea_sim.blend --python finish_cloth.py -- thea ../../public/play/assets/bare/thea_cloth.glb --poses poses.json

make_body.py builds the body from the character's model sheet (docs/model-sheets.md): shape, skin, eyes, brows, lashes,
teeth, tongue, hair, the game-engine skeleton, and blink and mouth shape keys made from MakeHuman's expression units,
named as the Rocketbox faces are. The trunk and limbs are thinned (the face and fingers kept) to fit the 35k budget.
sew.py cuts each garment from the sheet's flat panels, starts it as the sewn tube (or the veil over the head) at the
pattern's own lengths, carries the pins (brooches, belt, straps, crown) to the body, and simulates it standing, then
sitting down into the game's seated pose (pose.json: bone matrices read from the look-dev page). --keep and --reuse
take an earlier run's result instead of simulating again. finish_cloth.py cleans each garment up, keeps it out of the
way of the arms in the game's clips (poses.json), binds it to the skeleton by nearest-skin weights, carries the seated
drape back to the rest pose, adds the straps, belt and sheer sleeves, and exports one skinned GLB.
The game loads both with ?bare (prepareBare and prepareCloth in toon.js, wearSewn in people.js).
Credit: "MakeHuman (CC0, made with MPFB)". pack_bare.mjs (gltf-transform) is the older packing step, no longer needed.
