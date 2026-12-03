# HUSKY HAVOC
## Master Engineering & Product Development Specification

**Project:** Husky Havoc  
**Product type:** Native Windows desktop companion  
**Primary platform:** Windows 10 and Windows 11  
**Visual identity:** Premium, detailed Siberian Husky pixel art  
**Primary objective:** Create an autonomous, expressive desktop companion that inhabits the edges of the user's screen, performs spontaneous stunts and behaves like a living virtual pet.

---

# 1. YOUR ROLE

Act as a senior Windows desktop engineer, software architect, game-animation engineer, pixel-art technical director and QA engineer.

Your responsibility is to design, implement, test and deliver a complete desktop application.

Do not approach this as a simple animated widget.

This is a desktop companion with five interconnected engineering systems:

1. Windows desktop integration.
2. Character rendering and animation.
3. Physics and screen-edge navigation.
4. Autonomous behaviour and personality.
5. Settings, configuration and application lifecycle.

All five systems must work together without compromising the stability or usability of the application.

**Engineering philosophy:**

- Quality over quantity.
- Working software over impressive-looking mockups.
- Genuine animation over artificial sprite transformations.
- Modular architecture over tightly coupled code.
- Measurable performance over unverified claims.
- Autonomous implementation with transparent progress reporting.

# 2. INITIAL PROJECT AUDIT

Before writing or modifying code:

1. Inspect the current working directory.
2. Determine whether Husky Havoc already exists.
3. Inspect the installed Python version, dependencies and available development tools.
4. Identify existing source files, assets and project configuration.
5. Determine whether image-generation or sprite-production tools are available.
6. Identify existing functionality that must be preserved.
7. Determine the most appropriate architecture for the actual environment.

If the workspace already contains an implementation, extend it rather than replacing it.

If no project exists, create a dedicated `husky-havoc` project directory.

Do not modify unrelated repositories, global settings or system configurations.

Create the following documentation early:

- `README.md`
- `ROADMAP.md`
- `ARCHITECTURE.md`
- `CHANGELOG.md`
- `ASSET_GUIDELINES.md`

Document architectural decisions and explain why the selected technology is appropriate.

# 3. TECHNOLOGY AND ARCHITECTURE

Prefer a lightweight Windows-native architecture.

Evaluate:

- Python 3.11+
- PySide6
- Native Win32 integration
- Pillow for image processing
- NumPy where useful for asset processing
- PyInstaller for standalone packaging

You may recommend an alternative if it offers a substantial technical advantage.

Do not introduce unnecessary dependencies.

Organize the application into independent modules:

- Desktop overlay.
- Windows integration.
- Monitor management.
- Character model.
- Animation controller.
- Sprite renderer.
- Physics engine.
- Edge navigation.
- Autonomous behaviour engine.
- Personality system.
- Interaction controller.
- Settings management.
- System tray.
- Asset management.

The animation engine must not directly control Windows window-management logic.

The behaviour engine must not directly manipulate sprite files.

Physics, rendering, behaviour and desktop integration must communicate through well-defined interfaces.

Use a data-driven animation manifest so new animations can be introduced without rewriting the core engine.

# 4. PRODUCT EXPERIENCE

The Husky must appear to inhabit the physical boundaries of the user's desktop.

It should not behave like a conventional application window.

The companion should:

- Walk along the Windows taskbar.
- Sprint across the bottom of the screen.
- Move along vertical screen boundaries.
- Peek around screen corners.
- Hang from the upper screen edge.
- Climb and descend screen boundaries.
- Jump between supported surfaces.
- Perform spontaneous acrobatic stunts.
- Occasionally enter the visible desktop.
- Return naturally to the screen edges.
- Rest and sleep in screen corners.

It should feel spontaneous rather than follow a repetitive animation loop.

The companion must never interfere with normal computer activities.

# 5. CHARACTER ART DIRECTION

This is one of the highest-priority aspects of the entire product.

Create an original Siberian Husky with a recognisable and consistent appearance.

## Character identity

- Black, charcoal, silver and white fur.
- Bright icy-blue almond-shaped eyes.
- Distinctive Siberian Husky facial mask.
- Naturally proportioned canine anatomy.
- Expressive pointed ears.
- Detailed muzzle and nose.
- Dense neck ruff.
- Thick fluffy curled tail.
- Anatomically plausible paws and legs.
- Detailed facial markings.
- Expressive eyebrows and eye movement.

