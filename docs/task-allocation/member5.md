# Member 5 - Akhand Pratap Shukla

**Roll No:** `2301641540022` · **Branch:** CS-DS-A (Data Science)
**Primary Role:** Frontend, Dashboard, UI/UX, Presentation

---

## Phase 0 - Foundation & Research `May 24 - Jun 7` _(2 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Frontend boilerplate (React + TailwindCSS) | Project init (Vite + React), routing (React Router), design system tokens, component library setup |

### TODO - Task 1: Frontend boilerplate (React + TailwindCSS)

- [ ] Initialize React project under `frontend/` using Vite:
  - [ ] Run `npm create vite@latest . -- --template react` inside `frontend/`
  - [ ] Install core dependencies: `react-router-dom`, `axios`, `lucide-react` (icons)
  - [ ] Set up folder structure: `src/components/`, `src/pages/`, `src/hooks/`, `src/services/`, `src/utils/`
- [ ] Configure TailwindCSS:
  - [ ] Install TailwindCSS, PostCSS, and Autoprefixer
  - [ ] Define custom design tokens in `tailwind.config.js`:
    - [ ] Color palette: primary (deep blue/indigo), accent (cyan/teal), danger (red), warning (amber), success (green)
    - [ ] Typography: Inter or Outfit as the primary font (import from Google Fonts)
    - [ ] Spacing and border-radius scales
  - [ ] Set up dark mode support (`darkMode: 'class'`)
- [ ] Set up React Router with page stubs:
  - [ ] `/ ` - Home/Landing page
  - [ ] `/analyze` - Text analysis page
  - [ ] `/verify` - Fact verification page
  - [ ] `/monitor` - Agent monitoring page
  - [ ] `/dashboard` - Threat intelligence dashboard
  - [ ] Each page stub should render a placeholder with the page name
- [ ] Build reusable component library:
  - [ ] `<Button>` - primary, secondary, danger, ghost variants; loading state; disabled state
  - [ ] `<Card>` - container with title, body, optional footer; shadow and border variants
  - [ ] `<Input>` - text input, textarea, with label, error message, and helper text
  - [ ] `<Modal>` - overlay dialog with title, content, and action buttons; close on backdrop click
  - [ ] `<Navbar>` - top navigation bar with logo, nav links, dark mode toggle, user menu
  - [ ] `<Sidebar>` - collapsible side navigation with icons and labels
  - [ ] `<Badge>` - small label component for status tags (e.g., "HIGH RISK", "PHISHING")
  - [ ] `<Spinner>` - loading indicator for async operations
- [ ] Implement responsive layout scaffold:
  - [ ] Main layout: Sidebar (fixed) + Content area (scrollable)
  - [ ] Responsive breakpoints: desktop (>= 1024px), tablet (768-1023px), mobile (< 768px)
  - [ ] Sidebar collapses to icon-only on tablet, hidden on mobile (hamburger menu)
- [ ] Implement dark mode toggle:
  - [ ] Toggle button in Navbar
  - [ ] Persist user preference in localStorage
  - [ ] Respect system preference on first visit (`prefers-color-scheme`)

---

## Phase 1 - Detection Core `Jun 8 - Jul 12` _(5 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Basic results UI page | Upload/paste text -> show risk score + intent label + XAI explanation |

### TODO - Task 1: Analyze page (/analyze)

- [ ] Build the text input section:
  - [ ] Large textarea (min 5 rows, resizable) with placeholder: "Paste suspicious text here..."
  - [ ] File upload button: accept `.txt` and `.csv` files, extract text content
  - [ ] Character count indicator (with max limit warning at 10K chars)
  - [ ] "Clear" button to reset the input
  - [ ] "Analyze" submit button (disabled when input is empty)
- [ ] Implement API integration:
  - [ ] Create `services/api.js` with Axios instance (base URL, auth headers, interceptors)
  - [ ] `analyzeText(text, options)` -> calls `POST /api/v1/analyze`
  - [ ] Handle loading state: show spinner/skeleton while waiting for response
  - [ ] Handle errors: display error toast/banner with retry button
  - [ ] Handle timeout: show "Analysis is taking longer than expected" message
