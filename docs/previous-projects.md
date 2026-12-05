# Previous projects: Sea x OpenAI Regional Codex Hackathon

A traceable record of projects from the earlier editions of this series, for later analysis. Each entry gives what the project does, who built it, where the claim comes from, and the links (GitHub, demo, YouTube, LinkedIn, press).

Five editions are finished (Singapore, Taiwan, Vietnam, Indonesia, Thailand). Sea named the three Indonesia winners on LinkedIn; VietnamNet reported the Vietnam 1st place; Thailand's top 3 were published (Bangkok Post and Techsauce). Press or Sea names the top 3 for Singapore, Taiwan, Indonesia and Thailand, and the 1st place for Vietnam. Everything else (Vietnam 2nd and 3rd, all 4th and 5th places) comes from team posts, portfolios and repos.

## How to read this file

**Event match rule.** A project is listed under an edition only when a source names Sea (or Shopee) and OpenAI together, and the dates fit that edition. "OpenAI hackathon" or "Codex hackathon" alone is not enough. There are other events with similar names (OpenAI Build Week, the Feb 2026 OpenAI Codex Hackathon in Singapore, Coupang AI Grand Prix, and more). Projects that fail the rule go to [Unverified](#unverified-all-editions) or [Not this series](#not-this-series-all-editions).

**Evidence levels for placings.**

| Level | Meaning |
|---|---|
| Official | Sea, OpenAI or the organiser says it |
| Press | A news outlet says it |
| Self-reported | The team's own post or README says it |
| Unconfirmed | Only a search snippet or one indirect source |

**Link marks.** ✅ means we opened the page and read it. ❌ means we could not open it, and the reason is given. LinkedIn profiles mostly return HTTP 999 to scripts. Public LinkedIn posts can be read.

**Empty repos are left out.** Repos with no code, or only a README written before the event, are not listed as participants.

## Timeline

| Edition | Date | Venue | Field size | Results status |
|---|---|---|---|---|
| Singapore | Sat 6 Jun 2026 | Shopee Building, 5 Science Park Drive | 1,200+ applications, 40 teams, 144 people (Sea) | Top 3 by press (Business Times, 10 Jul, names the product "Evoloop"); 1 of Top 5 self-reported; 5th unknown |
| Taiwan | Sat 12 Sep 2026 | Taipei International Convention Center (TICC) | 600+ people / 200+ teams registered; Top 5 on stage | Top 3 by press; both other Top 5 self-reported (complete) |
| Vietnam | Sat 31 Oct 2026 | Shopee Vietnam office, Ho Chi Minh City | ~1,500 applications (team posts), 1,300+ applicants from 345 teams (VietnamNet), 40 teams onsite, 5 finalists | 1st by press; 2nd and 3rd self-reported; 1 Top 5 self-reported; 5th unknown |
| Indonesia | Sat 7 Nov 2026 | Jakarta (venue disputed: Shopee Indonesia office or Morrissey Hotel) | 30 teams onsite, 120 people (Sea) | Top 3 named by Sea; 2 of Top 5 self-reported; 5th unknown |
| Thailand | Sat 21 Nov 2026 | Shopee Thailand, Singha Complex 25F, Bangkok | 1,160+ applications, 145 people, 40 teams (Bangkok Post) | Top 3 by press; 4th and 5th unknown |
| Malaysia | Sat 5 Dec 2026 | Mandarin Oriental, Kuala Lumpur | Registration closed 6 Nov | Our team (this repo) |

Same format in every edition: one day, teams of 3 to 4, about 7 hours of coding, all code written on the day. Round 1 is judged at tables in rotation. The Top 5 then pitch on stage, and the top 3 win. Prizes: 1st US$30,000, 2nd US$15,000 and 3rd US$5,000 in OpenAI API credits, plus 1 year of ChatGPT Pro for every member of the Top 5 teams. Build directions: Autonomous and Adaptive AI; AI-Native Products and Operations; Deep Domain AI.

**Judging criteria.** This is the official briefing, copied into a Taiwan team repo ([`nrnmnrn/Sea_x_Openai-Adaptive_Scheduler_Arena`](https://github.com/nrnmnrn/Sea_x_Openai-Adaptive_Scheduler_Arena), `competition_info/`):
1. Problem/solution fit
2. Build quality ("it must work; product and code, not slides")
3. Insight and novelty
4. Real-world value, judged on the live demo
5. Fit with at least one build direction
6. Depth of Codex use

**Round timings.** Round 1 is a 6 min demo plus 2 min Q&A. The Top 5 round is 6 min plus 3 min Q&A.

**Earlier work.** Building on earlier work is allowed only in a new public repo that links the old one and lists what was built on the day. The Singapore and Indonesia pages use the same four headings: problem framing, quality of build, depth of thinking, use of Codex.

## Top 5 at a glance

| Edition | Place | Project | What it does (short) | Evidence | Repo |
|---|---|---|---|---|---|
| Singapore | 1st | Evoloop (team "[Untitled].[ai]") (the Business Times names the product "Evoloop") | Self-evolving tank-game opponent: Codex rewrites readable heuristic code each generation | Press (Business Times, 10 Jul; text read via search results) + self-reported | Not found |
| Singapore | 2nd | TripCanvas | Instagram Reels → mapped, bookable 3D trip plan | Press + self-reported | [shaunliew/trip-canvas](https://github.com/shaunliew/trip-canvas) |
| Singapore | 3rd | Shopee Live Producer (techbros) | AI backstage producer for live commerce | Press + self-reported | [Dharshan2004/shopee-live-producer](https://github.com/Dharshan2004/shopee-live-producer) |
| Singapore | Top 5 | Synthetic Shoppers | Agent swarm of shopper personas finds where buyers drop off, then re-tests price and photos | Self-reported | [choiwab/synth-shoppers](https://github.com/choiwab/synth-shoppers) |
| Singapore | Top 5 | Unknown | | | |
| Taiwan | 1st | TurnDeal | Buyer and seller agents negotiate offers privately | Press + self-reported | [muen1019/TurnDeal](https://github.com/muen1019/TurnDeal) |
| Taiwan | 2nd | We Keep the Dawn | Multi-agent spaceship greenhouse survival sim | Press | [maplenight0918/WeKeeptheDawn](https://github.com/maplenight0918/WeKeeptheDawn) |
| Taiwan | 3rd | 長照 Agent (Long-term Care Agent) | Helps families plan elder care and long-term-care applications | Press | [tar-ooo-ooo/sea-openai-hackathon-2026](https://github.com/tar-ooo-ooo/sea-openai-hackathon-2026) |
| Taiwan | Top 5 | SARRA | Self-adaptive return and refund agent system | Self-reported | Not found |
| Taiwan | Top 5 | Weave In | Meeting assistant agents that keep everyone in the thread | Self-reported (README badge "Top 5 of 30 finalist teams") | [JacobLinCool/Weave-In](https://github.com/JacobLinCool/Weave-In) |
| Vietnam | 1st | BioWeave | 3D biology models: AI writes a checkable spec, the browser builds the model, the community verifies it | Press (VietnamNet, 18 Nov: "Team Vivant") + self-reported (portfolio: "1st of five finalists") | Private |
| Vietnam | 2nd | Estagent | Listing photos and panoramas → 3D dollhouse tour | Self-reported, twice (team LinkedIn post; MLIoT Lab post, 4 Nov) | [PhuocDang2104/MLIoT_Estagent_Codex](https://github.com/PhuocDang2104/MLIoT_Estagent_Codex) |
| Vietnam | 3rd | Alodi (Develarper) | Agentic recovery of failed last-mile deliveries | Self-reported, twice ("Top 3 overall" and "Third prize" posts) | [BennedictQuanTon/Alodi-Regional-Codex-Hackathon-2026](https://github.com/BennedictQuanTon/Alodi-Regional-Codex-Hackathon-2026) |
| Vietnam | Top 5 | Guardian AI | SOS safety companion | Self-reported, with a screenshot of the organiser's email | [Thanh-Mathieu95/GuardianAI](https://github.com/Thanh-Mathieu95/GuardianAI) |
| Vietnam | Top 5 | Unknown | | | |
| Indonesia | 1st | OPSIDIO | Crowd-arrival simulation and entrance planning for big events | Sea recap (rank by list order) + self-reported + repo match | [opsidio/opsidio](https://github.com/opsidio/opsidio) |
| Indonesia | 2nd | IDEA-X (probably the alert-noise team, not confirmed) | Codex writes and tests the rules that score security alerts; Sea says "cybersecurity vulnerability triage" | Sea recap + self-reported | Not public |
| Indonesia | 3rd | Peat Forge | Peat-fire risk command prototype with a human-approved warden alert workflow | Sea recap (rank by list order); repo match | [flocoreenterprise/peatforge](https://github.com/flocoreenterprise/peatforge) |
| Indonesia | Top 5 | Tara | SOP-guided technician workspace with camera checks | Self-reported (README) | [HeraldoArman/tara](https://github.com/HeraldoArman/tara) |
| Indonesia | Top 5 | Nurwandhika Rachman's team (project not stated) | Unknown | Self-reported | Not found |
| Thailand | 1st | Nobi Invest (team Prik Thai AI) | Agentic AI that explains investment ideas and plans investing toward a user's goals | Press (Bangkok Post, Techsauce, 27 Nov) | Not found |
| Thailand | 2nd | SnapPromo Live (team Codekub) | Live-stream director linked to OBS: product detection plus live speech-to-text trigger price tags, motion graphics and camera zoom | Press (Bangkok Post, Techsauce, 27 Nov) | Not found |
| Thailand | 3rd | Shopshop (team Shopshop) | Reads a public Instagram profile or wishlist, suggests products from independent shops, and helps contact shops and start orders | Press (Bangkok Post, Techsauce, 27 Nov) | Not found |
| Thailand | Top 5 | Two teams, not named | Unknown | Press says only that the top 5 got ChatGPT Pro | |

Note for our build: Vietnam 1st (BioWeave) and 2nd (Estagent) are both 3D projects. Estagent turns listing photos into a 3D model of a real space, so it is the past project closest to TrueSize AR. Its README says its geometry is approximate, "not metric photogrammetry". True scale is the gap our project fills.

## Singapore (6 June 2026)

Event facts, checked against the Luma page (https://luma.com/kv0kks2a) and the Sea recap (https://www.sea.com/news/407):
- One day, in person, 6 Jun 2026, 08:30 to 21:00. Code freeze at 17:00, round-one judging at 17:15, finalist presentations at 19:30, awards at 20:30.
- Teams of 3 to 4 people, at most 40 teams. All code had to be written on the day.
- Judging covered problem framing, build quality, depth of thinking and how well the team used Codex. Round one was judges rotating between teams; the finalists then presented on stage.
- Sea says it got more than 1,200 applications and picked 40 teams with 144 people. The Business Times (via DPEX) says the same and puts the venue at the Shopee building, Science Park Drive.
- Final-round judges were David Chen (Sea/Shopee), Ruimin He and Albert Yip. Three posts name them: the 1st-place, Synthetic Shoppers and TripCanvas posts. Gabriel Chua (OpenAI) hosted.
- No official source names any winner. Every placing below is **Self-reported**. Each one comes from the team's own post or README, plus a second self-report or a matching repo.

### Winners

**Press:** The Business Times (Tech in Asia), 10 Jul 2026, names 1st Team Untitled.ai, 2nd TripCanvas and 3rd Team Techbros ([PressReader](https://www.pressreader.com/singapore/the-business-times/20260710/281599542248709); found by the sweep through search, page not opened). This matches the team posts below. Tech in Asia recap video: https://www.youtube.com/watch?v=EBdw__oTEfc.


#### 1st: Evoloop, a self-evolving tank-game agent using Heuristic Learning (team "[Untitled].[ai]"). (the name "Evoloop" is now confirmed by the press.)
- **Placing evidence:** Self-reported. Lakshmi Aishwarya Vathada's LinkedIn post (2026-06-08, 299 likes, 36 comments) starts: "Happy to announce that we won the Sea x OpenAI Regional Codex Hackathon last Saturday!" It thanks the final judges "for picking our team as the winners". The post never says "1st". The 1st place is inferred: the post says "won", and 2nd and 3rd are claimed by other teams. Gabriel Chua (the host) and Zac (Zhe Hao) Tan (a round-one judge) commented "Congratulations!". No official source confirms it.
- **What it does:** A retro tank game, inspired by a 1990s tank game, where the opponent agent "self-evolves" and the game gets harder to play against. The evolution uses Heuristic Learning (HL): Codex keeps rewriting readable heuristic code instead of training network weights. The team says it also works in other games such as Slither.io. They pitch it as "white-box" learning for finance and insurance.
- **Build direction:** not stated (fits "Autonomous and Adaptive AI").
- **Tech:** Heuristic Learning, from Jiayi Weng's blog post "Learning Beyond Gradients" (Codex + `gpt-5.4` editing code-based policies). The post mentions a backend where you can review how the code changes in each generation. No other stack details.
- **Team:** Lakshmi Aishwarya Vathada, Gan W., Kai Zhuo Lim, Vivian Chew ("our 5th teammate: Codex"). They say it was built in 7 hours.
- **Links:**
  - LinkedIn, Lakshmi: https://www.linkedin.com/posts/lakshmi-aishwarya-vathada-756139206_happy-to-announce-that-we-won-the-sea-x-activity-7469560657307140097-zhAw ✅ opened (the post reader, full text and comments)
  - https://lnkd.in/p/gz5yNvwD ✅ opened. It redirects to the same Lakshmi post.
  - LinkedIn, Kai Zhuo Lim: https://www.linkedin.com/posts/kaizhuolim_this-is-my-1st-linkedin-post-but-i-wanted-activity-7469730699735138304-A3vg ❌ not opened. WebFetch got 404; the post reader and the feed/update URL hit the sign-up wall. This post may be where the name "Evoloop" came from. Not verified.
  - Method source: https://trinkle23897.github.io/learning-beyond-gradients/ ✅ opened. It is a May 2026 blog post by Jiayi Weng. It does not mention Evoloop, Sea, a hackathon or this team. It is the method source, not the project.
  - GitHub: none found.
  - YouTube: none found.
- **Repo facts:** No repo found. Searched: "evoloop", "untitled.ai", "heuristic learning", tank and slither repos created 5 to 10 Jun, and the GitHub accounts of the team members. `LimKaiZhuo` exists but has no repos from June 2026. `easonlee05/evoloop` is a different project (see Not this series).
- **Notes:** The Business Times article of 10 Jul ([link](https://www.businesstimes.com.sg/startups-tech/technology/ai-innovation-inaugural-sea-openai-regional-codex-hackathon-singapore); text read through search results) says: "The grand prize went to Team Untitled.ai. They built a product called Evoloop", a white-box model for training game AI. That settles the name and the 1st place. Kai Zhuo Lim's post is still unread. `zpjbtdjm/pong-heuristic-learning` (created 2026-06-06 04:45Z, HL with Codex on Pong) has no link to Sea or this team (see Unverified).

#### 2nd: TripCanvas (no team name given; the README says "Team TripCanvas")
- **Placing evidence:** Self-reported, two sources:
  1. Cody T.'s LinkedIn post (2026-06-07): "🥈 Our team won 2nd at the Sea × OpenAI Codex Hackathon 2026, and shipped TripCanvas".
  2. The repo README: "Team TripCanvas submission for the Sea x OpenAI Regional Codex Hackathon - Singapore".

  In the 3rd-place post's comments, Priyadharshan Kannan names Shaun Liew, Chye Zhi Hao and Cody T. as people he met at the hackathon.
- **What it does:** An AI-native travel planner. You paste 3 to 4 Instagram Reel links plus your dates, budget, origin city and preferences. Agents extract real places, research hotels, weather and routes, pick a hotel base and plan each day on a 3D Mapbox map. Booking ends in a payment flow where the human approves first (an AP2-style mandate, then an x402-style payment).
- **Build direction:** (2) AI-Native Products & Operations. Both the README and the YouTube description say so.
- **Tech:** FastAPI + SSE backend and Next.js App Router frontend. Agents use the OpenAI Agents SDK for extraction, research, hotel-base choice, narration and booking. Also uses the Apify Instagram Reel scraper, Open-Meteo and Mapbox GL JS. There are committed demo caches and `GET /demo-cache` for a reliable demo.
- **Team:** Cody T., Shaun Liew, Chye Zhi Hao. Repo contributors are `BrownBOBAsushi` (23 commits) and `shaunliew` (10).
- **Links:**
  - GitHub https://github.com/shaunliew/trip-canvas ✅ opened (README read in full)
  - YouTube https://youtu.be/EoAxPk6OCdo ✅ opened (oEmbed and watch page). Title "TripCanvas Demo Sea x OpenAI Regional Codex Hackathon", channel Shaun Liew (@shaunliew6007), uploaded 2026-06-08, 38 s, about 456 views. The description walks through the demo flow, the agents and the AP2/x402 payment.
  - LinkedIn, Cody T.: https://www.linkedin.com/posts/cody-t-733a38252_thankscodex-writtenbyme-activity-7469389461131476992-kdjv ✅ opened (the post reader)
  - LinkedIn, Shaun Liew: https://lnkd.in/p/g-FNQQCr ❌ not opened. It redirects to `shaunliew20_openai-sea-ainative-ugcPost-7469741491255418880`, which hits the sign-up wall.
  - Later rebuild: https://github.com/shaunliew/astrail-webmcp ✅ opened (see Not this series)
- **Repo facts:** created 2026-06-06T02:21Z, last push 2026-07-07, 0 stars, Python, homepage = the YouTube video.
- **Notes:** The README was edited after the event (last push 7 Jul) and never mentions the placing. Cody's post lists the judges as Chua, Kevin Chan, Ruimin He, Albert Yip, David Chen and Kelvin Ang.

#### 3rd: Shopee Live Producer (team "techbros")
- **Placing evidence:** Self-reported, two sources:
  1. Priyadharshan Kannan's LinkedIn post (2026-06-07): "my team placed 3rd at the Sea x OpenAI Regional Codex Hackathon Singapore".
  2. The repo description and README: "3rd place … built by team techbros … Singapore on 6 June 2026".

  In the comments, Allen Lu (who livestreamed the presentations) says the team had the cleanest UI "among the finalists".
- **What it does:** An AI "backstage producer" for Shopee Live. It answers buyer questions only when the answer is backed by product facts. It sends uncertain questions to the host, remembers the host's answers for the rest of the session, flags risky claims (medical, guarantees) and coaches the seller.
- **Build direction:** not stated.
- **Tech:** Next.js 15, React 19, Supabase Postgres + Realtime. A LangChain DeepAgent ("Stream Producer") calls a tool for product context and returns one of `auto_reply`, `escalate`, `warn` or `ignore`. After that, a grounding gate checks the answer: auto-replies need confidence ≥ 0.8 plus fact IDs that match real product rows. The sales coach is rule-based, not an LLM. The model is set by `STREAM_PRODUCER_MODEL` (default `openai:gpt-5.4`).
- **Team:** Priyadharshan Kannan, Poh Shi Sien, Dillon Tan, Bhvya Sahni. Repo contributors are `Dharshan2004` (12), `baobaocar-2` (1) and `claude` (1).
- **Links:**
  - GitHub https://github.com/Dharshan2004/shopee-live-producer ✅ opened
  - LinkedIn https://www.linkedin.com/posts/kpriyadharshan_openai-sea-codex-activity-7469403743986298880-SdJB ✅ opened (the post reader, with comments)
  - https://lnkd.in/p/gxgxCbqS ✅ opened. It redirects to the same post (ugcPost 7469403742438608898).
  - The README links to Tech in Asia (https://www.techinasia.com/sea-openai-unite-singapores-ai-builders-codex-hackathon) ❌ not opened (WebFetch is blocked for techinasia.com). It also links to TechNode (announcement only).
  - YouTube: none found.
- **Repo facts:** created 2026-06-06T01:18Z, last push 2026-07-13, 7 stars, TypeScript, MIT.
- **Notes:** The README says "100+ developers shipped 50+ projects". That conflicts with Sea's figures (40 teams, 144 people). The LinkedIn post says "More than 300 teams applied. Only 40 were selected".

### Top 5

The 4th and 5th places are not ranked in any source. Only one team says it was in the top 5 (besides 1st to 3rd).

#### Top 5: Synthetic Shoppers
- **Placing evidence:** Self-reported. Soong Shao Zhi's LinkedIn post (2026-06-14) says: "Top 5 at the inaugural Sea x OpenAI Regional Codex Hackathon". I found no second source for the placing. The repo below confirms the team and the date.
- **What it does:** An agent swarm of Singaporean shopper personas. They browse a Shopee-style listing and decide to buy or leave for a competitor. The system reports where and why they dropped off. Then it changes the price and photos and runs again to lift conversion.
- **Tech:** React dashboard and a Shopee-style storefront, a FastAPI simulation backend that drives the storefront with browser agents (with a mock fallback), and screenshots for each agent trace. Docker Compose runs it all. The README does not name a model.
- **Team:** Soong Shao Zhi, Lin Haoyue, Jaehyeok Choi, Lim Hur. Repo contributors are `lhurr` (Lim Hur, 16), `choiwab` (Jaehyeok Choi, 10), `ShaoZhi21` (Soong Shao Zhi, 8) and `hylinny` (7).
- **Links:**
  - LinkedIn https://www.linkedin.com/posts/soongshaozhi_openai-sea-shopee-activity-7471826275557326848-YMMm ✅ opened (the post reader)
  - GitHub https://github.com/choiwab/synth-shoppers ✅ opened (NEW, not in the brief)
- **Repo facts:** created 2026-06-06T02:17Z, last push 2026-06-06T08:58Z (no changes after the event), 3 stars.
- **Notes:** The README does not name Sea or OpenAI. It counts as this event because the LinkedIn post, the matching contributor names and the creation date all line up.

#### 5th top-5 team: NOT FOUND
- Candidate: **AdaptLink** (`simer05/Sea_x_OpenAI`). The repo and the author's site both say "Regional Finalist". "Finalist" probably means it was one of the 40 selected teams, not a top-5 finish. Top 5 is unconfirmed.
- Why it is still missing:
  - LinkedIn profile pages return HTTP 999 to the post reader after a few requests, so I could not read the teams' recent posts.
  - Web search indexes almost no LinkedIn posts about this event.
  - No official list exists.

### Other participants (verified as this event)
- **SeaLaunch AI.** Repos: https://github.com/mayimian123/CodexHackathon_SEALaunch ✅ (created 2026-06-06 05:18Z, 4 stars, 1 contributor) and the team repo https://github.com/jason524w/hackton-shopee ✅ (created 2026-06-06 01:21Z, by jason524w, Wlala1 and mayimian123; README says "Sea × OpenAI Codex Hackathon — 电商赛道"). Seven agents (market, sourcing, margin, risk, listing, packaging, committee) turn a seller brief into a Shopee launch pack. The demo uses mock data. The README says "319 teams applied, with 40 team slots". Demo: https://codexhackathon-sealaunch.vercel.app/ ❌ not opened. Pitch: https://sealaunch-pitch.vercel.app/ ✅ opened (shell page only, no content).
- **TrustPatrol.** https://github.com/Qingyu255/TrustPatrol ✅ (description "Sea x OpenAI Regional Codex Hackathon - Singapore"; created 2026-06-06 01:07Z, last push 08:10Z, by Rpkw789, Qingyu255 and Tania Foo). A trust-and-safety agent that flags counterfeit risk by watching how listings change over time (for example, a brand added after approval or a price drop). It runs as a sequential Google ADK workflow on OpenAI through LiteLLM, next to a mock "Copee" marketplace.
- **AdaptLink.** https://github.com/simer05/Sea_x_OpenAI ✅ (description "Sea x OpenAI Codex Hackathon, Regional Finalist"; created 2026-06-06 01:02Z, last push 10:11Z, 1 star; by abhipray-chavan, Ananya Yadav, Simerjit Kaur Nath and Prithvi Nishal). A Shopee seller dashboard for before and after launch, plus an "ACP-SEA Bridge" shopping agent. Vision fills in the listing form from a photo. Demos are on Vercel and Fly; the data is mock. Author site https://simer05.github.io ✅ says "Regional Finalist, Codex Hackathon … team of 4".
- **Claim-Integrity Agent (Group 14).** NEW: https://github.com/onepang04/openai-x-sea-hackathon-group-14 ✅ (description "OpenAI x Sea Hackathon Group 14"; created 2026-06-06 02:00Z, last push 08:51Z; by findingfaey, onepang04, Chrogain and Archdaraider). Triage for Shopee refund claims: an OpenAI vision check, image-reuse hashing and behaviour rules combine into a 0–100 risk score with a written explanation, and a human makes the decision. Stack: React, Express and TypeScript. The portfolio of contributor Archdaraider (Justin) lists "Regional Codex Hackathon".
- **Tandem.** NEW: backend https://github.com/noth-k/tandem ✅ (description "openai x sea hackathon"; created 2026-06-06 02:10Z, last push 08:50Z). Frontends https://github.com/clarissatjx/stop-sign ✅ (created 01:20Z) and https://github.com/yyanyee/seaopenai-stopsign ✅ (created 08:58Z). Contributors: yyanyee, clarissatjx, jianchenglow, noth-k and jiancheng37. An AI co-host for live-commerce sellers with four agents: audio promo parser (OpenAI Realtime transcription), chat classifier, responder that asks the seller to approve, and post-stream debrief. Express backend, optional DynamoDB.
- **MA-KDS Hackathon App.** https://github.com/timhye/sea-openai-hackathon ✅ (created 2026-06-06 01:21Z, last push 08:58Z; by TheKJH, rexkoh425 and timhye). FastAPI + Next.js "task-agent" app. The weakest match here: only the repo name says Sea + OpenAI, and the README never mentions the event. The creation time fits the event day.

### Sources
- Sea recap, 22 Jun 2026: https://www.sea.com/news/407 ✅. Sea–OpenAI partnership release: https://www.sea.com/news/406 ✅. Neither names winners.
- Luma event page: https://luma.com/kv0kks2a ✅
- NUS listing: https://www.nus.edu.sg/cfg/events/details/ff6c6d470a79422888c2e0556d37cabd ❌ (WebFetch got an empty page). The search snippet gives the venue as Shopee Building, 5 Science Park Drive.
- Business Times via DPEX, 11 Jul 2026: https://www.dpexnetwork.org/news/view/7XBMu38ywZicxirKvGJTvh ✅ (preview only, behind a paywall)
- Series site: https://codexhackathon.sea.com/ ✅ (Vietnam page only, nothing about Singapore)
- LinkedIn posts: listed under each project above. They were read with `scratchpad/tools/the post reader` (JSON-LD). Raw HTML and the extracted text are in `scratchpad/research/rawli/` and `scratchpad/research/li/`.
- READMEs: saved in `scratchpad/research/readmes/`.

Unverified and out-of-series items for Singapore are in [Unverified](#unverified-all-editions) and [Not this series](#not-this-series-all-editions).

## Taiwan (12 September 2026)

Times are UTC unless marked "local" (Taipei, UTC+8).

### Event facts (verified)
- **Name:** 蝦皮購物母公司 Sea x OpenAI 黑客松亞太區系列賽 / Regional Codex Hackathon Taiwan. Sat 12 Sep 2026, Taipei International Convention Center (TICC), 4F 鳳凰廳 (Phoenix Hall).
- **Size:** 600+ people registered (Mirror Media, CTEE); "200+ teams of 3-4" registered (LTN weekly). 100+ people reached the one-day final. A search snippet from a LinkedIn post by a Shopee judge (Monica Mu, not opened) says 30 teams made the finals. The 長照 Agent deck says "第九組" (Team 9).
- **Day timeline** (local, from team repo `COMPETITION.md`): 09:00 check-in, 09:40 opening, **10:35-17:35 coding window**, 17:35 submit, 17:50 Round 1, 19:45 Top 5 Round 2, 21:10 awards.
- **Judging** (copied into a team repo from the official briefing, `competition_info/`):
  - Round 1: teams present in rooms to judge panels. 6 min demo/pitch + 2 min Q&A. The top 5 go to Round 2.
  - Round 2: the top 5 pitch on the main stage. 6 min + 3 min Q&A. The top 3 are announced after it.
  - Six criteria: (1) problem/solution fit, (2) build quality ("it must work; product and code, not slides"), (3) insight and novelty, (4) real-world value based on the live demo, (5) fit with at least one build direction, (6) **depth of Codex use**.
- **Rules:** All work is done on site. You may build on an existing project only in a **new public repo**, with a link to the old repo and a clear list of what was built during the event. Submit by 17:35 via Google Form: public GitHub repo, a written description (problem, solution, build direction, how Codex was used), an optional demo link, and the OSS or prior work used.
- **Credits:** USD 100 API + USD 100 Codex credits per person, with top-ups at the IT desk (team `COMPETITION.md`).
- **Models seen:** Press and two repos name "GPT-6 Astra" (`gpt-6-astra`). The 長照 Agent deck names "GPT-5.6 luna".
- **Judges/guests (press):** Sea and OpenAI technical leads. 林俊秀 (Director, Digital Industry Administration, MODA) was a finals judge. Awards were presented by 李毓晨 (GM, Shopee TW/PH), 林俊秀 and Jon Sugihara (OpenAI APAC).

### Winners

#### 1st: TurnDeal (team: Mu-En Chiu, Yung-Chi "Kiki" Huang, Jonathan Peng, Ling-Cheng "Joshua" Tseng)
- **Placing evidence:** **Press**: Mirror Media, LTN, CTEE, Limedia (all ✅) and Chinatimes (snippet). **Self-reported**: repo description, YouTube title, case study, Tseng's LinkedIn post (quoted on jerryeml's profile page).
- **What it does:** A buyer describes a need and a budget in natural language. A buyer agent turns this into constraints, then negotiates privately and in parallel with up to 5 seller agents, which offer bundles, faster delivery, gifts or warranties, not only lower prices. The backend validates the offers, ranks them and shows them as swipeable "Deal Cards". The buyer makes the final choice, which goes to a simulated ACP test checkout.
- **Build direction:** Not stated explicitly. It fits Autonomous and Adaptive AI, and AI-Native Products and Operations (e-commerce).
- **Tech:** Node.js 24, Express, React + Vite, SQLite (sql.js), Ajv JSON Schema contracts, Playwright, OpenSpec. Pipeline: Formatter → Orchestrator → 5 isolated Buyer↔Seller branches (synchronized rounds, private seller policies) → Offer Validator (22 checks) → Evaluator → buyer decides. Deterministic offline mode with model fallbacks. 120 synthetic listings, scoped to a wireless mouse plus mouse pad. Sponsored data is kept out of ranking.
- **Team:** 邱沐恩 Muen Chiu, 黃詠綺 Kiki Huang (Yung-Chi Huang), 彭祈恩 Jonathan Peng, 曾令城 Joshua Tseng (Ling-Cheng Tseng), per the YouTube description. Students at NYCU and NCKU (GitHub bios).
- **Links:**
  - ✅ GitHub https://github.com/muen1019/TurnDeal · site https://muen1019.github.io/TurnDeal/
  - ✅ PR https://github.com/muen1019/TurnDeal/pull/6 ("Polish README branding" by ki225, merged 2026-09-15; rewrote the README around the 1st-place result)
  - ✅ Case study https://muenchiu.com/en/projects/turn-deal (says "Champion", team of 4, Node/React/SQLite)
  - ✅ YouTube https://www.youtube.com/watch?v=M061XBo8QGg: "🏆1st Place – Sea × OpenAI Hackathon Taiwan 2026 | Project: TurnDeal", channel Jonathan Peng, uploaded 2026-09-15, 65 s product demo (need → negotiate → deal).
  - ✅ LinkedIn post (Sasha Denisov, 2026-09-15) https://www.linkedin.com/posts/aleks-denisov_nice-when-a-talk-turns-into-something-that-activity-7505677044501094401-p248. He is not a team member. He spoke at COSCUP about agents lacking negotiation, and says the team built it "in a day" and "won first place at the Sea × OpenAI hackathon".
  - ✅ https://tw.linkedin.com/in/jerryeml: profile of BoRu He, **not a team member**. WebFetch showed he *liked* Tseng's post: "我們以 TurnDeal 拿下「蝦皮購物母公司 Sea × OpenAI 黑客松亞太區系列賽台灣站」第一名了！"
  - ❌ https://www.linkedin.com/in/aleks-denisov/, https://www.linkedin.com/in/muen1019/, https://tw.linkedin.com/in/poching-chiu-b89999b1, https://uk.linkedin.com/in/taju95: not opened (HTTP 999). Search snippets show the same "我們(以 TurnDeal)拿下「蝦皮購物母公司…" text. Most likely these are also likes or reposts, not team members.
- **Repo facts:** created 2026-09-12 01:40 (09:40 local), last push 2026-11-15, 3 stars. Contributors: jonathan0626 (22), ki225 (20), muen1019 (19), itisJoshuaTseng (2).
- **Notes:** The internal package name is `offermesh`. The repo is still being developed two months later, so the current code is more than the hackathon build.

#### 2nd: We Keep the Dawn (team name unknown; repo owner 蔡/TSAI, CHI-HSUN)
- **Placing evidence:** **Press**: Mirror Media ✅, LTN ✅, CTEE ✅, Limedia ✅, Chinatimes (snippet). There is no self-reported claim in the repo.
- **What it does:** A 2D spaceship survival and management sim: 4 crew, 20 greenhouse plots, and limited water, oxygen, food and power. Three AI agents coordinate crops and crew every simulated hour. The player watches the agents' public reasoning and can pause, change the speed or change resources, then see how the agents re-plan.
- **Build direction:** The concept PDF frames it as Autonomous and Adaptive AI ("Autonomous Closed-Loop Life Support & Mission Planning", agentic re-planning vs rule-based AIoT) plus Deep Domain AI (space agriculture × nutrition × circular life support).
- **Tech:**
  - Frontend: React 18, TypeScript, Vite, PixiJS v8, Zustand, Tailwind, Recharts.
  - Backend: Python 3.11, FastAPI, Pydantic v2, asyncio, WebSocket, SQLite.
  - Agents: a **Core Agent** (planner/decider, `GPTDecisionModel`, up to 3 negotiation rounds) plus **Plant** and **Human** specialist agents as HTTP `/discuss` services. A bridge gives world snapshots to Core. The backend validates every plan and settles each tick, so the world stays authoritative. A MOCK fixture mode is included for demos.
- **Team:** Only TSAI, CHI-HSUN (GitHub maplenight0918, commit name "Syun") is public. The code mentions teammates' modules ("沿用隊友的 CoreAgent…").
- **Links:**
  - ✅ GitHub https://github.com/maplenight0918/WeKeeptheDawn (new, found by repo search)
  - ✅ concept PDF in the repo (`OpenAI Hackathon.pdf`, 17 pages, early "Space Greenhouse" design)
  - ❌ Chinatimes https://wantrich.chinatimes.com/news/20260913900098-420501: HTTP 403. Its content is confirmed by the search snippet and 4 other outlets.
  - ✅ LTN https://ec.ltn.com.tw/article/breakingnews/5572426
  - No demo video or LinkedIn found.
- **Repo facts:** created 2026-09-12 02:04 (10:04 local), last push 2026-09-12 09:29 (17:29 local, inside the window). 2 commits ("Initial import of Space Greenhouse" at 17:01 local, then a README update), about 400 files. 0 stars. 1 contributor.
- **Notes:** The match to the 2nd-place entry rests on the exact name and description plus the date, not on a placing claim. The README says early docs used the name "Space Greenhouse". The code was built elsewhere (team branches) and imported in one commit.

#### 3rd: 長照 Agent (Long-term Care Agent), "第九組" (Team 9)
- **Placing evidence:** **Press**: Mirror Media ✅, LTN ✅, CTEE ✅, Limedia ✅. The team's own deck in the repo is titled "長照 AGENT" with Sea + OpenAI logos. It links the repo to the winning entry, but it does not claim the placing.
- **What it does:** A chat agent for Taiwanese families. It turns natural-language descriptions of an elder's situation into a care profile and a long-term-care (長照 2.0) application draft, then fills and submits the application. A separate admin app lets care-management staff see emergency-triage alerts and take over cases ("Case 360"). The pitch line is "不是告訴你下一步，而是幫你把下一步持續做完" ("not telling you the next step, but finishing it for you").
- **Build direction:** Not labelled. It fits Deep Domain AI (Taiwan LTC law and process) and AI-Native Products and Operations.
- **Tech:**
  - 4 Next.js apps (user 3000, admin 3001, shared API 3002, application 3003), Neon PostgreSQL + Drizzle.
  - OpenAI Agents SDK, with NDJSON streaming for chat. Function tools `collect_application_intake` and `update_application_package`. Rolling chat summaries (80 → keep 20).
  - A structured-output emergency-triage classifier (normal / follow_up / emergency) runs in parallel with every chat message.
  - "Computer Tool" form auto-fill (commit log). OpenAI Images API for illustrations.
  - The deck names the model "GPT-5.6 luna".
- **Team:** 羅子祐, 范禎宸, 陳佳朋, 林郁盛 (deck cover). GitHub: tar-ooo-ooo (commit name 林郁盛), alvinlo62 (Alvin Lo), tiffanyfan1015 (Tiffany Fan, NYCU CS), harryjia1007. The GitHub and deck names do not map one-to-one.
- **Links:**
  - ✅ GitHub https://github.com/tar-ooo-ooo/sea-openai-hackathon-2026
  - ✅ deck `Sea x OpenAI Hackthon.pdf` (13 slides, uploaded 2026-09-14)
  - ✅ prep repo https://github.com/tar-ooo-ooo/sea-openai-hackathon-2026-demo: created 2026-08-22, last push 2026-09-10, no README content. A pre-event prototype ("長照大禮包" with Agents SDK). The event repo does **not** link to it, which the rule on prior work may have required.
  - ❌ https://tiffanyfan.com/ was opened, but the homepage does not mention the event.
- **Repo facts:** created 2026-09-12 02:24 (10:24 local), last push 2026-09-14 (deck upload). 76 commits, nearly all between 10:27 and 17:30 local on the 12th. 0 stars. Contributors: tar-ooo-ooo (41), alvinlo62 (19), tiffanyfan1015 (15), harryjia1007 (1).
- **Notes:** The README is a detailed engineering doc in Chinese. It is safety-heavy: fictional data only, session auth, CORS allowlists, and triage "not a medical diagnosis".

### Top 5
Four of the five are known. The official 4th/5th order is not published; press names only the top 3.

#### Top 5: SARRA, Self-Adaptive Return and Refund Agent System (Yu Lun "Allen" Hsieh, Sin Yuan Lin, Yu-Ting Lin)
- **Placing evidence:** **Self-reported**, ✅ LinkedIn post by Yu Lun (Allen) Hsieh, 2026-09-19: "our team reached the finals and finished in the Top 5 at the 2026 Sea x OpenAI Regional Codex Hackathon Taiwan". There is no second source.
- **What it does:** It automates e-commerce return and refund decisions against written policy, with humans in the loop. Cases that cannot be resolved go to a human reviewer.
- **Build direction:** Implied Autonomous and Adaptive AI (a "governed learning loop") plus AI-Native Operations.
- **Tech:** A LangGraph workflow with 3 agents:
  - Intake: structures the request and asks follow-ups.
  - Resolver: RAG over policies plus governance-approved "Operational Memory".
  - Reviewer: reviews independently, with a revision limit, then escalates.
  - Learning loop: resolve → distil experience → human approves → reuse. Learned knowledge never overrides policy.
  - Microservices (Web / API / Agent), Redis Streams, PostgreSQL + pgvector.
- **Team:** Yu Lun (Allen) Hsieh, Sin Yuan Lin, Yu-Ting Lin.
- **Links:**
  - ✅ post https://www.linkedin.com/posts/yylunxie_ai-aiagents-ecommerce-activity-7506990200393379840-Cjuz
  - ❌ profile https://tw.linkedin.com/in/yylunxie (HTTP 999)
  - ❌ https://tw.linkedin.com/in/michael3abc (Sin Yuan Lin, HTTP 999)
  - No repo found. GitHub searches for "SARRA" and "refund agent" in Sep 2026 found nothing.
- **Notes:** An unrelated "SARRA" won 3rd at a lablab.ai IBM watsonx hackathon in Nov 2025. Do not confuse them.

#### Top 5: Weave In
- **Placing evidence:** Self-reported. The README badge reads "Top 5 of 30 finalist teams — 2026 Sea x OpenAI Regional Codex Hackathon Taiwan" ✅. The teammate résumé [TakalaWang/resume](https://github.com/TakalaWang/resume) says the same (found by the sweep, not opened by us).
- **What it does:** "Keep the thread. Weave everyone in." A meeting tool with live captions and agents (Muse, Omni) that draft questions and speak, with approval and floor-control state for each room.
- **Tech:** OpenAI captions, question drafting and speech, plus GPT-Live sessions; Gemini for private analysis and as the preferred caption provider; a Cloudflare signaling Worker with Durable Objects; headless-browser transcription core.
- **Team:** Contributors skyhong2002 (30), JacobLinCool (28), TakalaWang (26), Buffett111 (6).
- **Links:** GitHub https://github.com/JacobLinCool/Weave-In ✅ · site https://weave.nycu.ai (not opened)
- **Repo facts:** Created 2026-09-12T02:40Z (event day). Last push 2026-11-12 (still developed after the event).
- **Notes:** With Weave In, all five Taiwan finalists are known: TurnDeal, We Keep the Dawn, 長照 Agent, SARRA, Weave In. "30 finalist teams" means 30 teams competed on the day.

### Other participants (verified as this event)
- **Adaptive Scheduler Arena (SP-01 Scheduling Arena).** https://github.com/nrnmnrn/Sea_x_Openai-Adaptive_Scheduler_Arena. Created 2026-09-12 02:29, last push 09:43 (17:43 local). 30 commits, 13 issues/PRs, 0 stars.
  - **Event link:** The repo name says Sea x OpenAI. `COMPETITION.md` names the Taiwan event at TICC.
  - **What it does:** A Gradio job-scheduling simulator. When a workload change (e.g. a flash sale) makes jobs expire, an agent first re-tests the verified "Skills" (FIFO/SJF/Priority/EDF) in a sandbox. If all fail, a Planner + Critic loop writes up to 5 Candidate policies with `gpt-6-astra` (Responses API). Passing policies are added as new Skills automatically. Direction: Autonomous and Adaptive AI.
  - **Team:** Numur / nrnmnrn (LinkedIn yu-chiao-lin-009217245, not opened, HTTP 999), 江咏宸 (neojks, NTHU), ChiashenHsu, NerdyClaush, Willy92629.
  - **Extra value:** It holds the official judging criteria, process, rules and submission details (see Event facts). The team used heavy spec-first docs (PRD, sub-PRDs, ADRs, tickets).
- **SQL Performance Agent (SSMS extension).** https://github.com/Abao-zzz/sea-openai-hackathon-2026. Created 02:27, last push 09:24 on 2026-09-12. Commits: codex (7), paopa / Pao Sheng, Taipei (2).
  - **Event link:** Repo name, created on the event day, and the README maps the work to the three build directions.
  - **What it does:** A SQL Server stored-procedure optimizer: scan → call graph → AI rewrite → AST, result-hash and logical-reads checks → versioned human-approved apply/restore.
  - **Codex use:** The README says the team used about 183M tokens.
  - **Stack:** C#/.NET 10 local service + SSMS 22 VSIX.
  - **Notes:** It is developer-tool B2B, not e-commerce. paopa's LinkedIn (pao-sheng-wang-68064a19a) was not opened (HTTP 999).
- **Best Closer / 即時成交教練 (real-time sales coach for gym consultations).** Two repos, probably the same team (not confirmed):
  - https://github.com/CWLiang/best-closer: description "2026 Sea x OpenAI Regional Codex Hackathon". Next.js, deployed at best-closer.vercel.app. Contributor 0xAaronTK (14).
  - https://github.com/girofu/best-closer-coach: "Sea x OpenAI 黑客松亞太區系列賽 — 2026-09-12（台灣場）".
  - **What it does:** A live transcript feeds two lanes (per-utterance judgement, plus background stage scoring). A pure-function state machine drives 4-colour coaching lights, for example flagging health claims banned by Taiwan's Food Safety Act §28.
  - **Notes:** The README follows the prior-work rule. It links a private earlier repo (best-closer-poc) and lists what was built during the event.
- **SmartTrip (team "magnitude-6.6").** https://github.com/Eurussa/magnitude-6.6. Description "Sea x OpenAI Taiwan Hackathon 2026". Created 01:56, 1 squashed commit (Eurussa).
  - **What it does:** Multi-day trip re-planning. The user writes "it will rain at Disney the day after tomorrow, swap days?" An LLM parses this with strict JSON schema, and a replanner (Responses API) proposes A/B/C plans with weather (Open-Meteo) and preference learning.
  - **Stack:** FastAPI + React.
- **Department-feedback workflow analyser ("Seax Backend").** https://github.com/EddieLiu58/seaxopenai2026-10. Created 02:43, last push 09:24, 2026-09-12. EddieLiu58 (劉彥廷, NDHU, Taiwan) 17 + namavailable 7.
  - **What it does:** A Java/Spring Boot backend with PostgreSQL that turns a process document (e.g. a refund flow) into a workflow dependency graph. It assigns steps to departments using an org "GlobalMemory", uses OpenAI analysis, and learns from close-out feedback. It also has a frontend.
  - **Event match:** Weaker than the others. Only the repo name ("seaxopenai2026") and the date/place fit; the README does not name the event. The "-10" might be a team number (unconfirmed).

### Sources
- Press (✅ opened):
  - Mirror Media https://www.mirrormedia.mg/story/20260913prf001
  - LTN https://ec.ltn.com.tw/article/breakingnews/5572426
  - CTEE https://www.ctee.com.tw/news/20260915700898-430503
  - Limedia https://www.limedia.tw/edu/73873/
  - Technice (pre-event) https://www.technice.com.tw/issues/ai/250990/
- Press (❌ not opened):
  - Chinatimes https://wantrich.chinatimes.com/news/20260913900098-420501 and https://wantrich.chinatimes.com/news/20260915900203-420501: HTTP 403, snippet only.
  - Stuff Taiwan https://www.stufftaiwan.com/2026/09/14/…: HTTP 403, snippet mentions GPT-6 Astra.
  - LTN weekly https://ec.ltn.com.tw/article/paper/1770619 (200+ teams): snippet only.
  - NUTN notice https://iic.nutn.edu.tw/newsview_339.html (venue/hall): snippet only.
- Official: https://codexhackathon.sea.com/ (✅, now Vietnam, no TW results). https://shopee.tw/m/seaxopenai-hackathon-tw (✅ fetched, empty page).
- LinkedIn (✅ via the post reader / WebFetch):
  - aleks-denisov post
  - yylunxie post
  - tw.linkedin.com/in/jerryeml (profile meta + liked post)
- LinkedIn (❌ HTTP 999/429): every other profile listed above.
- GitHub: all repos above (READMEs read in full, plus metadata, contributors, commits). The decks/PDFs in WeKeeptheDawn, tar-ooo-ooo and SnapeeTeam were read. The competition docs in nrnmnrn/…/competition_info were read.
- YouTube: https://www.youtube.com/watch?v=M061XBo8QGg (✅ oEmbed + page metadata). Snapee https://youtube.com/shorts/HFQ6ikks_VA (❌ oEmbed returned "Not Found").

Unverified and out-of-series items for Taiwan are in [Unverified](#unverified-all-editions) and [Not this series](#not-this-series-all-editions).

## Vietnam (31 October 2026)

Shopee Vietnam office, Sai Gon Ward, Ho Chi Minh City. Event day 08:30–21:00; build time 10:00–17:00 (7 hours); winners announced in the evening.

**Status of results:** Sea and OpenAI have published **no winners list** that we could find, and the event page (codexhackathon.sea.com) shows the prize table only. At first all press found was from before the event. Since then, **VietnamNet (18 Nov) named the 1st place**: [Vietnamese developers showcase AI innovations at Sea-OpenAI Codex Hackathon](https://vietnamnet.vn/en/vietnamese-developers-showcase-ai-innovations-at-sea-openai-codex-hackathon-2576374.html) (text read through search results). It says Team Vivant won with "Bioweave – Turns a Biology Question into a Checked 3D Model" and received US$30,000 in credits, that the field was 345 registered teams with 1,300+ applicants, that 40 teams competed and 5 reached the final round, and that all five finalists got ChatGPT Pro. The article does not name 2nd or 3rd. Those still come from team posts and repos.

**Field size (self-reported, consistent across sources):** about 1,500 applications, 40 teams on site, and 5 finalists who pitched on stage to 4 judges.
- Long Quan Ton's LinkedIn post (Alodi, 1 Nov, opened) says: "nearly 1,500 applications … Top 40 onsite teams … Top 5 Finalists to pitch before 4 esteemed judges".
- Lucas Lam's post says "From a Top 40 idea".
- hungkhuu404's GitHub profile says "Top 40/400". The 400 may count teams and the 1,500 individuals; not confirmed.

**Format (self-reported):** Round One judged at tables in rotation. A Top 5 then pitched on stage. Top 5 teams got an organiser email ("Congratulations on being part of the Top 5…") with a prize-activation form due 9 Nov 2026.

### Winners

Placing summary (best evidence available):

| Place | Project (team) | Evidence |
|---|---|---|
| 1st | **BioWeave** (team Vivant; 3D biology models from a checkable AI spec) | **Press** (VietnamNet, 18 Nov) + self-reported (LinkedIn post, portfolio) |
| 2nd | **Estagent** (MLIoT_Estagent) | Self-reported, twice (team LinkedIn post, opened; MLIoT Lab post of 4 Nov, "second prize") |
| 3rd | **Alodi** (Develarper): "Top 5 Finalist" and "Top 3 Overall". Yoshio Nomura's post of 31 Oct says "Third prize", so 3rd is now stated in words | Self-reported (repo + two team LinkedIn posts, opened) |
| Top 5 | **Guardian AI** | Self-reported, backed by a screenshot of the organiser's Top 5 email |

#### 1st: BioWeave (team Vivant; repo owned by Cao Quoc Viet)
- **Placing evidence:** **Press** (VietnamNet, 18 Nov: Team Vivant, BioWeave, 1st, US$30,000 in credits) plus self-reported. Khôi Phạm Ngọc's LinkedIn post of 2 Nov ([link](https://www.linkedin.com/posts/khoipn21_seaxopenaihackathon2026-hackathon-openai-activity-7522843060494589953-gNYA)) says "My team and I won first place at the Sea x OpenAI Codex Hackathon Vietnam 2026" and describes BioWeave. The team name is **Vivant**. Team member Pham Ngoc Khoi's portfolio data says: "First place at the Sea x OpenAI Codex Hackathon Vietnam 2026" and "1st of five finalists" ([khoipn21/portfolio-v4 `src/data/user-data.ts`](https://github.com/khoipn21/portfolio-v4) ✅ read). A LinkedIn search snippet mentioning "94 model packages" matches the same project. The LinkedIn profile https://vn.linkedin.com/in/kane06092004 also claims 1st and a "Top 5 final" (❌ HTTP 999, snippet only), probably from the same team, but this is not confirmed.
- **What it does:** A web platform for 3D biology models. AI writes a spec you can check, the browser builds the model, and the community verifies it. Every model part carries an ontology ID (Uberon, Cell Ontology, Gene Ontology, Plant Ontology), and every size and colour cites a source. Automated checks run first. Then a separate pass reviews the render, so the agent that builds a model never approves it. AI mesh results land as Drafts until a person reviews them.
- **Build direction:** Not stated (fits Deep Domain AI).
- **Tech:** A Codex skill for biology modelling with QA gates. An AI mesh pipeline researches a subject, draws a reference image and produces one 3D object in under two minutes, with one paid generation call per run. The demo library has 94 model packages, 76 of them generator-built and split into named, selectable parts.
- **Team:** Repository owned by Cao Quoc Viet. Pham Ngoc Khoi (khoipn21, https://portfolio.khoipn.com) owned the 3D pipeline. Other members not found.
- **Links:** GitHub: private · demo video on https://portfolio.khoipn.com (homepage, #awards; not opened) · portfolio repo ✅
- **Notes:** The repo is private and there is no public deployment. This is also the "Khoi Pham" whose profile came up in search for Alodi's post text. That was a search-engine mix-up, not a sign the two teams are connected.

#### 2nd: Estagent (team MLIoT_Estagent)
- **Placing evidence:** Self-reported, twice. The HCMUT EE Machine Learning & IoT Lab posted on 4 Nov that MLIoT_Estagent won second prize, at Shopee Vietnam's office in Ho Chi Minh City on 31 Oct 2026 ([link](https://www.linkedin.com/posts/mliotlab_mliotlab-hcmut-sea-activity-7523635557223014401-ouhQ)). It ties the post to Vietnam and the date, and lists Đặng Như Phước (team leader), Lê Trần Tấn Phát, Thái Hoài An and Hoàng Minh Quân. Quan Hoang's LinkedIn post, 2026-11-02 ✅ opened (via the post reader; https://lnkd.in/p/gaerKnbt → linkedin.com/posts/quan-hoang-936356334_…-7523016011684687873). The text says: "our team, MLIoT_Estagent, won 2nd place at the SEA × OpenAI Codex Hackathon 2026! 🥈". Two commenters (Thomas To, Hung Vu Gia) congratulate them on "2nd prize/2nd place". The post does not name Vietnam or the date. The match to Vietnam rests on these points: the repo name `SeaOpenAI_MLIoT_Estagent`, both repos created 31 Oct 2026, the post dated 2 Nov, and Vietnamese team members and comments.
- **What it does:** Builds an explorable property tour from listing photos, panoramas and an optional floor plan. OpenAI turns the captures into a structured scene plan. The creator approves the layout, a local Blender worker builds a textured single-floor "dollhouse" model, and Three.js renders it. Visitors move between 3D and panorama checkpoints, hear narration and ask questions grounded in the published tour.
- **Build direction:** Not stated.
- **Tech:** Python 3.13 FastAPI, LangGraph (checkpointed graph with human review steps), OpenAI (planning, vision, text, TTS, visitor Q&A; Structured Outputs), Blender CLI worker, Three.js 0.180, SQLite outbox, MinIO. The README says the geometry is "approximate authored geometry, not metric photogrammetry".
- **Team:** Quan Hoang (PM), Dang Nhu Phuoc, Hoài An Thái, Phát Lê Trần Tấn.
- **Links:** GitHub https://github.com/PhuocDang2104/MLIoT_Estagent_Codex ✅ · stub repo https://github.com/hoaianthai345/SeaOpenAI_MLIoT_Estagent ✅ (no README) · demo https://estagent.duckdns.org ✅ (HTTP 200) · LinkedIn post ✅ · YouTube: none found. The user's brief called the lnkd.in link a "2nd place demo video", but the post has **no video**, only text.
- **Repo facts:** MLIoT_Estagent_Codex was created 2026-10-31T03:29Z and last pushed 2026-10-31T09:53Z (all work on event day). 0 stars. Contributors: hoaianthai345 (116 commits), phatle0106 (22), PhuocDang2104 (18). The stub repo was created 2026-10-31T03:25Z.
- **Notes:** Closest analogue to TrueSize AR among past editions: photos in, a 3D model out, a viewer in the browser.

#### 3rd: Alodi (team Develarper)
- **Placing evidence:** Self-reported, from the team's own sources. Also: Yoshio Nomura (team lead) posted on 31 Oct "Third prize at the Sea × OpenAI Regional Codex Hackathon in Ho Chi Minh City" ([link](https://www.linkedin.com/posts/bennedictquanton_activity-7522325848742486017-3Taa)), which says it in words. Earlier evidence:
  - Repo description: "Top 3 Overall at Sea × OpenAI Regional Codex Hackathon 2026". README footer: "Team Develarper · Sea × OpenAI Regional Codex Hackathon, Vietnam · 31 October 2026".
  - Long Quan Ton's LinkedIn post, 2026-11-01 ✅ opened via the post reader (https://lnkd.in/p/diKH6KcV → linkedin.com/posts/bennedictquanton_seaxopenaihackathon2026-…-7522672964186570752). Headline: "🥉 Placed Top 3 Overall at the Sea x OpenAI Regional Codex Hackathon!" Body: "Top 40 onsite teams … Top 5 Finalists … Top 3 overall finish".
  - The exact rank (1st, 2nd or 3rd) is never stated in words. The 🥉 emoji and the other teams' 1st and 2nd claims point to **3rd**. No official source confirms this.
  - Earlier, web search attributed the same text to "Khoi Pham" (linkedin.com/in/phkhoi). That looks like a search-engine misattribution, since the text matches Long Quan Ton's post word for word.
- **What it does:** A recovery system for failed last-mile deliveries in Vietnamese e-commerce (Shopee Express context). One shipper tap (No answer / Rescheduled / Refused) starts buyer outreach: chat first, then a disclosed AI voice call in Vietnamese. The answer becomes a structured "context card" (time window, drop-off point, stand-in receiver) for the next attempt. Backend rules decide what is applied: call hours 08:00–20:30, at most 2 calls, auto-apply only at confidence ≥ 0.85. Unclear cases go to customer service.
- **Build direction:** Not stated; it fits Autonomous & Adaptive AI.
- **Tech:** Next.js 16 / React 19 / Tailwind 4; FastAPI, SQLAlchemy, SQLite, Alembic, a durable scheduler. OpenAI: GPT-Live-1 (voice), GPT-6.1 Terra with Structured Outputs (extraction) and GPT Transcribe (memos) are "in this build". The Decisions API, Agents SDK, Evals and gpt-oss-20b are "production design" only. The README says it is "one agent with four tools plus a Policy Guard", not multi-agent. 255 tests, with OpenAI simulated. A 3:30 story film is in the repo (`web/public/video/alodi-story.mp4`). The submission includes a brief, a report, a numbers document and a 15-slide deck.
- **Team:** Nomura Yoshio (Team Lead, presenter), Long Quan Ton (PM, AI Engineer), Khanh Tuong Huynh (Applied AI SWE), Thanh Loi Tran (Data/Backend).
- **Links:**
  - GitHub https://github.com/BennedictQuanTon/Alodi-Regional-Codex-Hackathon-2026 ✅. The old "Alodi-ackathon-2026" name returns 404.
  - Mirror https://github.com/khanhtuongnakitomo/TeamDevelarper_Alodi_RegionalCodexHackathon ❌: 404 now (deleted or private). Search results still show its PR #18.
  - Planning repo https://github.com/UniverseScripts/regional-codex ✅
  - Demo https://alodi-ai-system.vercel.app ✅ (200). The older https://alodiagent.vercel.app ❌ returns 404 now.
  - "Report" https://github.com/UniverseScripts/regional-codex/issues/30 ✅
  - LinkedIn (Long Quan Ton) ✅. YouTube: none found.
- **Repo facts:** Created 2026-10-31T02:49Z, last push 2026-11-02T13:56Z, 3 stars. Contributors: BennedictQuanTon (59), khanhtuongnakitomo (9), LouisTran1701 (4), UniverseScripts (4).
- **Notes:**
  - Issue #30 is **not a placing report**. It is the team's pre-event design doc, dated 25 Oct 2026, with teammate review in the comments. Their earlier ideas were "ExceptionPilot" and "AI Release Guardian" (issues #1–#20).
  - Commits continued after the event (31 Oct 17:24Z → 2 Nov), so the deployed site and README are a polished post-event version.
  - The team on LinkedIn matches the README: Long Quan Ton (PM, pitched the concept), Team Lead Yoshio Nomura (GitHub UniverseScripts), Tuong Huynh (khanhtuongnakitomo) and Thành Lợi Trần. The post links the live demo, which is https://alodi-ai-system.vercel.app/.

### Top 5

The organiser email suggests 5 teams. Four are known or claimed. The fifth is unknown.

| Team / project | Evidence |
|---|---|
| BioWeave (1st) | Self-reported (portfolio: "1st of five finalists") |
| Estagent (MLIoT_Estagent) | Self-reported 2nd |
| Alodi (Develarper) | Self-reported: "Top 5 Finalists" and "Top 3 overall" (LinkedIn post, opened) |
| Guardian AI | Self-reported, with organiser email screenshot |
| 5th team | **Unknown** |

#### Guardian AI
- **Placing evidence:** Self-reported, with a strong supporting artefact. The README title is "🏆 Guardian AI — Top 5 Sea x OpenAI Regional Codex Hackathon – Vietnam".
  - Commit `docs: rewrite README and highlight Guardian AI Top 5 achievement` (3 Nov 2026) embedded `docs/assets/top-5-hackathon-notification.png`. I viewed it ✅. It shows an email with the "Regional Codex Hackathon Vietnam" banner: "Hi Team, Congratulations on being part of the Top 5 for the Sea x OpenAI Regional Codex Hackathon - Vietnam! As part of this achievement, your team will receive 1 year of ChatGPT Pro for each team member." It also gives next steps: a prize-activation form due 9 November 2026, a feedback form and event photos.
  - A later commit, `docs: remove prize details from README`, removed the screenshot link; the file stays in history.
  - The screenshot is not independently verifiable, but it is the closest thing to an organiser source found for Vietnam.
- **What it does:** A web safety companion for people walking alone. From an SOS (text, or voice with consent), it coordinates trusted contacts and partner venues and verifies that they accept. It proposes a walking route to a confirmed venue, replans when commitments change, and keeps a hash-chained incident record.
- **Build direction:** Not stated.
- **Tech:**
  - Next.js 16, React 19, TypeScript, Zod 4, MapLibre/OpenFreeMap, SQLite (Node built-in) or PostgreSQL/Supabase, SSE.
  - OpenAI Responses API for conversation and structured analysis, plus OpenAI Realtime over WebRTC for two-way voice. `.env.example` sets `AI_MODEL=gpt-4.1-mini` and `AI_REALTIME_MODEL=gpt-realtime`.
  - The backend rule engine, not the model, decides admission and permissions.
  - Hosting is designed as Cloudflare → Render → Supabase. There is a one-click demo with simulated participants.
- **Team:** Nguyen Duong Cong Thanh (GitHub Thanh-Mathieu95 / MATHIEUTECH), Lan Anh (vulananh957), AnhLam0910 (lamanhnguyen0910-bit). The fourth member, if any, is unknown.
- **Links:** GitHub https://github.com/Thanh-Mathieu95/GuardianAI ✅ · demo: no public URL in the README (local or self-hosted) · YouTube/LinkedIn: none found.
- **Repo facts:** Created 2026-10-31T03:46Z (first commits 03:38Z), last push 2026-11-03T03:45Z, 0 stars. Contributors: Thanh-Mathieu95 (23), vulananh957 (2), lamanhnguyen0910-bit (1).
- **Notes:** Docs (`docs/COMPETITION-FLOW.md` and others) are mostly in Vietnamese. They target a 2–3 minute self-running demo for judges.

### Other participants (verified as this event)

A source names Sea and OpenAI together, and the date or country fits 31 Oct 2026 in Vietnam. No placing unless stated.

- **Order Rescue Agent: Team 07** (Lucas/Tuấn Thịnh Lam, Hải, Kha, Phúc). https://github.com/ThinhLam-git/sea-hackathon ✅
  - Policy-gated AI decision layer for failed last-mile deliveries (OpenAI Agents API + Decisions API), with a 3-panel VI/EN staff UI.
  - Lucas Lam's LinkedIn post, 2026-11-02 ✅ opened (https://lnkd.in/p/drjqDkBc): "Team 07… Order Rescue", "From a Top 40 idea", "We didn't take home a prize". A commenter wrote "led us to the final!", which probably means the on-site event; Top 5 teams got a prize. Created 25 Sep, last push 31 Oct 10:59Z.
- **Policy Wind Tunnel.** https://github.com/beaaan/seaxopenai-hackathon ✅ ("Built at the Sea × OpenAI Codex Hackathon Vietnam, 31 Oct 2026").
  - Tests how simulated Vietnamese readers misread a policy (Shopee COD article, Grab terms), then checks rule-preserving rewrites.
  - Uses gpt-6.1-sol (Responses API), gpt-6-luna (Decisions API), embeddings and Codex App Server. Contributors: beaaan, khanhf-ng820. Created 31 Oct.
- **Late-delivery care: team Ascendant** (An Nguyên, Huy, Trúc). https://github.com/annguyenphanhuu/sea-openai ✅
  - Direction: Autonomous & Adaptive AI. Three agents (data-feed trust, logistics ETA/evidence, customer chat) work behind a code-enforced "money gate".
  - Default model gpt-5.4-mini; Python/SQLite, Next.js. Demo https://sea-openai-ops-559aa5.azurewebsites.net ❌ (no response when checked). Created 31 Oct.
- **seaPilot: team seaLion** (Hoang Le, Thanh Phong, Anh Minh Nguyễn, Quỳnh Như Phan Thị). https://github.com/Phonghigh/seaLion-codex-hackthon-sea-openai ✅ (Direction 02, AI-Native Products & Operations).
  - AI-assisted customer support case workspace: the AI answers simple questions itself and routes risky ones to a person. Next.js/shadcn, Hono API, PostgreSQL. Created 31 Oct.
  - Hoang Le's LinkedIn post, 2026-11-03 ✅ opened (https://lnkd.in/p/d92VGtD7): "Sea x OpenAI Regional Codex Hackathon in Vietnam … We didn't win". It says the architecture was prepared before the event and Codex did most of the building on the day.
- **Riverbank: team Riverbank** (Le Anh Quan; contributors Qismeeee, dinhthienan33, Huy-coder2801). https://github.com/Qismeeee/riverbank ✅ ("Sea x OpenAI Codex Hackathon Vietnam").
  - Working-capital lending for Shopee sellers based on weekly payout cash flow. Code computes the cash-flow gap; the LLM only writes an evidence-cited memo; a "Jev" yes/no classifier sets thresholds.
  - FastAPI, Next.js, AWS EC2/RDS/S3; keys for OpenAI, Anthropic and OpenRouter.
  - Created 21 Oct, first commit 22 Oct, so much was built before the event. 33 commits are attributed to "claude".
- **WeEat AI: team Four of a Kind.** https://github.com/stevenk2020/hackathon_weeat ✅ ("Sea × OpenAI Codex Hackathon 2026"; Vietnamese context, created 30 Oct, QA run 31 Oct).
  - Turns saved TikTok/YouTube Shorts food videos into a searchable restaurant library, a map and grounded Q&A.
  - Gemini and OpenAI multimodal extraction; React 19/Vite frontend; backend not in the repo. Live at https://hackathon.weeat.site ✅ (200).
- **MegaDay Twin** (Dang Phuc / silent9669, AIVIETNAM-AIO-QP09, AIVIETNAM-AIO-LeWann).
  - Repos: https://github.com/AIVIETNAM-AIO-QP09/sea-x-openai-hackathon ✅ (prep, created 30 Oct) and the event-day repo https://github.com/silent9669/MegaDay_Twin ✅ (created 31 Oct 02:49Z). Both say "Dự án cho SEA × OpenAI Hackathon".
  - Shopee-seller ad decision assistant ("pause or keep ads now?") for an 11.11 mega sale. OpenAI function calling with number-checking, on FastAPI, DuckDB and React; forecasts and simulation are in code.
  - Demo https://megadaytwin.dangphuc.me ✅ (200).
- **Grounded Claim Ledger: "On the mic"** (team lead hungkhuu404; hanestuamante, Tan28092006, LloydPhuc). https://github.com/hungkhuu404/OpenAIxSea-On_the_mic ✅
  - Checks livestream-selling claims (food and supplements) against each product's legal dossier.
  - The profile README says "Top 40/400 · Sea × OpenAI Regional Codex Hackathon — Vietnam 2026". The declared data repo `hungkhuu404/OpenAIxSea-On_the_mic-data` is 404 (private or deleted). Created 31 Oct.
- **ShopOps** (KhaLee2307, MinhHieu-Nguyen-dn, minhvip08, NDTungHCMUS). https://github.com/swe-squad/shopops2026 ✅ ("Sea × OpenAI Regional Codex Hackathon — Vietnam").
  - Telegram-first AI on-call agent for small Shopee sellers: detect → plan → seller chooses → execute → verify. Created 31 Oct.
- **Product Truth Passport** (thphuc06, KoKoNutKing, minhnguyen1210, Bloan0908). https://github.com/thphuc06/seaxopenai_hcpus ✅
  - Field-level fact-check of cosmetics listings against source snapshots, using OpenAI extraction and web search.
  - Repo name "seaxopenai"; evidence measured 31 Oct 2026; created 30 Oct.
- **Growth Agents: Team 12** (butterflyro, TranDat24318791998). https://github.com/TranDat24318791998/Team_12_TD- ✅ ("Dự án cho SEAxOpenAI Hackathon"; created 31 Oct).
  - A platform agent and a shop agent negotiate growth packages in a simulated market. The seller approves, and nightly memory learning follows.
- **Monastack** (crystal-aim, waynele-growtrics / Growtrics, HCMC). https://github.com/nviai/monastack-sea-openai-hackathon ✅ ("This repo for Seaxopenai hackathon").
  - macOS virtual office (Flutter/Flame + Rust) with six OpenAI Responses agents. One push at 31 Oct 10:36Z; mostly a brief for a pre-existing project.

### Sources

Official:
- https://codexhackathon.sea.com/ ✅ (no results posted)
- Sea LinkedIn announcement, 2026-09-11 ✅ (via the post reader): https://www.linkedin.com/posts/seagrp_sea-openai-seaxopenaihackathon2026-activity-7503995814898204672-5Sh_ (pre-event; prizes; hashtag #SeaXOpenAIHackathon2026)
- Organiser Top 5 email (screenshot in Guardian AI repo history, `docs/assets/top-5-hackathon-notification.png`) ✅

Press (all pre-event; no results coverage found):
- VnExpress Intl, 15 Sep ✅: https://e.vnexpress.net/news/tech/sea-openai-bring-regional-ai-hackathon-to-vietnam-5120881.html (judges Son Le, Kyle Tran; GPT-6 Astra)
- VietnamPlus, 11 Sep ✅: https://www.vietnamplus.vn/sea-x-openai-codex-hackathon-ket-noi-va-phat-trien-cong-dong-ai-viet-nam-post1135613.vnp
- VietnamPlus Malaysia piece, 13 Oct ✅ (no Vietnam results): https://www.vietnamplus.vn/cuoc-thi-sea-x-openai-regional-codex-hackathon-do-sea-va-openai-to-chuc-se-dien-ra-vao-ngay-512-tai-kuala-lumpur-post1141638.amp
- Seen in search, not opened (pre-event titles): vnexpress.net …-5121462, news.tuoitre.vn …103260914192238781, vtv.vn …10026091117544587, tienphong.vn …post1876589, genk.vn …165260914183324541, vietnamnet.vn/en …2555620, sggp.org.vn …post871259, baotintuc.vn …post668847

LinkedIn:
- ✅ Quan Hoang (Estagent 2nd), 2026-11-02: https://lnkd.in/p/gaerKnbt
- ✅ Lucas Lam (Order Rescue, Team 07), 2026-11-02: https://lnkd.in/p/drjqDkBc
- ✅ Long Quan Ton (Alodi Top 3), 2026-11-01: https://lnkd.in/p/diKH6KcV
- ✅ Hoang Le (seaPilot, team seaLion), 2026-11-03: https://lnkd.in/p/d92VGtD7
- ❌ https://vn.linkedin.com/in/kane06092004 (HTTP 999; snippets only: 1st-place claim)
- ❌ https://www.linkedin.com/in/phkhoi/ (HTTP 999). A search snippet tied it to the Alodi post; this is probably a misattribution

GitHub: all repos above, read through the `gh api` README, contributors and commits endpoints.

Searches run:
- Web, English and Vietnamese: "giải Nhất", "kết quả", "đội thắng", "Top 5", "Top 3", "quán quân", #SeaXOpenAIHackathon2026, team and project names, YouTube.
- GitHub: repo search on name, description and README, from 2026-09-01 through each edition's event week.
- No YouTube video was found for any Vietnam project.

Unverified and out-of-series items for Vietnam are in [Unverified](#unverified-all-editions) and [Not this series](#not-this-series-all-editions).

## Indonesia (7 November 2026)

**Sea named the three winners on LinkedIn on 16 Nov** ([Sea post](https://www.linkedin.com/posts/seagrp_sea-openai-seaxopenaihackathon2026-activity-7527943956358340609-7-Um), text read through search results). It says 120 developers, students and builders took part and lists "the three winning teams": OPSIDIO (crowd management), IDEA-X (cybersecurity vulnerability triage) and Peat Forge (peatland fire monitoring). **Sea does not number them.** The ranks below come from the list order plus each team's own post. The official event page still shows pre-event content. Albert Yip (OpenAI) also posted on 10 Nov that he joined "the winning teams" ([post](https://www.linkedin.com/posts/albertyip_openai-codex-indonesia-activity-7525806657990348800-fyau)).

**Event facts from the official page** (https://seaxopenai-hackathon-id.sea.com/, read by decoding the page's bundled template; ✅ opened):
- Saturday 7 Nov 2026, 07:30–20:30 WIB, in Jakarta. Teams have 3–4 members. All pitches are in English.
- Agenda: hacking 09:30 to 16:30 WIB (code freeze), then First Round judging in rotation at 16:45. At 18:30 the Top 5 go to the Final Round, which is judged on stage from 18:40. Awards at 20:00.
- Judging criteria: problem framing, quality of build, depth of thinking, and how well Codex was used.
- Prizes: 1st US$30k, 2nd US$15k, 3rd US$5k in OpenAI API credits. All members of the Top 5 teams get 1 year of ChatGPT Pro.
- Applications: 14 Sep to **11 Oct** 2026 on the official page. The press says **10 Oct**. Selection was announced 19–21 Oct.
- Venue: the page's JSON-LD says "Shopee Indonesia Office", and the visible page text says the venue would be shared with shortlisted teams. The NutriSea README says "Morrissey Hotel, Menteng, Jakarta Pusat". This is unresolved.
- Rules: all code must be built on the day, and pre-built code leads to disqualification.
- Timing check used below: 09:30–16:30 WIB is **02:30–09:30 UTC**. Several repos were created at 02:30 UTC and last pushed at about 09:20 UTC, which matches the hacking window.

### Winners
Sea's recap of 16 Nov names the three winners but gives no ranks. The ranks below come from team LinkedIn posts that we read in full, each checked against a repo where one exists, and from the order of Sea's list.

#### 1st: OPSIDIO
- **Placing evidence:** Sea's recap of 16 Nov lists OPSIDIO first among the three winners ("OPSIDIO explored ways to optimise crowd management"). Self-reported: Andre Elausta's LinkedIn post, 8 Nov 2026: "winning 1st Place at the SEA x OpenAI Regional Codex Hackathon 2026" (https://www.linkedin.com/posts/andreelausta_sea-openai-codex-ugcPost-7525188996705198080-JiGh, short link https://lnkd.in/p/dRdaevn3 ✅). The repo's timing and contributors match the people tagged in the post.
- **What it does:** An AI event-planning platform for organisers. It simulates crowd arrivals at a venue (the demo has 70,000 fictional attendees at a Coldplay show at Stadion Utama Gelora Bung Karno), finds entrance bottlenecks, and lets staff test lane staffing and gate hours before the event. You can click any simulated attendee, follow them in first person, and compare lane layouts with an optimiser.
- **Build direction:** Not stated. Post hashtags: KnowledgeGraph, XAI, EventTech.
- **Tech:** Browser 3D venue from pinned OpenStreetMap data, Node 22 web app, plan contracts in JSON, versioned plan snapshots, a corridor optimiser ("Compare lanes with Doni").
- **Team:** Andre Elausta, Faisal Adiprabowo Widyanto, Fajar Wirazdi, Doni S. The post says "Most of us don't come from a traditional IT background".
- **Links:** GitHub https://github.com/opsidio/opsidio ✅ · demo https://opsidio-entrance.vercel.app (not opened) · LinkedIn post ✅
- **Repo facts:** Created 2026-11-07T02:30:30Z (09:30 WIB, the exact start of hacking). Last push 2026-11-07T16:18Z. 4.2 MB, 0 stars. Contributors: faisaladi (68), gondhes (16), donisury21 (11), andreete (10).

#### 2nd: alert-noise reduction for security teams (project name not stated; probably IDEA-X)
- **Placing evidence:** Sea's recap lists "IDEA-X focused on streamlining cybersecurity vulnerability triage" as the second winner. This is **probably** the same team, because both are security triage and no other security team is among the winners. Sea does not link the name IDEA-X to this post, so it is **not confirmed**. Self-reported: Melvin Tirtayasa's LinkedIn post, 12 Nov 2026: "my team took 2nd place at the SEA x OpenAI Codex Hackathon Indonesia, winning 15,000 in OpenAi API credits" (https://www.linkedin.com/posts/melvin-tirtayasa_codex-cybersecurity-hackathon-ugcPost-7526676767177125889-YOs2, short link https://lnkd.in/p/dBPAC9sQ ✅).
- **What it does:** Asks whether an LLM can help security teams drown less in alerts. Codex does not score alerts. It writes and tests the rules that do. The team ran Suricata on the CICIDS2017 dataset. Codex then acts like an SRE: it measures each rule's alert "burn rate" against a budget and generates grouping and scoring rules. Guardrails stop it from lowering any score below the baseline.
- **Result claimed:** Alerts fell by 69% (about 5,800 to 1,800). Brute-force alerts fell by 98%. Signature attacks such as SQLi and XSS saw much smaller gains.
- **Team:** Dewi Adelia Priyono (idea, data preprocessing, architecture), Muhammad Faris Umar Rahman (pitch deck, business), Christina Wijaya (UI, frontend), Melvin Tirtayasa. The post includes a photo with judge Albert Yip.
- **Links:** LinkedIn post ✅ · GitHub **not found**. Melvin's GitHub (Piies) and adeliapriyono have no public repos created since Oct 2026, so the repo is probably private.

#### 3rd: Peat Forge (by the order of Sea's list)
- **Placing evidence:** Sea's recap of 16 Nov names "Peat Forge developed a prototype to support peatland fire monitoring" as the third winner. Sea does not number the winners, so "3rd" comes from the list order, which matches the self-reported 1st (OPSIDIO) and 2nd. The Peatforge repo below matches by name and topic. No post by the team was found.
- **What it does:** See Peatforge under "Other participants" below: a peat-fire risk command prototype with a groundwater model, a "Days Bought" simulation, Replay 2019 and a human-approved SMS or voice warden workflow. The delivery in the demo is mocked.
- **Links:** GitHub https://github.com/flocoreenterprise/peatforge ✅ (read; created 07 Nov 06:27Z, last push 09:22Z). Sea post above ✅.
- **Notes:** This team was listed under "Other participants" with no placing. It is moved here. The repo says "built from scratch on 7 November 2026".

### Top 5
Known so far: OPSIDIO (1st), the alert-noise team (2nd), Peat Forge (3rd), Tara, and Nurwandhika Rachman's team. That is all five, if both Top 5 claims are true. Nobody has published an official Top 5 list, so treat the set as likely, not confirmed.

#### Tara (team name not stated; repo HeraldoArman/tara)
- **Placing evidence:** Self-reported only. The README banner says "🏆 Top 5 — SEA x OpenAI Hackathon ID". It was added in commits on 9 Nov 2026 ("docs: note top 5 finish at SEA x OpenAI Hackathon ID"). No second source was found.
- **What it does:** A technician workspace that guides field or bench technicians step by step through reviewed SOPs. It checks the steps with camera frames and records the evidence, attempts, deviations and reviews for each work order. "Ask tara" gives voice consultation on request. Correct work stays silent, and missing credentials never produce simulated verification.
- **Tech:** Next.js and Bun front end; FastAPI execution service; PostgreSQL 18; private S3/MinIO evidence store; a Python LiveKit worker with OpenAI realtime; deployed on Railway. Models named in the README: `gpt-6.1-sol` (SOP drafting), `gpt-6.1-terra` (still-image verification), `gpt-realtime-2.1` (voice), `gpt-6-luna` (web search). SOP import takes PDF, DOCX or MD and creates an AI draft, which a person reviews before it is published.
- **Team:** Heraldo Arman (HeraldoArman, 57 commits; Universitas Indonesia), Gerrybp12 (13), Rifqi Ilham (Rifq8i, 1).
- **Links:** GitHub https://github.com/HeraldoArman/tara ✅ · LinkedIn https://www.linkedin.com/in/heraldo-arman/ ❌ (HTTP 999) · site https://heraldoarman.com ✅ (no hackathon mention)
- **Repo facts:** Created 2026-11-07T02:30:28Z (exact start of hacking). Last push 2026-11-09T10:52Z. 0 stars.
- **Notes:** The banner says "Granted GPT Pro: US$100 for one year (US$3,600 total value)". These numbers do not add up. The official perk is "1 year of ChatGPT Pro".

#### Nurwandhika Rachman's team (project name not stated)
- **Placing evidence:** Self-reported. LinkedIn post, 10 Nov 2026: "Top 5 at the Sea x OpenAI Regional Codex Hackathon Indonesia" on 7 Nov (https://www.linkedin.com/posts/nurwandhika_sea-x-openai-hackathon-2026-top-5-ugcPost-7525749241764511745-ptK9, short link https://lnkd.in/p/dCdNkX5c ✅).
- **Team:** Nurwandhika Rachman, Taufiq Ramadhan Ahmad, Andrew Lim, Muhammad Rifat Fadhillah. They are former interns at DANA (an Indonesian e-wallet).
- **Links:** GitHub **not found** (nurwandhika and mhmmdrifat have no public repos from Nov 2026). The project is unknown.
- **Notes:** This is not the Tara team; the members differ.

### Other participants (verified as this event)
Verified means a repo names Sea × OpenAI with Indonesia or Jakarta, and its build dates fall on 7 Nov. None of these claims a placing.

- **Ally** (kage-projects/ally). An adaptive UI engine that reshapes the interface around the person using it, for accessibility. The repo has a React SDK, a judge dashboard and a Shopee-clone checkout. LinkedIn post by Mhd Ulil Abshar, 10 Nov: "Selected as 1 of 30 teams. 7 hours. 1 day. Jakarta. Sea x OpenAI Regional Codex Hackathon" (https://lnkd.in/p/dHmB63pG ✅). Team: Mhd Ulil Abshar, Daffa Agustian Saadi, Naufal, Muhammad Fariz. Created 07 Nov 02:44Z, last push 09:28Z. Contributors: mfarzz, cikinodapz, Nopallse. No placing claimed.
- **Peatforge** (flocoreenterprise/peatforge). **Sea names Peat Forge as a winner, so this entry is now the 3rd place above. It is kept here for the full description.** Command prototype for peat-fire risk in Indonesian peatland: groundwater/PFVI model, "Days Bought" simulation, Replay 2019, and a human-approved SMS/voice warden workflow (Twilio, `gpt-realtime-2.1`). The delivery in the demo is mocked. Python FastAPI with a React build. The repo description says "Sea x OpenAI Codex Hackathon Jakarta 2026", and the README says "built from scratch on 7 November 2026". Created 07 Nov 06:27Z, commits 02:41Z–09:22Z, last push 09:22Z, 0 stars. Contributor: flocoreenterprise (55; commit author "Flocore Copilot"). The team name is not stated. ✅ README read.
- **Alice** (One-Man-Armies-Sea-x-OpenAI-Hackathon/alice; the org name suggests the team name is "One Man Armies"). A rehearsal tool for marketing campaigns on a synthetic Indonesian audience of 500 or 1,500 agents. It compares creative directions, maps regional reactions, flags SARA/cultural risks and re-tests rewrites. Next.js, a deterministic Rust core and Postgres, using the OpenAI Agents SDK and the Responses API. The deck lists the directions "Autonomous and Adaptive AI · Deep Domain AI". Created 07 Nov 02:30:26Z, last push 08:32Z, 0 stars. One contributor, vilalala; the commit author name is Malvin Christian. ✅ README and deck read.
- **Stylora** (HusniAbdillah/Stylora; team "Codex Made Us Do It · Group 12"). Turns an outfit photo into wardrobe matches, three outfit directions, missing-piece shopping (SerpAPI) and avatar previews. Next.js 16, Supabase, `gpt-6-luna` and `gpt-image-2.6-flare`. Directions stated: AI-Native Products & Operations and Deep Domain AI. Team: Gilang Agung Prakoso (lead), Husni Abdillah, Wandy Chandra Wijaya, Fauzan Arif Tricahya. Created 07 Nov 02:35Z, last push 10 Nov (work went on after the event), 0 stars. Live demo https://stylora.ai.id (not opened). LinkedIn https://www.linkedin.com/in/husniabdillah/ ❌ (HTTP 999).
- **HireEscape** (FarrelNayakaaa/hireescape; team "Catfish Farmer"). **New find.** A first-round technical screen built as a 45-minute "escape room" inside a broken backend. Four agents run it: Saboteur, Inquisitor, Assistant and Analyst. "Code verifies, humans decide." Next.js, TypeScript and the OpenAI Responses API, with no database. README: "Built by Team Catfish Farmer at the Regional Codex Hackathon Indonesia (Sea × OpenAI)". Demo https://hireescape.vercel.app (not opened). Contributors: henrysalim (50), FarrelNayakaaa (21), junikxz (16), felixoctanielte (6). Created 07 Nov 02:35Z, last push 09:23Z. Note: a `starter-kit/` folder is described as "verified before the build", so check whether it was prepared before the event.
- **NutriSea** (codenameyizzz/nutrisea-cjwp-the-og-openaisealabs-hackathon-2026; team "CJWP (The OG)"). **New find.** An autonomous nutrition co-pilot for office workers that orders balanced meals on ShopeeFood (mock) and links to a SeaBank micro-saver (mock). Uses GPT-4o vision and structured outputs, Next.js and FastAPI. Team: Yizreel (lead), William Napitupulu, Prans Daniel, Firman Bintang. Created 07 Nov 04:12Z, last push 09:18Z. Demo https://frontend-six-virid-ejzb55y3io.vercel.app (not opened). An earlier proposal repo by the same owner (codenameyizzz/shopee-codex, created 9 Oct) lists five candidate ideas for the "Sea x OpenAI Regional Codex Hackathon Indonesia".
- **Telusur Halal** (galihcitta/telusur-halal). **New find.** Helps Indonesian micro food sellers build a halal-certification ingredient evidence packet from a dish photo or a Bahasa Indonesia voice note. It uses the Agents SDK tool loop, `gpt-4o-mini-transcribe`, `gpt-4.1-mini` and `gpt-6.1-terra`, with a simulated Shopee catalogue. `docs/background.md` is titled "Registration form answers (Sea x OpenAI Codex Hackathon)". Contributors: galihcitta, yusufalba (commit author m.amirullah). Created 07 Nov 01:48Z, which is before the 09:30 WIB start, and last pushed 08:56Z. The repo does not say whether the team was shortlisted, but the build happened on the day.
- **ProcureMind V4.1** (TeguhPujiL/Sea-x-OpenAI-Hackathon). A procurement-case review and audit app: PDF upload, simulation, and review/audit endpoints, with money in integer IDR. React/Vite with FastAPI/SQLite. The only event link is the repo name, plus the timing and Indonesian contributors. The README does not name the event. Team in the ownership doc: Teguh Puji Laksono, Fauzan Azhimaa ("Fazhima"), Aris Tito Sugihharto, operasionalcoding. Created 06 Nov 07:51Z; the only commits that day were two test commits. The real work ran on 7 Nov up to 09:21Z. 57 commits, 0 stars.

### Sources
- Official event page: https://seaxopenai-hackathon-id.sea.com/ ✅ (decoded bundle; sub-paths /winners, /results and others return 404)
- TeknoPulse, 18 Sep 2026: https://teknopulse.id/posts/sea-openai-codex-hackathon-jakarta/ ✅ (pre-event)
- ANTARA, 17 Sep 2026: https://www.antaranews.com/berita/5745367/sea-dan-openai-buka-hackathon-ai-bagi-pengembang-lokal ✅ (pre-event)
- detikFinance, 17 Sep 2026: https://finance.detik.com/berita-ekonomi-bisnis/d-8667171/berdayakan-developer-ri-sea-openai-gelar-regional-codex-hackathon-series ✅ (pre-event)
- CNBC Indonesia: https://www.cnbcindonesia.com/tech/20260917104538-37-768639/sea-openai-hadirkan-regional-codex-hackathon-series-di-indonesia ❌ (redirects to the homepage; the title is confirmed by a search snippet)
- Katadata: https://katadata.co.id/digital/teknologi/6aab8b570f0df/sea-x-openai-hackathon-indonesia-buka-pendaftaran (search snippet only, pre-event)
- GitHub repos and READMEs listed above, read with `gh api` ✅
- Searches run: WebSearch, standard and extended, in English and Bahasa Indonesia (pemenang, juara, Top 5, Codex Hackathon Jakarta, LinkedIn/hashtag queries, team and project names); `gh search repos` (event keywords, 2026-09..11 and 2026-11-05..17 windows, in:readme); `gh search code` (seaxopenai, Regional Codex Hackathon Indonesia). LinkedIn profiles (heraldo-arman, husniabdillah, jinhiro, rizkidwr) ❌ HTTP 999 with the post reader. No LinkedIn *post* URLs about the Indonesian edition appeared in any search.

Unverified and out-of-series items for Indonesia are in [Unverified](#unverified-all-editions) and [Not this series](#not-this-series-all-editions).

## Unverified (all editions)

Suspected entries that fail the event match rule or lack proof of a placing. Each entry says what is missing. Move an entry up once it is confirmed.

### Singapore

- **AI Return Jury.** https://github.com/BinaryOutlook/openai-hackathon ✅ (created 2026-06-06 01:37Z = 09:37 SGT, last push 08:44Z, 1 contributor, demo openai-hackathon-ten.vercel.app). A multi-agent jury for e-commerce return disputes. The time fits, but nothing names Sea or Shopee. Missing: any source that ties it to Sea.
- **Pong Heuristic Learning.** https://github.com/zpjbtdjm/pong-heuristic-learning ✅ (created 2026-06-06 04:45Z). HL with Codex on Atari Pong, the same method as the 1st-place team. It names no event, no Sea and no team. Probably a separate experiment.
- **LinkedIn profile https://cn.linkedin.com/in/briankunliu.** ✅ opened (the post reader + WebFetch). It only shows that he liked Sea's posts. The "On 6 June 2026, Sea and…" search snippet is a Sea post, not a project. No participation shown.
- **People named in the 3rd-place comments as met at the event:** Krishna Kannan, Xinyue Gao, Allen Lu and Sam Combe. Their roles and projects are unknown, and their profiles returned HTTP 999.

### Taiwan

- **Snapee** https://github.com/SnapeeTeam/snapee
  - **What it does:** Paste a Threads post. AI extracts the product the poster wants, pulls up to 10 Shopee listings (via Apify) and sends an email alert when the price drops below your target.
  - **Signals:** Uses `gpt-6-astra` + `gpt-5-mini`. Created 2026-09-12 01:34, last push 09:22. README says "目前為黑客松原型" (hackathon prototype). It has a YouTube Shorts demo and a pitch PDF. Owner k66 (Taiwan).
  - **Missing:** No source names Sea x OpenAI or the event; the deck has no event logo.
- **Snap2Sell** https://github.com/che3000/Snap2Sell
  - **What it does:** A Shopee-seller-style listing studio: photo → OpenAI product identification → follow-up questions → copy + BigGo price suggestions.
  - **Signals:** Created 2026-09-12 03:53, owner Ching-Yuan Huang (NTNU, Taiwan). Commits run 11:53-19:53 local.
  - **Missing:** It does not name the event, and the last commit (2026-09-12 11:53Z, 19:53 local) is after the 17:35 deadline.

### Vietnam

- **Bankwise:** https://github.com/Taiinguyenn139/sea_hackathon ✅. Fintech chatbot (FastAPI/React, OpenAI) by Nguyen Nhi Thanh Tai, Trần Đắc Khoa and Nguyen Van Tuan. The repo name says "sea", the description "Codex Hackathon", and it was created 31 Oct 09:13 (Vietnam time). Missing: no text names Sea and OpenAI together.
- **Hồ Sơ AI:** https://github.com/sonalain077/hosoai ✅. Vietnamese administrative-procedure assistant. It links codexhackathon.sea.com but does not name an edition. Created 27 Oct, last push 29 Oct (pre-event). Missing: proof the team was selected or built it on the day.
- **MidFlight:** https://github.com/bwiuta13/regional_codex_hackathon ✅. Trade-promotion ROI agent. It names "Sea x OpenAI Codex Hackathon – Vietnam (31/10/2026, 10:00–17:00)", but the repo is a pre-event skeleton, last pushed 7 Oct. Missing: evidence of on-site participation.
- **Anti-Brainrot LMS:** https://github.com/luthuanhung/sea-openai-codex-hackathon-2026 ✅. Titled "Sea x OpenAI Codex Hackathon". 2 commits on 26 Sep, and it uses the **Gemini** API. Probably an application-stage repo. Missing: evidence of selection.
- **SPX Voice of Agent:** https://github.com/baochauhak15-ui/SPX-Voice-of-Agent ✅. "Codex Hackathon SEA 2026 submission" for Shopee Express (HCM hub examples). Created 26 Sep. Missing: OpenAI named together with Sea; evidence of selection.
- **W3GoAudit:** https://github.com/ChefNguyen/W3GoAudit ✅. "Dự án tham dự Sea x OpenAI Codex Hackathon - Vietnam". Single commit on 22 Sep (application stage). Missing: evidence of selection.

### Indonesia

- **Jude** (VennethN/jude). A courtroom workspace for Indonesian legal workflows (SvelteKit, Python voice, AWS in the Jakarta region, OpenAI API). Created 07 Nov 02:30:11Z and last pushed 09:21Z, which matches the hacking window exactly. Contributors: VennethN, svviitzerland, vincentoei. Missing: any mention of Sea or OpenAI as the event.
- **Reverse Marketplace** (trinaldipermana/reverse-marketplace). Seller agents negotiate on buyer requests in Go; the demo buyer is in Jakarta. The README says "hackathon MVP for the Autonomous & Adaptive AI track", which is the series' wording. Created 07 Nov 03:13Z, last push 07:51Z. Contributors: salsabiilashifa11, trinaldirizki. Missing: an explicit event name.
- **ShieldAI** (sahidabdul902-debug/shieldai-demo). Triage of urgent customer-service cases into three tiers. README: "Sea x OpenAI Regional Codex Hackathon Indonesia 2026", theme Deep Domain AI, author a Shopee Indonesia CS team leader. The repo holds only a README, created 10 Oct, so it is a registration-stage proposal. Missing: proof that the team was shortlisted or built anything on 7 Nov.
- **OBOR** (zulganzs/obooor). A multi-agent wildfire and peatland system for Kalimantan. A results file contains the local path ".../Lomba/seaxopenai indo hackathon/...". The repo was created 27 Oct and the work dates from 22 Oct, so this is pre-event preparation and possibly an applicant. Missing: proof of selection. Under the event rules, pre-built code could not be submitted.
- **X post** https://x.com/naufaldi/status/2105584535190876400 ❌ not opened (WebFetch returned HTTP 402; the X oEmbed fetch was blocked by the permission classifier). The search result title is "λL-D1", and the content is unknown. Search ties this account to hosting the *OpenAI Build Week Community Hackathon Jakarta* (18 Jul 2026, a different event), so the post may not be about this series.

## Not this series (all editions)

Items that turned up in searches but belong to another event, or repos left out as empty.

### Singapore

- **GambitHunter** (team led by Reynaldo Wijaya Hendry, "juara 2", https://www.goodnewsfromindonesia.id/short/tim-engineer-indonesia-sabet-juara-2-openai-codex-hackathon-2026-di-singapura ✅). The article is dated 6 Mar 2026 and does not mention Sea. It matches the OpenAI Developers + Lorong AI "OpenAI Codex Hackathon - Singapore" on 28 Feb (https://luma.com/fbhtrppu ✅), which had the same prize amounts. Different event.
- **Coupang × OpenAI AI Grand Prix Singapore 2026** (overall winner Kay Hng Quek; techedt.com, malaymail.com, Oct 2026). A different organiser.
- **Sea internal hackathon** (https://hackathon.sea.com ✅). A 24-hour event for Sea employees only, with no OpenAI link.
- **https://github.com/davidleitw/nightwatch-hack** ✅. Created 2026-09-12, the day of the Taiwan event, by Taiwan-based contributors. The README names no Sea or OpenAI event. It is probably Taiwan, not Singapore.
- **https://github.com/shaunliew/astrail-webmcp** ✅. Created 2026-08-31 for the OpenAI WebMCP Challenge. A later rebuild of TripCanvas by the same people, not a Singapore entry.
- **https://github.com/easonlee05/evoloop** ✅. Created 2026-06-02, a Chinese "PM-Agent / Evoloop 3.0" backend with one contributor. The name matches by chance; it has nothing to do with the game.

### Taiwan

- **ht-N/sea-openai-hackathon:** an empty repo created 2026-09-24. The owner works at FPT Software (Vietnam), so it is most likely Vietnam registration (31 Oct). Placeholder; left out.
- **Logan235/Sea-x-OpenAI-Codex-Hackathon** (2026-09-25, a MERN boilerplate), **TCGxDreams/FOF-Project** (2026-09-26, says "Vietnam"), **MichaelSkyman/4boys1app** (2026-09-20, "AuditPilotVn"): all Vietnam edition or placeholders.
- **chuongmep/hackathon-openai-astra** (2026-09-13): "6 hours hackathon". No Sea mention and the owner is likely in Vietnam. Probably another OpenAI event.
- **jigglypuffchelsea/timecraft:** OpenAI Build Week, a different event.
- **SARRA (lablab.ai, Nov 2025):** a different project with the same name.
- **davidleitw/nightwatch-hack** (Taiwanese contributors): tagged as Singapore in the coordinator's list. Not checked here.

### Vietnam

- **Other Sea x OpenAI editions** (out of scope for Vietnam):
  - https://github.com/Turatime/OpenAIxSea (Thailand edition).
  - https://github.com/NYlA-MVS/idea-bank, `regulation-to-code`, `alpc` (Thailand prep).
  - https://github.com/vanovri/redflag-loop (Indonesian marketplace data; Indonesia edition).
  - https://github.com/codenameyizzz/shopee-codex (Indonesia).
  - https://github.com/muen1019/TurnDeal (Taiwan, 1st).
- **Other Vietnam hackathons:**
  - https://github.com/chianh06102008/codex-app (FloodScout VN, "team vindiesel", created 10 Nov; no Sea named, likely Codex Community Hackathon Hanoi).
  - https://github.com/cloudylin23-lang/tro-ly-giong-noi-thu-tuc-hanh-chinh and https://github.com/Tai-TZ/codex-hackathon-hanoi (Codex Hackathon Hà Nội).
  - hungkhuu404's "Gladiators" (AREA 303 AI for E-Commerce Hackathon, 1st).
- **Shopee, but not this event:** https://github.com/jjuancontreras/shopee-refund-evidence-validator says "Top 5 in a Shopee hackathon", but it was created 27 Oct, before the Vietnam event, and names no OpenAI.
- **Left out as empty or placeholder repos** (they name the event, but contain no project):
  - https://github.com/TCGxDreams/FOF-Project (empty)
  - https://github.com/MichaelSkyman/4boys1app---Sea-x-OpenAI-Codex-Hackathon (AuditPilotVn, empty)
  - https://github.com/Logan235/Sea-x-OpenAI-Codex-Hackathon (generic MERN template)
  - https://github.com/quynhanhng94/input0 (2-line README)
  - ht-N/sea-openai-hackathon and duynhat326/Codex_Hackathon (no files)

### Indonesia

- **YouTube short "Indonesia Juara 2 di OpenAI Codex Hackathon 2026"** (https://www.youtube.com/shorts/rkVY3zURehI, channel Validnews Indonesia, uploaded 2026-03-02). ✅ Metadata read through oEmbed and the page. It covers GambitHunter, an Indonesian team that took 2nd at the **OpenAI Codex Hackathon in Singapore (late Feb 2026)**. That is not a Sea event and it predates the series (detikInet https://inet.detik.com/cyberlife/d-8401899/kisah-3-engineer-ri-bikin-ai-pemburu-judol-juara-hackathon-openai, search snippet only).
- **OpenAI Build Week Community Hackathon – Jakarta** (https://luma.com/keng8c0n, 18 Jul 2026). A community event with no Sea involvement.
- **Codex Community Meetup – Jakarta** (https://luma.com/1gtp0tux). A meetup, not this hackathon.
- **Dropped as empty:** aishazul707/A1-SEAXOpenAI (created 5 Nov), rafifazs20/migration-proof-agent (11 Oct) and Johanklemantan/hackathon-seaxopenai (11 Oct, "for registering"). All three are empty repos with no commits and no contributors.
- **Other-country repos seen in searches** (for example AIVIETNAM-AIO-QP09, Qismeeee/riverbank, Thanh-Mathieu95/GuardianAI, muen1019/TurnDeal, AYNO-I-KNOW/trongpok, ht-N/sea-openai-hackathon) belong to the Vietnam, Taiwan or Thailand editions. Logan235/Sea-x-OpenAI-Codex-Hackathon (25 Sep, generic MERN template) has no country signal and was not counted.

## YouTube videos (all editions)

| Edition | Project | Title | Channel | Date | URL | What it shows |
|---|---|---|---|---|---|---|
| Singapore | Recap | SEA x OpenAI Hackathon | Tech in Asia | 2026-06-22 | https://www.youtube.com/watch?v=EBdw__oTEfc | Official-partner recap: 40 teams, 3 build directions |
| Singapore | TripCanvas (2nd) | TripCanvas Demo Sea x OpenAI Regional Codex Hackathon | Shaun Liew | 2026-06-08 | https://www.youtube.com/watch?v=EoAxPk6OCdo | Team demo; already known project |
| Taiwan | unknown | Sea x OpenAI demo video | Jack Wu | 2026-09-12 | https://www.youtube.com/watch?v=OWbnoNvGT7Q | Demo uploaded on event day, no description |
| Taiwan | RoleCast (Team 12, DAJJ) | SEA x OpenAI Hackathon Demo \| Team 12 \| DAJJ - RoleCast | Jason Kuan | 2026-09-17 | https://www.youtube.com/watch?v=xy6f6GIdYEM | Team demo ("蝦皮黑客松 第十二組") |
| Taiwan | Snapee | Snapee demo (Short) | not checked | not checked | https://youtube.com/shorts/HFQ6ikks_VA | Linked from the Snapee README |
| Taiwan | Promo | 不得不說最後生成出來真的跟本人蠻像… | 蝦皮購物 (Shopee TW, official) | 2026-08-03 | https://www.youtube.com/watch?v=-ZZPbwivyb8 | Official promo: TICC, 12 Sep, register by 26 Aug |
| Taiwan | News | Sea攜OpenAI辦AI黑客松 百名開發者拚實作 | 年代新聞CH50 / 壹電視NEXT TV | 2026-09-13 | https://www.youtube.com/watch?v=rRTHGa0Ey98 · https://www.youtube.com/watch?v=IGxVMpx1_-U | Event-day TV news |
| Taiwan | News | 蝦皮購物攜手美國OpenAI深化電商AI應用，辦「亞太黑客松」 | 民視 FTV | 2026-09-13 | https://www.youtube.com/watch?v=xsAXDBs8fYw (also OvWzDKGBwLo) | Event-day news (anti-fraud, finance, e-commerce builds; GPT-6 Astra) |
| Taiwan | News | 亞太黑客松登場… / 「亞太黑客松」賽事助台灣育才 / 蝦皮、OpenAI合作深化AI應用 | 東森 / 三立 / 鏡新聞 | 2026-09-13 | https://www.youtube.com/watch?v=yjAhCf5royw · https://www.youtube.com/watch?v=zjkJUBOcJyI · https://www.youtube.com/watch?v=LzGdw-J-Loo | Event-day news; 鏡 says 600+ registrants |
| Taiwan | Launch news | several | TVBS, 三立, 鏡, 民視, 壹 | 2026-07-31 to 08-02 | PYLMT2Hhb5E, Vf6zhocBjFk, leb5Gcy_Ne0, Wh8tYOexGYc, 9AzxE_HsRrg, qA_MA0yTTsQ | Launch press conference |
| Vietnam | Participant vlog | Day 5/21 - 1 ngày tham gia hackathon #SeaXOpenAIHackathon2026 | Đặng Minh Hải | 2026-11-01 | https://www.youtube.com/shorts/-WbpgJIp-cs | Participant's day-of vlog Short |
| Vietnam | Explainer | OpenAI Codex Hackathon TP.HCM: Tổng giải 50.000 USD, đăng ký đã đóng | DUY ANH WEB | 2026-10-14 | https://www.youtube.com/watch?v=QZtI7r83ujs | Rules explainer |
| Vietnam | News | Tổ chức cuộc thi Sea x OpenAI Codex Hackathon tại Việt Nam | Báo Thanh Hóa | 2026-09-13 | https://www.youtube.com/watch?v=mTQaEY9C1RQ | Launch news |
| Vietnam | Explainers | various Shorts | LinPi NewsReview, Bách Trí Viện, Trương Thái Hòa | 2026-09-11 to 10-19 | ip6_64zzhFA, l-KAvRAep5Y, n2XMOju_8xM, e197sP-ipuQ, hHXF6z-ihUg | Launch explainers; one names judges "Sơn Lê, Kyle Trần" (Unconfirmed) |
| Indonesia | none | — | — | — | — | No demo or recap video found |

## Thailand (21 November 2026)

Everything here comes from press and the Luma page; no team repo or team post was read.

### Event facts
- Sat 21 Nov 2026, 08:30–21:00, Shopee Thailand, Singha Complex 25F, Bangkok ([Luma](https://luma.com/39zve8ph), [MDES notice](https://mdes.go.th/news/detail/11842-%E0%B8%A3%E0%B8%A1%E0%B8%8A-%E0%B8%94%E0%B8%B5%E0%B8%AD%E0%B8%B5-%E0%B9%80%E0%B8%9B%E0%B8%B4%E0%B8%94%E0%B8%87%E0%B8%B2%E0%B8%99--Sea-x-OpenAI-Regional-Codex-Hackathon--%E0%B8%AB%E0%B8%99%E0%B8%B8%E0%B8%99%E0%B8%84%E0%B8%99%E0%B9%84%E0%B8%97%E0%B8%A2-%E0%B9%80%E0%B8%9B%E0%B8%A5%E0%B8%B5%E0%B9%88%E0%B8%A2%E0%B8%99%E0%B8%9C%E0%B9%88%E0%B8%B2%E0%B8%99%E0%B8%88%E0%B8%B2%E0%B8%81%E0%B8%9C%E0%B8%B9%E0%B9%89%E0%B9%83%E0%B8%8A%E0%B9%89%E0%B8%AA%E0%B8%B9%E0%B9%88%E0%B8%99%E0%B8%B1%E0%B8%81%E0%B8%9E%E0%B8%B1%E0%B8%92%E0%B8%99%E0%B8%B2-%E0%B9%82%E0%B8%8A%E0%B8%A7%E0%B9%8C%E0%B8%A8%E0%B8%B1%E0%B8%81%E0%B8%A2%E0%B8%A0%E0%B8%B2%E0%B8%9E%E0%B8%97%E0%B8%B1%E0%B8%81%E0%B8%A9%E0%B8%B0-AI-%E0%B9%83%E0%B8%99%E0%B8%95%E0%B8%A5%E0%B8%B2%E0%B8%94%E0%B9%82%E0%B8%A5%E0%B8%81)).
- Field: more than 1,160 applications, 145 people selected, 40 teams (Bangkok Post, Techsauce).
- Applications closed 23 Oct. Rule that differed from Malaysia: an **existing project could be the starting point**, but only new work done at the event was judged.
- Pitches could be in Thai or English. All participants got an e-certificate.
- Opening: Deputy Minister Nan Boonthida Somchai (MDES), Maneerut Anulomsombut (CEO, Sea Thailand) and Kevin Chan (OpenAI, Head of Technical Success, ASEAN). The pre-event Luma page named Sidharth Sharma (OpenAI); the post-event articles do not. Judges are not named.

### Winners
**Source:** [Bangkok Post, 27 Nov](https://www.bangkokpost.com/life/tech/3361710/sea-and-openai-showcase-thai-ai-talent-at-regional-codex-hackathon) ✅ opened, and [Techsauce, 27 Nov](https://techsauce.co/news/sea-openai-codex-hackathon-thailand) (read through search results). The articles name the top 3 with ranks and prizes. They say the top 5 got one year of ChatGPT Pro but **do not name 4th and 5th**.

#### 1st: Nobi Invest (team Prik Thai AI), US$30,000 in credits
- **What it does:** An agentic AI that explains investment ideas to a user and then helps the user plan investments toward personal goals. The stress is correct financial understanding for careful decisions.
- **Detail we lack:** No article gives the stack or a demo. No repo, post or video found (no web results found).

#### 2nd: SnapPromo Live (team Codekub), US$15,000 in credits
- **What it does:** A live-stream director for online sellers. It connects directly to OBS (Open Broadcaster Software). It detects products and transcribes speech in real time, then shows price tags and motion graphics and zooms the camera by itself.
- **Detail we lack:** No repo, post or video found.

#### 3rd: Shopshop (team Shopshop), US$5,000 in credits
- **What it does:** An AI-native tool that connects a person who wants a product or gift with independent shops on social media. It reads a public Instagram profile or a wishlist and suggests "hidden gems". It also helps contact the shop and starts basic order handling.
- **Detail we lack:** No repo, post or video found.

### Top 5
Two teams are not named in any source we found.

### Other participants (found by GitHub search; descriptions only, not opened)
- [tanagornf/Endless-Hackathon](https://github.com/tanagornf/Endless-Hackathon): "Endless - Sea x OpenAI Regional Codex Hackathon Thailand". Created 21 Nov.
- [Team37-Bop/sea-x-openai-regional-codex-hackathon-thailand](https://github.com/Team37-Bop/sea-x-openai-regional-codex-hackathon-thailand): "Bop - Group Trip Planner Agents". Created 21 Nov, last push 28 Nov.

## Malaysia (upcoming)

**Malaysia** ([Luma](https://luma.com/rugks7th), [press release](https://www.media-outreach.com/news/malaysia/2026/10/12/493348/sea-and-openai-bring-regional-codex-hackathon-series-to-malaysia/)):
- Sat 5 Dec 2026. Doors 08:00, hacking 10:00–17:00 code freeze, Round 1 rotation 17:15, **Round 2 = top 5 on stage 19:30**, awards 20:40.
- Theme: "Solving Unmet Needs with AI", with the same 3 build directions. Judging criteria: problem framing, build quality, depth of thinking, use of Codex.
- **Venue conflict:** the press release says Mandarin Oriental KL; Luma's location field says Kuala Lumpur Convention Centre. They are next to each other, but check the acceptance email.
- **Rule that differs from Thailand:** "Pre-built code or existing projects must not be submitted." Everything is built on the day, and all members must be on site all day.
  - (re-read on Luma) Exact FAQ 6 wording: "You're welcome to arrive with ideas in mind - but all building must take place on the day. Pre-built code or existing projects shall not be submitted." It adds: "The build directions shared here are intentionally broad. More context will be provided on the day - come with an open mind and be ready to build from scratch."
  - This conflicts with the participant briefing in [`00`](00-hackathon-briefing.md) section 2, which lists a declaration of "any existing OSS or personal project used, and what was built exclusively during the hackathon". Taiwan allowed a new public repo that links the old one; Indonesia's page said pre-built code leads to disqualification. Ask the organisers in writing which rule applies to us.
- **Notification date conflict on Luma:** the FAQ says 16 Nov; the About section says from 18 Nov, everyone by 27 Nov; the Teams section says 26 Nov.
- Applications closed 6 Nov. About 40 teams.
- Named people: David Chen (Sea co-founder, Shopee CPO, quoted in the release), Jon Sugihara (OpenAI APAC AI Success Engineering), Nik Emir Din (Sea External Affairs). Luma lists Nik Emir Din and Jon Sugihara as "Guests of Honour" . Jon Sugihara also presented the awards in Taiwan. Organisers: Natalya, Julius Lee; "presented by Hackathon Malaysia".
- No shortlist has been published. No judges are named.

## More repos from the GitHub sweep

These came from a broad GitHub search. Each was matched to an edition by README text, dates and language, then read briefly but not reviewed in depth. Some overlap with the country sections above. Empty repos are left out.

#### Singapore (6 Jun 2026)
- [pragyakaushik-base/codex-hackathon](https://github.com/pragyakaushik-base/codex-hackathon): "Shopee Voice Agent – SEA x OpenAI Hackathon", a voice and camera shopping agent with an iOS client. Created 6 Jun. No placing. The README names the event.
- [leewaichong/opensea](https://github.com/leewaichong/opensea): PerMyLastEmail, a Slack pre-meeting "crux finder" that uses Agents SDK participant agents. Created 6 Jun. No placing. The README says "Sea x OpenAI Codex Hackathon".
- [modellismz/OpenSkillTrace](https://github.com/modellismz/OpenSkillTrace): a low-code AgentOps platform with a Monee FraudOps workflow. Created 6 Jun. The description says "OpenAIxSEA hackathon at SEA 🇸🇬".
- [anselmlong/seacodex](https://github.com/anselmlong/seacodex): SEA Codex / WLIAS, a Shopee-style market simulation with persona contagion. Created 6 Jun. `agent_guide/competition_details.md` holds the SG judging format: 6 min demo plus 2 min Q&A, two rounds.
- [kevinmtian/livecrew-prod](https://github.com/kevinmtian/livecrew-prod): LiveCrew, an AI ops crew for livestream commerce. Created 6 Jun. AGENTS.md names the event.
- [donavanyieh/DYWA_prod](https://github.com/donavanyieh/DYWA_prod): Adaptive Healing Engine, in which AI shopper personas find and fix bugs in a shopping app. Created 6 Jun. **Unconfirmed:** the description says only "Openai Codex Hackathon 2026"; the SG date and the shopping app fit.

#### Taiwan (12 Sep 2026)
- [michael3abc/2026ShopeeHackathonteam27](https://github.com/michael3abc/2026ShopeeHackathonteam27): Return Atlas, Team 27, a return-dispute agent with evidence checks and human authorization. Created 12 Sep. The README says "Sea OpenAI Hackathon".
- [SnapeeTeam/snapee](https://github.com/SnapeeTeam/snapee): Snapee, which turns Threads links into Shopee price watches with alerts. Created 12 Sep. Demo Short is [HFQ6ikks_VA](https://youtube.com/shorts/HFQ6ikks_VA) (Short not checked). Matched on a README containing "蝦皮黑客松" and the date.
- [shopee-openai-hack/signal-desk](https://github.com/shopee-openai-hack/signal-desk): Signal Desk, an ops desk from market report to evidence to product takedown (cooking-oil safety case). Created 12 Sep. Matched on the org name, Traditional Chinese text and the date.
- [c-cf/shopee-persona-engine](https://github.com/c-cf/shopee-persona-engine): Persona Engine, which finds unexpected buyer personas and rewrites listings for them. Created 12 Sep. The README says "Shopee Hackathon 2026".
- [TriangleSnake/seaHackathon](https://github.com/TriangleSnake/seaHackathon): a fraud intelligence system for Taiwan e-commerce (detection, investigation, evaluator). Created 8 Sep, pushed 12 Sep.
- [Sunny091/OpenAIXSea-Hackathon](https://github.com/Sunny091/OpenAIXSea-Hackathon): a "Core Agent" that runs GPT decisions with Plant and Human agents. Created 12 Sep. Small repo. It may be one part of a multi-agent game; that link is **Unconfirmed**.
- [nrnmnrn/teammates_practice](https://github.com/nrnmnrn/teammates_practice): the known nrnmnrn team's **prep repo**. It has research notes on Taiwan winning patterns and on judge Oliver Jay (`docs/research/`). Useful reading.

#### Vietnam (31 Oct 2026)
- [PhuocDang2104/MLIoT_Estagent_Codex](https://github.com/PhuocDang2104/MLIoT_Estagent_Codex): Estagent, 3D property tours with narration (OpenAI, LangGraph, Blender). Created 31 Oct. **2nd place (Self-reported)**. A second repo is [hoaianthai345/SeaOpenAI_MLIoT_Estagent](https://github.com/hoaianthai345/SeaOpenAI_MLIoT_Estagent).
- [swe-squad/shopops2026](https://github.com/swe-squad/shopops2026): ShopOps, a Telegram-first on-call agent for Shopee sellers. Created 31 Oct. The README carries the official VN event banner.
- [silent9669/MegaDay_Twin](https://github.com/silent9669/MegaDay_Twin): MegaDay Twin, an ad-decision digital twin for Shopee sellers with a 3D city. Created 31 Oct. The README says "SEA × OpenAI Hackathon". A contributor overlaps with the known AIVIETNAM-AIO-QP09 repo.
- [hungkhuu404/OpenAIxSea-On_the_mic](https://github.com/hungkhuu404/OpenAIxSea-On_the_mic): Grounded Claim Ledger, which checks livestream sales claims against the product's legal dossier. Created 31 Oct.
- [vule-curiopal/sea-hackathon-little-kitten](https://github.com/vule-curiopal/sea-hackathon-little-kitten): Miu, a Vietnamese–English voice toy for children. Created 31 Oct.
- [quanghuydn8/kitly-demo](https://github.com/quanghuydn8/kitly-demo): Kitly, a need-to-kit shopping agent. The README says "Built during the hackathon (Sea x OpenAI Codex Hackathon, 31 Oct 2026)" and labels it a rehearsal build.
- [jaxwong/decodex](https://github.com/jaxwong/decodex): Luna, an evidence-backed shopping comparison widget with a Shopee-style host. Created 30 Oct, pushed 31 Oct. It references codexhackathon.sea.com (code search hit).
- [mncuchiinhuttt/floodops-application](https://github.com/mncuchiinhuttt/floodops-application): FloodOps, a flood dispatch web console plus mobile app. Created 31 Oct. Local path `seahackathon/`; the code search hit points at codexhackathon.sea.com.
- [sonalain077/hosoai](https://github.com/sonalain077/hosoai): Hồ Sơ AI, a helper for Vietnamese administrative paperwork. Created 27 Oct. The README says "Built for the Codex Hackathon (codexhackathon.sea.com)". This may be pre-event prep.
- [hqdung99/elon-musk-hackathon](https://github.com/hqdung99/elon-musk-hackathon): "Repo for Sea hackathon – Team Elonmusk", pushed 31 Oct. The README is minimal, but the repo is not empty.
- [ChefNguyen/W3GoAudit](https://github.com/ChefNguyen/W3GoAudit) and [NgBaoAnn/crucible](https://github.com/NgBaoAnn/crucible): application-stage proposals (smart-contract audit; "Adversarial Crucible" submission form). Created Sep–Oct. Small repos.

#### Indonesia (7 Nov 2026)
- [opsidio/opsidio](https://github.com/opsidio/opsidio): OPSIDIO, crowd and event simulation on a 3D stadium venue. Created 7 Nov. **1st place (Self-reported, LinkedIn snippet only)**.
- [FarrelNayakaaa/hireescape](https://github.com/FarrelNayakaaa/hireescape): HireEscape (Team Catfish Farmer), tech screening run as an "escape room" with four Codex agents. Created 7 Nov. The README names "Regional Codex Hackathon Indonesia (Sea × OpenAI)".
- [codenameyizzz/nutrisea-cjwp-the-og-openaisealabs-hackathon-2026](https://github.com/codenameyizzz/nutrisea-cjwp-the-og-openaisealabs-hackathon-2026): NutriSea (Team CJWP), an autonomous nutrition agent that orders through ShopeeFood. Created 7 Nov. It names the venue as **Morrissey Hotel, Menteng**. The prep proposals are in [codenameyizzz/shopee-codex](https://github.com/codenameyizzz/shopee-codex).
- [imrenagi/codex-sea-hackathon-2026](https://github.com/imrenagi/codex-sea-hackathon-2026): RoadSense (team We Will Handle), a Unity road-safety learning game with a "Sea office · Sopo Del" level. Created 6 Nov, pushed 7 Nov.
- [KenEzekiel/lookout-ai](https://github.com/KenEzekiel/lookout-ai): Lookout AI, camera-based incident alerts. Created 7 Nov. The PRD cites "[Participants Briefing Materials] ID Sea x OpenAI Hackathon.pdf".

#### Thailand (21 Nov 2026, prep repos; for event-day repos see the Thailand section above)
- [NYlA-MVS/idea-bank](https://github.com/NYlA-MVS/idea-bank): an idea bank of 317 ideas scored against the four judging criteria, for the TH edition. [NYlA-MVS/regulation-to-code](https://github.com/NYlA-MVS/regulation-to-code) builds idea #100 (Rulecraft).
- [Turatime/OpenAIxSea](https://github.com/Turatime/OpenAIxSea): Mali Care, a pet-health forecast prototype labelled "Sea x OpenAI Regional Codex Hackathon Thailand". Created 19 Oct.
- [Chinnakrit-jun/AI-Agent-for-invest](https://github.com/Chinnakrit-jun/AI-Agent-for-invest): Proactive Wealth Coach, labelled "SEA x OpenAI Hackathon". Thai, created 14 Nov.
- [jellaju/cancercare-plus](https://github.com/jellaju/cancercare-plus): CancerCare+, from Mahidol University research, with a `docs/HACKATHON.md` on "Sea x OpenAI". Created 21 Oct. The edition is probably TH, but that is **Unconfirmed**.
- [Thanyers/tabletop](https://github.com/Thanyers/tabletop): Thai workspace app whose docs quote the TH Luma rules.

#### Malaysia (5 Dec 2026)
- No Malaysia-edition team repos were found.

#### Unknown edition
- [salewebubon-rgb/govq-control-plane](https://github.com/salewebubon-rgb/govq-control-plane): GOVQ, a governed AI control plane "being prepared" for the Regional Codex Hackathon. Created Oct. The country is not stated.

## How this was researched, and how to extend it

- **GitHub.** We searched with `gh search repos` ("sea x openai", "seaxopenai", "regional codex hackathon" and others, sorted by recently updated) and read each README with `gh api repos/OWNER/REPO/readme`. We checked contributors with `gh api repos/OWNER/REPO/contributors`, and their public profiles for LinkedIn links. A repo created within the event's coding window (for example 02:30 UTC on 7 Nov for Jakarta) is strong supporting evidence.
- **LinkedIn.** Public posts (`linkedin.com/posts/...` and `lnkd.in/...` short links) can be read without logging in. The post reader downloads the page and reads the post text from its embedded JSON-LD. Profile pages return HTTP 999, so a person's recent posts need a logged-in browser.
- **Press.** Taiwan press named the top 3 the day after the event. Press or Sea also named the top 3 for Thailand and Indonesia, the Vietnam 1st (VietnamNet, 18 Nov), and the Singapore top 3 (Business Times, 10 Jul). These articles were read through web-search results; the Bangkok Post page was opened directly.
- **Gaps to fill next.** In order of value:
  1. The missing fifth Top 5 team in Singapore and Vietnam, and the 4th and 5th in Thailand.
  2. Thailand: repos, posts or videos for Nobi Invest, SnapPromo Live and Shopshop.
  3. Indonesia: confirm that IDEA-X is the "alert-noise" team, and read a team post for Peat Forge.
  4. Repos for Singapore 1st, SARRA and Indonesia 2nd (BioWeave's is private).
  5. Vietnam: an official Sea or OpenAI source for 2nd and 3rd.
  6. Malaysia: judges, the shortlist and the venue, once published.

  Hashtag `#SeaXOpenAIHackathon2026` finds team posts.