The character must unmistakably resemble a Siberian Husky, not a generic wolf or cartoon dog.

## Art style

Premium, handcrafted, 32-bit-inspired pixel art with the sophistication of a professionally developed indie game.

Avoid:

- Crude geometric shapes.
- Generic emoji characters.
- Oversimplified anatomy.
- Flat monochromatic fur.
- Artificially pixelated photographs.
- Excessive outlines.
- Repeated static sprites.
- Inconsistent character proportions.

## Resolution architecture

Use:

| Asset type | Target resolution |
|---|---:|
| Master character artwork | 512×512 |
| Standard character sprites | 256×256 |
| Extended stunt canvases | 384×384 |
| Default desktop display | 128px |
| Adjustable display range | 64–256px |

Use transparent RGBA PNG assets.

Preserve crisp rendering through appropriate nearest-neighbour scaling and integer scaling where practical.

Do not sacrifice facial readability at smaller display sizes.

# 6. CHARACTER ARTWORK PRODUCTION PIPELINE

Do not begin generating dozens of animation frames before establishing a consistent character.

First create a canonical character reference sheet.

It must contain:

- Front view.
- Side view.
- Rear view.
- Three-quarter view.
- Facial close-up.
- Resting pose.
- Standing pose.
- Running pose.
- Jumping pose.

Establish a consistent colour palette, lighting direction, anatomy and proportions.

If image-generation tools are available, use them to produce consistent artwork and animation references.

If unavailable, identify a suitable local asset-production workflow.

Do not assume that the coding agent can automatically produce professional artwork.

Never claim generated artwork is complete merely because a sprite sheet has been exported.

Create a repeatable asset pipeline:

1. Character reference creation.
2. Pose and keyframe creation.
3. Frame refinement.
4. Transparency cleanup.
5. Frame alignment.
6. Sprite sheet generation.
7. Animation preview.
8. Visual inspection.
9. Integration into the application.

Maintain a record of asset provenance and applicable licenses.

# 7. CHARACTER DETAIL AND EXPRESSIONS

Fur must have visible depth and texture.

Implement:

- Layered fur clusters.
- Silver-gray highlights.
- Charcoal dorsal fur.
- White chest and muzzle.
- Distinct cheek fluff.
- Directional fur patterns.
- Selective pixel dithering.
- Subtle ambient occlusion.
- Consistent rim lighting.
- Detailed tail fur.

Avoid random pixel noise.

Every visual detail must contribute to the character's anatomy, lighting or texture.

## Facial animation

Support:

- Natural blinking.
- Independent pupil movement.
- Cursor-directed gaze.
- Curious expressions.
- Sleepy half-closed eyes.
- Happy squinting.
- Suspicious side-eye.
- Confused head tilting.
- Playful open-mouth expressions.
- Panting.
- Yawning.
- Howling.
- Surprised expressions.
- Mildly annoyed expressions.
- Classic judgmental Husky stare.

Facial expressions should transition naturally.

## Secondary animation

The following should move independently where technically appropriate:

- Tail.
- Ears.
- Head.
- Chest during breathing.
- Facial features.
- Body and limbs.

Add subtle micro-animations even when the character is stationary:

- Ear twitching.
- Nose sniffing.
- Paw adjustments.
- Breathing.
- Weight shifting.
- Tail movement.
- Occasional blinking.

The Husky must feel alive even when doing absolutely nothing.

# 8. ANIMATION LIBRARY

Prioritise fifteen exceptionally polished core animations before expanding the library.

## Core movement

1. Idle breathing.
2. Walking.
3. Trotting.
4. Sprinting.
5. Turning around.
6. Jumping.
7. Falling.
8. Landing.

## Personality and resting

9. Sitting.
10. Sleeping.
11. Stretching.
12. Yawning.
13. Tail chasing.

## Acrobatic and desktop interactions

14. Backflip.
15. Screen-edge hanging.

After these are completed and validated, expand the animation library.

Additional animations should include:

