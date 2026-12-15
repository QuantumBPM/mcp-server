---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, mcp__plugin_quantumbpm_quantumbpm]
---

I need a FEEL expression (QuantumBPM) for the promised delivery date of an order. Inputs come from our API as JSON: orderPlaced is a date-time string like "2026-12-18T15:30:00", holidays is a list of date strings. Orders placed before 14:00 ship the same day if that's a business day, otherwise on the next business day; delivery is 2 business days after shipping. Business days exclude weekends and holidays. Give me the expression and a way to try it with a few example orders. Save the expression in delivery-date.feel.
