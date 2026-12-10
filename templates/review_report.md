# Pre-publication check: <ID>

<Paper title>. Date: <YYYY-MM-DD>.

**Verdict:** Ready to go live | Fix JSON, then go live | Hold: PII | Hold: data shipped
**PII:** No PII found | No PII found (borderline) | PII found (High / Medium / Low)

## Changes
- **<where: file + lines/variable, or JSON field>:** <one short line: the problem> → <exact new value, or the exact action>

<!--
Rules for this report:
- Only the header, the verdict/PII lines and the Changes bullets. No summary paragraph, no "checked and not PII" list,
  no list of passed checks, no "not in scope" notes, no Fix/Minor levels, no team/authors.
- One bullet per change. Order: PII and shipped data first, then the rest.
- PII bullets: mask the evidence (M***** A**), give n affected, and say "PII High/Medium/Low".
- The part after → must be something the team can paste or do: the full new value, or e.g. "Delete Data/Intermediate/x.dta; re-zip".
- Skip anything listed under "Do not flag" in protocol/JSON_CHECKS.md (e.g. the PRWP number).
- No changes at all: write "No changes." in place of the bullets.
- Add a single line `**Not checked:** …` under the bullets only if something was not opened or only sampled AND it could
  hide PII or change the verdict. Otherwise leave it out.
-->