- Front flip.
- Barrel roll.
- Cartwheel.
- Somersault.
- Superhero landing.
- Moonwalk.
- Breakdance.
- Wall bounce.
- Triple jump.
- Zoomies.
- Sneaking.
- Scratching.
- Paw licking.
- Play bow.
- Howling.
- Peek around corners.
- Climbing.
- Walking upside down.
- Dangling by paws.
- Losing grip and recovering.
- Cursor investigation.
- Playful running away.
- Petting reactions.
- Dizzy reactions.

Do not implement all stunts using simple rotation of an unchanged sprite.

Every complex animation should use unique, visually coherent frames.

## Animation principles

Apply:

- Anticipation.
- Follow-through.
- Overlapping motion.
- Natural movement arcs.
- Ease-in and ease-out.
- Squash and stretch.
- Weight transfer.
- Recovery poses.
- Secondary movement.
- Proper timing and spacing.

For major stunts, implement:

1. Preparation.
2. Anticipation.
3. Takeoff.
4. Main action.
5. Secondary motion.
6. Landing.
7. Recovery.
8. Personality-driven reaction.

For example, a backflip should show the Husky lowering its hindquarters, compressing its legs, jumping, rotating, extending its paws, landing, regaining balance and shaking its fur.

Do not substitute one standing sprite with mathematical rotation.

# 9. ANIMATION ENGINE

Implement a dedicated animation controller.

Each animation must define:

- Animation identifier.
- Frame paths.
- Frame durations.
- Loop behaviour.
- Anchor positions.
- Collision bounds.
- Transition conditions.
- Animation events.
- Interruptibility.
- Recovery animation.

Support:

- 12–24 FPS for ordinary character animations.
- Higher frame rates where appropriate for complex sequences.
- Rendering up to 60 FPS.

Rendering frequency and sprite animation frequency must be independently controlled.

Use caching and efficient frame management.

Provide an animation-preview tool that allows each completed animation to be played independently.

# 10. PHYSICS AND SCREEN NAVIGATION

Implement lightweight 2D physics.

Support:

- Gravity.
- Acceleration.
- Deceleration.
- Velocity.
- Momentum.
- Jump arcs.
- Landing detection.
- Surface attachment.
- Collision boundaries.
- Wall sliding.
- Screen-edge movement.
- Stunt trajectories.

Support four primary screen surfaces:

- Bottom.
- Left.
- Right.
- Top.

Use Windows work-area information and actual monitor geometry.

Do not hardcode screen resolutions.

Handle:

- Taskbar positioning.
- Auto-hidden taskbars.
- Multiple monitors.
- Mixed DPI scaling.
- Different monitor resolutions.
- Display changes.
- Monitor disconnection.
- Work-area changes.

Separate visual sprite bounds from physics collision bounds.

Prevent the character from becoming permanently trapped outside visible screen boundaries.

# 11. WINDOWS DESKTOP INTEGRATION

Create a transparent, frameless, always-on-top overlay.

Requirements:

- No conventional application window.
- No unnecessary taskbar entry.
- No keyboard focus stealing.
- Transparent background.
- Default mouse click-through behaviour.
- Optional interaction mode.
- Independent operation over wallpaper and other applications.
- Configurable fullscreen behaviour.

Investigate the appropriate Win32 window styles, hit testing, layered windows and Qt integration.

Normal desktop interaction must always remain possible.

Provide a reliable method of pausing, hiding and exiting the application.

Do not capture keystrokes, screenshots or private user activity.

# 12. AUTONOMOUS BEHAVIOUR ENGINE

Implement a finite-state machine or behaviour tree with weighted random action selection.

Suggested states:

- IDLE
- WALKING
- RUNNING
- RESTING
- SLEEPING
- PLAYING
- PEEKING
- CLIMBING
- HANGING
- JUMPING
- FALLING
- STUNT
- INTERACTING
- RECOVERING

The behaviour engine must make the character feel spontaneous.

Implement:

- Weighted action probabilities.
- Context-aware action selection.
- Individual action cooldowns.
- Recent-action history.
- Randomised animation durations.
- Smooth transitions.
- Interruptibility rules.
- Position-aware behaviour.
- Personality-dependent probabilities.
- Recovery rules.

Spontaneous activity intervals should vary approximately between 8 and 45 seconds, with occasional longer resting periods.

Avoid repeating the same animation consecutively.

Randomness must not override safety and valid movement constraints.

## Personality parameters

Maintain:

- Energy.
- Curiosity.
- Playfulness.
- Happiness.
- Sleepiness.
- Mischievousness.

