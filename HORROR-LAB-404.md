# HORROR LAB 404 — playable integration demonstrator

Short first-person greybox horror scenario. Find the brass key, decide whether to listen to the whisper, unlock the gate, fight the entity, reach the green exit. Uses all 14 framework components: physics player/cameras, health, inventory, sanity, quests, combat, enemy state policy, save, dialogue, door state, atmosphere, horror parameters, HUD and audio mix. Procedural geometry, fog and quiet original drone; no external assets. No rainfall renderer, complex navigation, animation, artistic certification or full campaign. Enemy has simple direct chase after gate; no pathfinding. Save stores checkpoint stage and player resources, not exact position or enemy partial health; load intentionally resets encounter before defeat. Use F5/F9. WASD/arrows, mouse, E, F, 1/2, V, Esc. Headless checks exercise actual scene actions, ray queries and checkpoint restoration using scripted positions; not human physical input. 15 checks required with marker; no claims before CI. 

    python studio.py framework lab ./HorrorLab "Horror Lab 404"
    python godot_framework.py lab-smoke ./HorrorLab --trust-game
    python studio.py build404 configure ./HorrorLab
    python godot_build.py export ./HorrorLab ./HorrorLabWin windows --trust-game

Also available via Godot Command Center. Open project.godot in Godot and F5. Godot and export templates separately required. No automatic release. Existing starter remains unchanged. 