- [ ] Build the results display section:
  - [ ] **Risk Score Gauge**: circular/semi-circular gauge (0-100) with color-coded zones
    - [ ] Green (0-29), Yellow (30-69), Orange (70-89), Red (90-100)
    - [ ] Animated fill on result load
  - [ ] **Intent Badge**: colored badge showing "PHISHING", "PROPAGANDA", or "NEUTRAL"
    - [ ] Each intent has a distinct color and icon
  - [ ] **Confidence Bar**: horizontal progress bar showing model confidence (0-100%)
  - [ ] **Severity Label**: text label "LOW RISK", "MEDIUM RISK", "HIGH RISK", "CRITICAL"
- [ ] Build the XAI explanation panel:
  - [ ] **Highlighted Text**: re-render the input text with tokens colored by importance
    - [ ] Red highlighting for tokens indicating AI origin
    - [ ] Green highlighting for tokens indicating human origin
    - [ ] Opacity proportional to importance score
  - [ ] **Feature Importance Chart**: horizontal bar chart showing top features
    - [ ] Use Recharts `<BarChart>` component
    - [ ] Features: entropy, perplexity, burstiness, vocab richness, etc.
  - [ ] **Explanation Text**: human-readable summary from XAI module
- [ ] Add loading skeleton states (grey animated placeholders while results load)
- [ ] Add empty state: visual prompt when no analysis has been run yet
- [ ] Add history: store last 5 analyses in localStorage for quick reference

---

## Phase 2 - RAG Fact-Verification & Counter-Narratives `Jul 13 - Aug 9` _(4 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Fact-Shield UI component | Display verification reports with source citations and counter-narratives |

### TODO - Task 1: Verify page (/verify)

- [ ] Build the claim input section:
  - [ ] Textarea for entering suspicious claims
  - [ ] Optional context field (expandable): "Add additional context for better verification"
  - [ ] "Verify" submit button with loading state
- [ ] Build the Fact-Shield report card:
  - [ ] **Verdict badge**: large colored badge
    - [ ] TRUE (green checkmark), FALSE (red X), PARTIALLY_TRUE (yellow warning), UNVERIFIED (grey question mark)
  - [ ] **Confidence meter**: visual indicator of how confident the system is
  - [ ] **Reasoning text**: paragraph explaining how the verdict was reached
  - [ ] **Sources consulted count**: "Based on X sources"
- [ ] Build the evidence list:
  - [ ] Card-based layout: each evidence item as a card
  - [ ] Card content: evidence text snippet, source name, source URL (clickable), relevance score badge
  - [ ] Expandable cards: click to see full evidence text
  - [ ] Sort options: by relevance score, by source name, by date
- [ ] Build tabbed layout:
  - [ ] Tab 1: "Verification Report" - the Fact-Shield report card + evidence list
  - [ ] Tab 2: "Counter-Narrative" - generated rebuttal text
    - [ ] Display counter-narrative in a styled text block
    - [ ] Inline citations highlighted and clickable (link to evidence)
    - [ ] Copy-to-clipboard button for the counter-narrative text
    - [ ] Tone selector: "Formal" / "Neutral" / "Persuasive" (re-generates with different tone)
  - [ ] Tab 3: "Raw Sources" - raw list of all sources consulted with metadata
- [ ] Add export/print functionality:
  - [ ] "Export as PDF" button - generate a PDF of the verification report
  - [ ] Use `react-to-print` or `html2canvas` + `jspdf` for PDF generation
  - [ ] Include report header, verdict, evidence, and counter-narrative in the PDF
- [ ] Handle edge cases in UI:
  - [ ] "Insufficient evidence" state: show a specific message when verdict is UNVERIFIED
  - [ ] Multiple claims detected: prompt user to verify one at a time or show split results

---

## Phase 3 - Agentic Monitoring System `Aug 10 - Sep 6` _(4 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Agent orchestration dashboard | Live agent status, processing queue, activity logs, system health |

