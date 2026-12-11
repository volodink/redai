# UI foundation

Refs #6; REQ-020,021,028. Adapted official shadcn Button primitive with MIT attribution, semantic theme aliases and shadcn component configuration; i18next and react-i18next with external EN/RU/LV dictionaries and matching-key check. Preserve SynthWave default, Light/Dark/Hybrid, local persistence and keyboard-accessible navigation toggle. No server-side preferences or business workflows yet. Browser tests exercise language, theme, persistence, keyboard and compact mobile navigation; they mock only API liveness. Full accessibility/contrast verification, design review and further shadcn primitives remain pending.

Stacked on #19 because both alter frontend dependency locking. Temporary UI candidate workflow resolves updated npm lock; do not merge until the actual lock is committed, temporary workflow removed and checks pass. Retarget to main after #19 merges.
