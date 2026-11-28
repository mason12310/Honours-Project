---
name: self-improvement
description: "Inietta un promemoria leggero prima di ogni build del prompt per valutare cosa loggare in .learnings/"
metadata:
  {
    "openclaw":
      {
        "emoji": "📝",
        "events": ["before_prompt_build"],
        "requires": { "config": ["workspace.dir"] },
        "install":
          [
            {
              "id": "managed",
              "kind": "managed",
              "label": "Copia in ~/.openclaw/hooks/self-improvement",
            },
          ],
      },
  }
---

# Self-improvement (OpenClaw)

Copia questa cartella in `~/.openclaw/hooks/self-improvement/` (stessi file nella root della cartella hook) e riavvia il gateway. Dettagli in `references/openclaw-integration.md`.
