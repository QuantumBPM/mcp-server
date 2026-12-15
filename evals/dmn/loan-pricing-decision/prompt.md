---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, mcp__plugin_quantumbpm_quantumbpm]
---

We're moving our personal loan pricing out of an Excel sheet into a DMN model for QuantumBPM. Rules: applicants younger than 21, or with a credit score under 580, are declined. Everyone else gets a risk band: A for a score of 740 or more, B for 670 to 739, C for 580 to 669. Base rate per band is A 6.5, B 9.9, C 14.5 (percent). Loans longer than 60 months add 1.5 points, and the rate never goes above 15. The result should say whether the loan is approved, the band and the final rate. Put the model in loan-pricing.dmn and give me test cases I can run.