### TODO - Task 1: Monitor page (/monitor)

- [ ] Build agent status cards section:
  - [ ] 3 cards (Observer Agent, Risk Agent, Forensic Agent), each showing:
    - [ ] Agent name and description
    - [ ] Status indicator: green dot (Running), yellow dot (Idle), red dot (Error)
    - [ ] Uptime counter: "Running for 2h 34m"
    - [ ] Last activity timestamp: "Last processed: 2 min ago"
    - [ ] Items processed count: "1,234 items processed"
  - [ ] Cards should pulse/glow when actively processing
- [ ] Build processing queue display:
  - [ ] Queue length indicator: "12 items in queue"
  - [ ] Processing rate: "~45 items/min"
  - [ ] Progress bar showing queue utilization
  - [ ] Backlog warning: highlight when queue exceeds threshold
- [ ] Build activity log (real-time feed):
  - [ ] Scrollable list of recent agent decisions and events
  - [ ] Each entry: `[timestamp] [agent] [action] [details]`
  - [ ] Color-coded by severity: info (blue), warning (yellow), critical (red)
  - [ ] Auto-scroll to newest entries (with "pause auto-scroll" toggle)
  - [ ] Filter by agent type and severity
- [ ] Implement WebSocket integration:
  - [ ] Connect to `ws://backend/ws/alerts` on page mount
  - [ ] Handle incoming messages: update agent status, append to activity log
  - [ ] Auto-reconnect on disconnection (with exponential backoff)
  - [ ] Show connection status indicator: "Connected" / "Reconnecting..."
- [ ] Build agent control panel:
  - [ ] Start/Stop/Restart buttons per agent
  - [ ] Confirmation modal before stopping an agent: "Are you sure you want to stop the Observer Agent?"
  - [ ] API calls: `POST /api/v1/agents/start`, `POST /api/v1/agents/stop`, `POST /api/v1/agents/restart`
- [ ] Build system health metrics section:
  - [ ] API response time: average response time of last 100 requests
  - [ ] CPU/Memory usage (if exposed by backend)
  - [ ] Database connection status: MongoDB (connected/disconnected), ChromaDB (connected/disconnected)
- [ ] Add notification badges:
  - [ ] Badge on the Monitor nav item showing count of unacknowledged critical alerts
  - [ ] Toast notifications for critical events (auto-dismiss after 10 seconds)

---

## Phase 4 - Dashboard & Integration `Sep 7 - Sep 27` _(3 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Threat Intelligence Dashboard (main view) | Real-time threat feed, risk gauges, aggregate stats, recent alerts |
| 2 | Heatmap & temporal trend charts | Co-work with Member 3: D3.js / Recharts visualizations |
| 3 | Full API integration & end-to-end wiring | Co-work with Member 1: Connect all backend services to dashboard views |

### TODO - Task 1: Threat Intelligence Dashboard (/dashboard)

- [ ] Build the dashboard layout (grid-based):
  - [ ] Top row: 4 stat cards (Total Threats, Avg Risk Score, Threats/Hour, Active Alerts)
    - [ ] Each card with icon, value, and trend indicator (up/down arrow with percentage)
    - [ ] Animated number counter on page load
  - [ ] Middle row: split into 2 columns
    - [ ] Left: Real-time threat feed (scrolling list)
    - [ ] Right: Risk distribution pie/donut chart
  - [ ] Bottom row: full-width temporal trend chart
- [ ] Build the real-time threat feed:
  - [ ] WebSocket-powered live list of incoming threats
  - [ ] Each entry: timestamp, source (Telegram/Twitter/Email icon), preview text (truncated), risk score badge
  - [ ] Click to expand: see full analysis results, intent, attribution
  - [ ] Quick actions: "Dismiss", "Escalate", "View Details"
  - [ ] New entries animate in (slide from top or fade in)
- [ ] Build risk distribution chart:
  - [ ] Donut/pie chart using Recharts showing LOW / MEDIUM / HIGH / CRITICAL distribution
  - [ ] Animated on load, interactive hover showing counts and percentages
