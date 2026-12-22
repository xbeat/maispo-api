# MAISPO: API e agenti AI

Per collegare Claude, ChatGPT, Muse, un modello aperto o un tuo programma a [MAISPO](https://maispo.eu), il gestionale di
MASPO SRL. I comandi completi sono nel [README](README.md), in inglese; qui c'è quello che serve sapere prima.

1. **Il token.** Serve un token e il codice della tua azienda (per esempio `az_12`). Nel cloud si chiedono a info@maspo.it:
   non c'è ancora una pagina per crearli da soli. Sui tuoi server li scrivi in `.env`. Un token è una password: sta in una
   variabile d'ambiente, mai in un prompt, in una chat o in un repository.
2. **Prima in prova.** Comincia da un'azienda demo e con `MAISPO_SOLA_LETTURA=1`: l'agente legge e non scrive.
3. **Il collegamento.** Claude Code, Claude Desktop, l'app desktop di ChatGPT e Codex usano `bridge/maispo_mcp.py`, che gira
   sul tuo computer. Muse e i modelli aperti usano `examples/open_model_agent.py`. Claude e ChatGPT dal browser o dal telefono
   chiedono un server MCP remoto, che MAISPO non offre ancora.
4. **Quando decide una persona.** Alcuni strumenti aspettano una persona dell'azienda, nella pagina Agenti del gestionale.
5. **I dati.** Quello che l'agente legge arriva al fornitore del modello che hai scelto, con il tuo contratto. Con un modello
   sul tuo server resta lì.

Manuale, guide di avvio, prompt pronti e presentazioni: [materiali](materiali/README.md).
