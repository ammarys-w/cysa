# Project decisions
- Exam data stays out of the public repo. Why: GitHub Pages is public and the content is third-party.
- Reads require login plus an allow-list; admin writes only. Why: limits exposure to invited friends.
- Plain JS, one index.html. Why: easy to review and deploy.
- Images use a private Supabase bucket and signed URLs. Why: exam screenshots must not be publicly accessible.
