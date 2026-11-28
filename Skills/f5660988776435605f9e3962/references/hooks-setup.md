# Hook setup (nota)

Questa skill è usata principalmente con **OpenClaw**. La configurazione degli hook è in **[openclaw-integration.md](openclaw-integration.md)** (directory `~/.openclaw/hooks/…`, evento `before_prompt_build`).

Gli script `scripts/activator.sh` e `scripts/error-detector.sh` restano nel repo per chi li collega manualmente a **altri client** che espongono hook da shell; non sono il percorso consigliato su OpenClaw e non documentiamo qui JSON o path specifici di altri editor, per non confonderli con il gateway OpenClaw.
