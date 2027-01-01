# Example

An invented clinic notice with dates, a phone number and a term that must stay as it is.

```bash
linguaflow "" --file examples/clinic_notice.txt --to Urdu --glossary examples/glossary.csv --back --out out/
```

Expected: an Urdu translation in which both dates, the phone number and "NHS number" come through unchanged
(the number check flags any that do not), plus a back-translation to English for a second look.