These values should evolve gradually and influence action selection.

Do not make every personality parameter a decorative value. Each must have an observable influence on behaviour.

# 13. PERSONALITY PRESETS

Implement five presets.

**Chill Husky**
- Occasional walking.
- Sleeping.
- Stretching.
- Gentle exploration.

**Playful Husky**
- Frequent movement.
- Cursor investigation.
- Tail chasing.
- Occasional stunts.

**Chaotic Husky**
- Unexpected zoomies.
- Frequent acrobatics.
- Dramatic reactions.
- Unpredictable but controlled movements.

**Sleepy Husky**
- Frequent resting.
- Sleeping in corners.
- Slow movements.
- Occasional spontaneous wake-ups.

**Parkour Husky**
- Frequent edge traversal.
- Climbing.
- Hanging.
- Wall bounces.
- Acrobatic movements.

Default configuration:

- Personality: Chaotic Husky.
- Character size: 128px.
- Activity level: 65%.
- Stunt frequency: 80%.
- Cursor interaction: Enabled.
- Sound effects: Disabled.

Treat activity and stunt frequency as configurable behavioural influences, not guarantees of an action every interval.

# 14. CURSOR INTERACTION

Implement optional mouse interaction.

The Husky may:

- Follow the cursor with its eyes.
- Tilt its head.
- Investigate the cursor.
- React when approached.
- Respond to intentional petting.
- Run away playfully.
- React to being dragged.
- Become dizzy after spinning.
- Display small pixel hearts when happy.

Mouse interaction must be explicitly enabled when required.

Do not interfere with ordinary clicking, typing or application interaction.

# 15. VISUAL EFFECTS

Add tasteful pixel-art effects:

- Dust during sudden braking.
- Impact particles during landing.
- Small hearts during petting.
- Sleep symbols.
- Occasional snowflakes.
- Motion trails during fast stunts.
- Question marks.
- Pixel stars during dizzy reactions.

Effects must remain secondary to the character.

Avoid excessive particles, flashing effects or unnecessary screen coverage.

# 16. SETTINGS AND SYSTEM TRAY

Provide a polished system-tray interface.

Include:

- Pause/resume.
- Show/hide.
- Character size.
- Activity frequency.
- Stunt frequency.
- Animation speed.
- Personality.
- Cursor interaction.
- Monitor selection.
- Multi-monitor roaming.
- Screen-edge restrictions.
- Fullscreen detection.
- Quiet mode.
- Optional sound effects.
- Start with Windows (opt-in).
- Reset settings.
- Exit application.

Provide an animation-preview panel where users can manually preview completed animations.

Store preferences locally.

Settings must persist after restarting the application.

# 17. PERFORMANCE AND STABILITY

The application must be suitable for continuous background operation.

Targets:

- Rendering up to 60 FPS.
- Idle CPU usage below 1–2% where hardware permits.
- Memory consumption below 150 MB where practical.
- Adaptive rendering.
- Efficient sprite caching.
- Event-driven updates.
- No unnecessary background polling.
- No continuous network activity.
- No memory leaks.
- No focus stealing.

Measure actual performance.

Do not claim a target has been achieved without measurement.

Quiet mode must prevent disruptive activity during fullscreen use when enabled.

# 18. IMPLEMENTATION ROADMAP

Implement the product in the following order.

## Phase 1 — Desktop foundation

- Inspect environment.
- Establish project architecture.
- Create transparent desktop overlay.
- Implement Windows integration.
- Display an initial character sprite.
- Validate click-through and focus preservation.

Acceptance: A visible Husky can inhabit the desktop without interfering with normal computer usage.

## Phase 2 — Rendering and movement

- Implement animation controller.
- Implement sprite renderer.
- Implement walking and idle.
- Implement jumping and landing.
- Implement basic physics.
- Implement screen-edge navigation.

Acceptance: The Husky moves naturally along supported desktop boundaries.

## Phase 3 — Character artwork

- Establish canonical character design.
- Produce detailed artwork.
- Create initial sprite library.
- Validate consistency.
- Integrate artwork.
- Build animation preview tooling.

Acceptance: The character is recognisably a detailed Siberian Husky at normal desktop size.

## Phase 4 — Autonomous behaviour