- [ ] Build recent alerts section:
  - [ ] Top-5 critical alerts with severity badge, timestamp, and quick-action buttons
  - [ ] "Acknowledge" button to dismiss alerts
  - [ ] "View All Alerts" link to a full alerts page

### TODO - Task 2: Heatmap & temporal trend charts (co-work with Member 3)

- [ ] Build heatmap component:
  - [ ] Use Recharts or D3.js for the heatmap visualization
  - [ ] Data source: `GET /api/v1/dashboard/heatmap` (from Member 3's backend)
  - [ ] Display options: by topic category or by geographic region
  - [ ] Color scale: gradient from green (low threat density) to red (high threat density)
  - [ ] Interactive: hover to see exact values, click to filter threats by that category
- [ ] Build temporal trend chart:
  - [ ] Line/area chart showing threat count over time using Recharts
  - [ ] Granularity toggle: hourly / daily / weekly
  - [ ] Date range picker: select custom time range
  - [ ] Multiple series: total threats, by severity, by source
  - [ ] Responsive: adapts to container width
- [ ] Co-work with Member 3: iterate on data format
  - [ ] Verify API response schema matches Recharts data requirements
  - [ ] Test with real data from MongoDB aggregation queries
  - [ ] Fine-tune chart styling to match dashboard design system

### TODO - Task 3: Full API integration & end-to-end wiring (co-work with Member 1)

- [ ] Connect all pages to live backend APIs:
  - [ ] Analyze page: `POST /api/v1/analyze` -> display results
  - [ ] Verify page: `POST /api/v1/verify`, `POST /api/v1/counter-narrative` -> display reports
  - [ ] Monitor page: `GET /api/v1/agents/status`, WebSocket `/ws/alerts`
  - [ ] Dashboard page: `GET /api/v1/dashboard/stats`, `/trends`, `/heatmap`
- [ ] Implement authentication flow:
  - [ ] Login page with email/password form -> call `POST /auth/login`
  - [ ] Store JWT token in localStorage or httpOnly cookie
  - [ ] Add auth header to all API requests via Axios interceptor
  - [ ] Protected routes: redirect to login if not authenticated
  - [ ] Logout: clear token and redirect to login
- [ ] Add global error handling:
  - [ ] Axios response interceptor for 401 (redirect to login), 500 (show error page)
  - [ ] Error boundary component to catch React rendering errors
  - [ ] "Something went wrong" fallback page with retry button
- [ ] Polish navigation:
  - [ ] Active state highlighting on current page in Sidebar/Navbar
  - [ ] Breadcrumbs on sub-pages
  - [ ] Smooth page transitions (fade or slide using React Transition Group)
- [ ] Co-work with Member 1: test every API endpoint from the frontend
  - [ ] Verify CORS is working correctly
  - [ ] Verify WebSocket connection stability
  - [ ] Fix any serialization or format mismatches
  - [ ] Run through the complete user flow: login -> analyze -> verify -> monitor -> dashboard

---

## Phase 5 - Testing, Documentation & Submission `Sep 28 - Oct 31` _(5 weeks)_

| # | Task | Details |
|:--|:-----|:--------|
| 1 | Final project report & presentation | Co-work with Member 3: Results compilation, demo video, presentation slides |
| 2 | README & repo cleanup | Final README with screenshots, badges, setup instructions, architecture diagram |
| 3 | Demo preparation & dry runs | End-to-end demo walkthrough with all team members |

### TODO - Task 1: Final project report & presentation (co-work with Member 3)

- [ ] Create presentation slides (PowerPoint or Google Slides):
  - [ ] Slide 1: Title slide (AEGIS, team info, date)
  - [ ] Slides 2-3: Problem Statement and motivation
  - [ ] Slides 4-5: Proposed Solution and architecture diagram
  - [ ] Slides 6-8: Technical deep-dive (detection, RAG, agents)
  - [ ] Slides 9-11: Live demo / screenshots of the platform
  - [ ] Slides 12-13: Results and evaluation metrics
  - [ ] Slides 14-15: Comparison with existing tools (GPTZero, etc.)
  - [ ] Slide 16: Future work and roadmap
  - [ ] Slide 17: Team contributions
  - [ ] Slide 18: Q&A
- [ ] Design slides with consistent visual theme (match AEGIS branding)
- [ ] Co-work with Member 3 on report sections:
  - [ ] Member 5 writes: System Design, UI/UX Design Decisions, Screenshots section
  - [ ] Member 3 writes: Methodology, Technical Implementation, Documentation
  - [ ] Both review and proofread all sections
- [ ] Record demo video (5-7 minutes):
  - [ ] Use OBS Studio for screen recording
  - [ ] Walk through each page: Analyze -> Verify -> Monitor -> Dashboard
  - [ ] Show real analysis results with AI-generated test data
  - [ ] Add voiceover narration explaining each feature
  - [ ] Edit with title cards and transitions (use DaVinci Resolve or similar)

### TODO - Task 2: README & repo cleanup

- [ ] Write the final `README.md`:
  - [ ] Project title, badges (build status, license, tech stack)
  - [ ] Project overview and key features (bulleted list with descriptions)
  - [ ] Architecture diagram (embed image from `docs/`)
  - [ ] Screenshots of all main pages (Analyze, Verify, Monitor, Dashboard)
  - [ ] Quick start guide: clone, install, configure, run
  - [ ] Full setup guide reference (link to `docs/setup/installation.md`)
  - [ ] API reference overview (link to Swagger docs)
  - [ ] Team members section with names, roles, and branches
  - [ ] License section
- [ ] Capture screenshots of all UI pages:
  - [ ] Take screenshots in both light and dark mode
  - [ ] Include screenshots showing actual results (not empty states)
  - [ ] Save under `docs/screenshots/`
- [ ] Repository cleanup:
  - [ ] Remove unused files, dead code, and TODO comments
  - [ ] Organize `docs/` folder: setup guides, architecture, screenshots
  - [ ] Verify `.gitignore` covers all build artifacts, node_modules, __pycache__, .env
  - [ ] Ensure all code is formatted and linted (run pre-commit hooks)
  - [ ] Remove any API keys or secrets from committed code

### TODO - Task 3: Demo preparation & dry runs

- [ ] Prepare the demo environment:
  - [ ] Ensure all Docker services are running and stable
  - [ ] Pre-load sample data: threats, alerts, agent activity for a realistic demo
  - [ ] Test on the presentation machine/network (not just local dev)
- [ ] Write a demo script (step-by-step guide for the presenter):
  - [ ] Step 1: Show the dashboard with live threat feed
  - [ ] Step 2: Navigate to Analyze page, paste AI-generated text, show results
  - [ ] Step 3: Navigate to Verify page, enter a false claim, show Fact-Shield report
  - [ ] Step 4: Navigate to Monitor page, show agents processing data in real-time
  - [ ] Step 5: Trigger a high-risk alert, show it appear on the dashboard
  - [ ] Step 6: Show the blockchain audit trail entry
- [ ] Run 2-3 full dry runs with the entire team:
  - [ ] Time each section (target: total demo under 15 minutes)
  - [ ] Identify and fix any UI bugs, API errors, or timing issues
  - [ ] Practice handling Q&A from evaluators
- [ ] Prepare fallback materials:
  - [ ] Pre-recorded demo video (from Task 1)
  - [ ] Static screenshots of all pages with annotated results
  - [ ] Exported PDF reports and JSON API responses as backup evidence

---

## Summary of Key Responsibilities

```
Phase 0 > React + TailwindCSS boilerplate, design system, routing
Phase 1 > Analyze page - text input -> risk score + XAI explanation
Phase 2 > Verify page - Fact-Shield report + counter-narrative UI
Phase 3 > Monitor page - agent status, processing queue, live logs
Phase 4 > Dashboard - threat feed, heatmaps, trend charts, graph view
Phase 5 > Presentation, demo video, README, repo cleanup
```
