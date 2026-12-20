---
name: "create-image"
description: "Use when the user explicitly invokes $create-image or explicitly asks to use the configured external image service for text-to-image generation, image editing, custom dimensions, quality settings, or multiple outputs."
---

# Create Image

Use `scripts/create_image_cli.py` to generate or edit images through the external service configured in this skill. Run the script from the user's current project so outputs are written into that project rather than the installed skill directory.

## Invocation and safety

- Use this skill only when the user explicitly requests `$create-image` or this configured external service. Do not silently substitute it for another image provider.
- Tell the user that an edit source will be uploaded to the configured external service before sending a local image.
- Read credentials only from `create-image.env` beside this `SKILL.md`. Do not use process-environment fallbacks.
- Never reveal the configured URL or API key in prompts, commands, logs, messages, or generated artifacts.
- Never modify `create-image.env` unless the user explicitly asks to configure it.
- Remove `create-image.env` before sharing or packaging the skill. Share only `create-image.env.example`.

The local configuration file must contain:

```env
CREATE_IMAGE_API_BASE_URL=https://your-api.example.com
CREATE_IMAGE_API_KEY=your-api-key
```

If configuration is missing or invalid, stop and ask the user to create `create-image.env` from `create-image.env.example` with an approved HTTPS endpoint and key.

## Workflow

1. Resolve the installed skill directory and locate `scripts/create_image_cli.py` there.
2. Treat the user's current project as the workspace and execute the script with that project as the working directory.
3. Convert a rough generation request into a clear production prompt unless the user requires exact wording.
4. For edits, require an existing readable PNG, JPG, JPEG, or WEBP file and preserve constraints the user did not ask to change.
5. Use `generate` for text-to-image and `edit` for image-to-image modification.
6. Omit `--size` and `--quality` unless the user explicitly requests them, allowing the service to select its defaults.
7. Use `--retries 1` by default. Use 2 or 3 only after the user accepts possible duplicate generation or billing.
8. Use a timeout from 1 to 300 seconds and wait for the script's concrete final output.
9. Parse the final JSON line and report every saved path with its actual pixel dimensions. When a size was requested, report both requested and actual dimensions.

## Commands

Generate one image with service defaults:

```powershell
python <skill_dir>\scripts\create_image_cli.py generate "final production prompt" --slug short-request-slug --retries 1 --timeout 300
```

Edit an existing image:

```powershell
python <skill_dir>\scripts\create_image_cli.py edit "precise edit instruction" --input .\source.png --slug edited-output-slug --retries 1 --timeout 300
```

Add options only when needed:

- `--model`: model name; default `gpt-image-2`.
- `--size WIDTHxHEIGHT`: positive integer dimensions such as `1024x1024`.
- `--quality low|medium|high|auto`: optional service quality setting.
- `--count N` or `-n N`: 1 to 4 sequential image requests.
- `--output result.png`: exact PNG filename inside the selected output directory.
- `--output-dir relative/path`: workspace-contained output directory; default `generated-images`.
- `--slug short-name`: filename stem when `--output` is omitted.
- `--retries N`: total attempts from 1 to 3.
- `--timeout SECONDS`: request timeout from 1 to 300 seconds.

## Output contract

- Expect OpenAI-compatible `/images/generations` and `/images/edits` endpoints returning Base64 PNG data in `data[0].b64_json`.
- Save PNG output only. Reject invalid Base64, non-PNG data, damaged chunks, truncated files, and pixel streams that cannot be fully decoded.
- Write and sync a same-directory temporary file before atomically publishing it without overwriting an existing filename.
- Add numeric suffixes when a target already exists or another process claims the same name.
- Save to `<workspace>/generated-images/` by default.

A successful final JSON object contains:

```json
{
  "ok": true,
  "paths": [".../generated-images/example.png"],
  "images": [
    {
      "path": ".../generated-images/example.png",
      "width": 1024,
      "height": 1024,
      "resolution": "1024x1024",
      "requested_size": null
    }
  ]
}
```

If a multi-image run fails after partial success, preserve completed files and expect a failure JSON object containing `ok`, `images`, `failed_at`, `requested_count`, `error`, and `status`.

## Failure handling

- Treat blank prompts, invalid counts, invalid retry values, invalid timeouts, unreadable edit inputs, and workspace-escaping output paths as local validation failures.
- Distinguish DNS failure, connection timeout, connection failure, upload timeout, read timeout, authentication failure, authorization denial, rate limiting, and server failure.
- Retry only HTTP `502`, `504`, `522`, and `524` when more than one attempt was explicitly selected.
- Do not automatically retry read or upload timeouts because the upstream result and billing state may be uncertain.
- Correct `create-image.env` locally when configuration fails; do not fall back to system environment variables.
