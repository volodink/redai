# Design system

## Approved direction
Jira-like interaction patterns, Redmine-style functional depth, modern task manager layout. User approved the initial light task list and dark-sidebar Kanban references, then the hybrid list/board/project overview concepts and fully light and dark variants. Visual identity must be independent of Jira/Redmine branding. Working name RedAI; logo remains exploratory.

## Layout
- Persistent collapsible left navigation: Home, My work, Projects tree, Issues, Boards/saved views, Time, Versions, Reports, Notifications, Administration.
- Global top bar: breadcrumbs/project switcher, search, create, notifications and profile.
- Project header: project title/favorite, overview, issues, board, calendar, versions, roadmap/Gantt, reports as applicable.
- Shared filter and view state across Table/Kanban/Gantt/Calendar. Table has configurable columns, sorting/grouping, pagination/virtualization, bulk selection, inline status/priority/assignee edits. Filters may occupy a collapsible left panel.
- Right-side resizable issue inspector with overview, comments, attachments, relations, history; full-page option; preserve list/board selection and filters. Inline actions obey workflow/permissions.
- Kanban columns derive from configured statuses, not hardcoded Scrum; accessible drag/drop alternative. Personal and project dashboards use predefined widgets. Command palette Ctrl/Cmd+K; shortcuts discoverable. Responsive panels; keyboard and screen-reader access.

## Themes
Same components and semantics for Light (fully light including sidebar), Dark (fully dark), Hybrid (dark sidebar/light workspace) and default SynthWave '84. Theme import/export, user preference and system default planned. CSS variables and semantic tokens, not raw colors in components. Support contrast, visible focus, reduced motion; color never the sole status signal. SynthWave glow optional and subtle. Exact palette is preliminary, not contrast-tested.

| Theme | Background | Surface/sidebar | Foreground | Accent |
|---|---|---|---|---|
| Light | #F5F6F8 | #FFFFFF | #18202C | #DC1835 |
| Dark | #13151F | #1D202C | #E8EAF0 | #F04460 |
| Hybrid | #F4F5F7 | #171827 sidebar / #FFFFFF workspace | #18202C workspace | #DC1835 |
| SynthWave '84 | #262335 | #2A2139 | light neutral (TBD) | #FF7EDB / #36F9F6 |

SynthWave additional accents: #B893CE #FEDE5D #72F1B8 #FF8B39. Inspired by Robb Owen's VS Code theme; verify licensing/attribution before incorporating third-party assets. Typography, spacing, radii, complete token set and accessibility verification pending.

## Reference screens
1. Modern Redmine: light full-width table, left filter form, red accents, saved query, inline status popover.
2. Modern task manager: dark project tree, light multi-column board, right issue inspector, floating command palette.
3. Hybrid: dark sidebar, light table and filters, right issue inspector, red active state.
4. Project overview: metric widgets above task table and inspector.
5. Fully light: light sidebar/filter/table/inspector; red actions, neutral separators.
6. Fully dark: dark sidebar/board/inspector, subtle status-colored columns, red selection and accessible text.

Original raster references are not present in this commit; this text records their approved direction. See [visual reference inventory](docs/design/REFERENCES.md). Mockup labels for Wiki, Scrum sprints, epics, native AI agent, advanced widget builder or Excel export are illustrative and do not expand MVP. CSV export is the agreed requirement.