- Implement state machine.
- Add weighted random behaviour.
- Add personality parameters.
- Implement cooldowns.
- Add sleeping and resting.
- Validate transitions.

Acceptance: The Husky behaves independently without repetitive loops or invalid transitions.

## Phase 5 — Advanced animations

- Produce the fifteen core animations.
- Implement screen-edge hanging.
- Add parkour.
- Add acrobatics.
- Implement cursor reactions.
- Add secondary animation.

Acceptance: Each completed animation has visually coherent frames, correct positioning and natural transitions.

## Phase 6 — Settings and usability

- Implement system tray.
- Build settings interface.
- Add personality presets.
- Add configuration persistence.
- Add animation previews.

Acceptance: The application is fully configurable without editing source code.

## Phase 7 — Optimization and packaging

- Test multiple monitors.
- Test DPI scaling.
- Test fullscreen behaviour.
- Measure performance.
- Fix visual glitches.
- Package standalone executable.
- Prepare installation instructions.

Acceptance: The application can be installed, launched, used and exited reliably.

# 19. TESTING AND QUALITY ASSURANCE

Implement automated tests where appropriate.

Test:

- Transparent rendering.
- Click-through.
- Focus preservation.
- Sprite transparency.
- Frame clipping.
- Animation transitions.
- Behaviour randomness.
- Action cooldowns.
- Edge traversal.
- Stunt recovery.
- Multiple monitors.
- DPI scaling.
- Taskbar detection.
- Pause/resume.
- Settings persistence.
- Fullscreen behaviour.
- Extended background operation.
- CPU and memory usage.

Create visual validation assets:

- Character turnaround sheet.
- Facial expression sheet.
- Animation contact sheets.
- GIF previews.
- Desktop-scale previews.
- Before-and-after comparisons.

Visually inspect the results.

Automated tests alone are insufficient to establish artwork quality.

Do not declare any phase complete until its acceptance criteria have been tested.

# 20. AGENT EXECUTION PROTOCOL

You are authorised to make reasonable implementation decisions independently.

However, work systematically.

At the beginning:

1. Inspect the project.
2. Produce a concise architectural assessment.
3. Identify existing functionality.
4. Create or update ROADMAP.md.
5. Identify major risks and dependencies.
6. Begin implementation.

Do not stop after generating a plan.

Proceed through implementation, execution, testing, debugging and refinement.

Work in small, coherent milestones.

After each milestone:

- Run relevant tests.
- Inspect the implementation.
- Fix discovered issues.
- Update documentation.
- Record completed work.
- Identify remaining blockers.

Do not rewrite functioning systems unnecessarily.

Do not introduce paid services or dependencies without approval.

Do not modify unrelated files.

Do not claim an animation, feature or optimisation exists unless it has actually been implemented and verified.

If an external capability is unavailable, identify the limitation and implement the best supported alternative without misrepresenting the result.

Maintain a clear distinction between:
- Implemented and verified.
- Implemented but not fully verified.
- Partially implemented.
- Planned.
- Blocked by unavailable tooling.

# 21. FINAL DELIVERABLES

Deliver:

1. Complete Windows desktop application.
2. Full source code.
3. Standalone executable.
4. Original or properly licensed character artwork.
5. Animation library.
6. Autonomous behaviour engine.
7. Physics and edge navigation.
8. Settings and system-tray interface.
9. Animation-preview tool.
10. Automated tests.
11. Performance measurements.
12. Visual demonstrations.
13. README and architecture documentation.
14. Installation and launch instructions.
15. Known limitations and future roadmap.

# 22. FINAL PRODUCT STANDARD

The finished Husky must feel like a miniature living Siberian Husky inhabiting the user's desktop.

It should surprise the user, exhibit personality, move convincingly and remain visually enjoyable even during idle moments.

It must be technically reliable, visually consistent and lightweight enough to run continuously.

**The defining priorities are:**

- Premium character artwork.
- Natural animation.
- Spontaneous behaviour.
- Convincing desktop interaction.
- Reliable Windows integration.
- Maintainable engineering.

Do not sacrifice these priorities merely to finish faster.

Begin by inspecting the existing workspace and establishing the implementation roadmap.

Then build, test, refine and deliver the actual application.

**QUALITY OVER QUANTITY. NO PLACEHOLDER ART IN THE FINAL RELEASE.**