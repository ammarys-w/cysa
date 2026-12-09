# CySA+ Practice Site — blueprint & setup

## What it is
A static website (no server code) that shows exam questions with: an exam flag (CySA+ / Security+ / Other / Not sure)
that can be shown or hidden; filters by exam and priority; shuffled answer order every time (except questions
marked "keep option order", e.g. "All of the above"); optional screenshots; and an admin area for adding questions.

## Architecture
    Friends' browsers ──► GitHub Pages (index.html, config.js)      ← hosting, free, public link
                               │ supabase-js
                               ▼
                         Supabase (free tier)
                          ├─ Postgres table `questions`  (everyone can READ)
                          ├─ Table `admins`              (only listed emails can WRITE)
                          ├─ Storage bucket `question-images` (public read, admin write)
                          └─ Auth: magic-link email login (admin only)

Why this stack: GitHub Pages is free static hosting; Supabase gives a database, image storage and login without
running a server. Rejected: Firebase (similar, but SQL rules are easier to review) and browser-only storage
(friends wouldn't see your questions or pictures).

## Files
- index.html — the whole app (HTML + CSS + JS)
- config.js — your Supabase URL + anon key (public by design)
- supabase.sql — database, security rules, image bucket
- questions.sample.json — import format
- .coderabbit.yaml — CodeRabbit settings

## Setup (about 20 minutes)
1. **Supabase**: supabase.com > New project (any region). Open SQL Editor, paste supabase.sql, change
   `YOU@EXAMPLE.COM` to your real email, Run.
2. **Login redirect**: Supabase > Authentication > URL Configuration > set Site URL to your future Pages address
   (https://YOUR-USERNAME.github.io/cysa-practice/) and add it to Redirect URLs.
3. **Keys**: Project Settings > API. Copy "Project URL" and the `anon public` key into config.js.
   Never copy the `service_role` key anywhere.
4. **GitHub**: create a public repo named `cysa-practice`, upload all files (Add file > Upload files), commit.
5. **Publish**: repo Settings > Pages > Source: Deploy from branch > main / root. Wait ~1 minute, open the link.
6. **Admin**: open the site > Admin login > enter your email > click the link in the email. A Manage tab appears.

## Daily use
- Manage > Bulk import: paste JSON (see sample). Or add one question at a time (`*` marks correct options).
- Set the exam flag and priority per question. Tick "needs picture", then "Add picture" and upload the screenshot.
- Tick "verified" only after you double-check the answer yourself.
- Re-importing the same question text is skipped automatically.

## Code review (optional)
- **CodeRabbit**: coderabbit.ai > sign in with GitHub > add the repo. It reviews pull requests, so make changes on
  a branch (e.g. `fix-x`), open a Pull Request, and it comments automatically.
- **Copilot** (free with GitHub Student): open a Pull Request > Reviewers > choose Copilot.

## Known gaps / next steps
Per-user progress and "review my wrong answers"; drag-to-reorder; live updates without refresh.
