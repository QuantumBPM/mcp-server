---
tags: [skill-creator]
max_turns: 60
timeout_seconds: 900
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash, mcp__plugin_quantumbpm_quantumbpm]
---

Need a QuantumBPM BPMN process for supplier invoice approval, save it as invoice-approval.bpmn. Start variables: invoice (with amount, supplierId, approverId). First an OCR worker (job type invoice-ocr) enriches the invoice. Under 1000 it's approved automatically. Otherwise the user in invoice.approverId gets an "Approve invoice" task. If nobody acts for 3 days, a send-reminder worker nudges them but the task stays open; at 7 days the task is taken away and goes to the finance group instead. Approved invoices are posted to the ERP by an erp-post worker, rejected ones just end. The ERP worker can report a DUPLICATE business error; then finance gets a "Review duplicate" task. Tell me what each worker receives and returns.
