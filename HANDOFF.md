# Site autopilot — handoff (7 Dec 2026)
Code: /workspace/autopilot-plan/site-autopilot (git repo, branch main, 2 commits; tar: site-autopilot.tgz)
AutoBlog variant (folder autopilot/ + .github/workflows/site-autopilot.yml): 0001-autopilot-*.patch on top of AutoBlog master a26def6
Blocker: box GitHub token is read-only (cannot create repos or push to AutoBlog); Cursor can't create GitHub repos; PC offline.
Activate: Ahmed creates empty public repo Dreamint99/site-autopilot -> cloud agent pushes site-autopilot.tgz contents as main -> cron live (no secrets needed).
First live run from the box 7 Dec ~02:00-02:08 Budapest: 591 URLs passed the gate and were accepted by IndexNow (HTTP 200).
