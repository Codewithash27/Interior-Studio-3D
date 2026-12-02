# Interior 3D Studio (project rules for Claude Code)

Read PRD.md first. Build only what the PRD scope says. Phase 8 plan: docs/PHASE8_PLAN.md.

## Rules
- UI text must NEVER mention AI, Claude, Blender or any tool behind the service. Use "3D design".
- No secrets in code or frontend. Use .env (see .env.example). Never commit .env.
- Scope: login, home, upload with preview, status, result, admin page, automatic 3D build. No agent, themes, payment.
- The 3D build is AUTOMATIC (Phase 8): after Start, the server reads the drawing and the optional furniture list,
  writes room.json, and runs Blender in the background (BLENDER_PATH in .env) to make model.glb, project.blend,
  model.fbx and renders. Blender only ever gets the generated room.json, never a user file or user code.
  Builds run one at a time, with a time limit. The result is shown as soon as the build finishes (no approval).
  The admin can watch jobs, rebuild, or upload files by hand as a fallback.
- Keep code simple and readable. Small files. Short comments.
- Work in phases (BUILD_PROMPT.md, then docs/PHASE8_PLAN.md). After each phase or step: run it, test it,
  tell me in 5 lines what works, then wait for my OK.
- Validate uploads (type, size). Hash passwords. Check that a user can only see their own jobs.
