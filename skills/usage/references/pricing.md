# Claude Model Pricing Reference

All prices are in USD per million (1,000,000) tokens.

| Model | Input | Output | Cache Read | Cache Create |
|-------|-------|--------|------------|--------------|
| claude-opus-4-8 | $15.00 | $75.00 | $1.50 | $18.75 |
| claude-opus-4-7 | $15.00 | $75.00 | $1.50 | $18.75 |
| claude-opus-4-6 | $15.00 | $75.00 | $1.50 | $18.75 |
| claude-sonnet-4-6 | $3.00 | $15.00 | $0.30 | $3.75 |
| claude-haiku-4-5-20251001 | $0.80 | $4.00 | $0.08 | $1.00 |

## Notes

- **Cache Read** price applies to `cache_read_input_tokens` in the usage object.
- **Cache Create** price applies to `cache_creation_input_tokens` in the usage object.
- Unknown/fallback models use Sonnet 4.6 pricing as default.
- Verify at https://docs.anthropic.com/en/docs/about-claude/models if rates change.

Last updated: 2026-06-01
