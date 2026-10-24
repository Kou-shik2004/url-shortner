---
name: announce-long-runs-and-decide-myself
description: "Creator gets angry at unannounced long runs, at rounds of many questions, and at rework from unchecked settings; announce, decide small things, check settings first"
metadata:
  node_type: memory
  type: feedback
  originSessionId: b6ffe3f6-acaf-48f7-98c7-e1fd64ad9357
  modified: 2026-10-24T14:51:33.430Z
---

On 2026-10-24 (load testing, ticket 18) the Creator reacted badly to three things: long test batteries started in the background
without saying what or why; a round of design questions when they wanted me to decide ("why the fuck are you asking me many
questions"); and long runs that gave useless numbers because I reused old settings without checking them (k6 had too few virtual
users, so results showed drops that were k6's own).

**Why:** the Creator does not read every step, so a run they were not told about or a wrong result they cannot spot costs them
trust and time. Questions they feel I should answer myself read as me avoiding the work.

**How to apply:**
- Before any command that runs more than a minute, say in plain words what it is and why; then run it.
- Ask the Creator only for a real design choice (one question round, not a survey). For anything else decide, state the reason
  once, and go on. See [[interview-via-askuserquestion]] and [[decide-small-polish-myself]].
- Before a long run, do a short run of the same script and read the numbers for signs the setup (not the system) is the limit.
- When a tool is missing or a page cannot be fetched, say which tool to install, or use the connected Apify/Firecrawl; see
  [[missing-tool-say-what-to-install]].
