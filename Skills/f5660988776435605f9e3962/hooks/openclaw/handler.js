/**
 * OpenClaw internal hook: injects a compact self-improvement reminder on each prompt build.
 * Event: before_prompt_build — return shape merged via mergeBeforePromptBuild.
 */
const REMINDER = `<self-improvement-reminder>
Prima di rispondere, valuta in 1–2 frasi se c'è qualcosa da registrare per il miglioramento continuo (skill **self-improvement**):
- Comando o tool fallito → \`.learnings/ERRORS.md\` (nessun segreto, niente output completi)
- Correzione dell'utente o conoscenza errata → \`.learnings/LEARNINGS.md\` (categoria: correction | insight | knowledge_gap | best_practice)
- Capacità mancante richiesta → \`.learnings/FEATURE_REQUESTS.md\`
Pattern ripetuti: promuovi in \`TOOLS.md\`, \`AGENTS.md\` o \`SOUL.md\` del workspace quando ha senso.
</self-improvement-reminder>`;

/** @param {unknown} _event @param {unknown} _ctx */
export default async function selfImprovementBeforePrompt(_event, _ctx) {
	return { prependSystemContext: REMINDER };
}
