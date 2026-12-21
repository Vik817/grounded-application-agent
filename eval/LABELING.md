# Labeling guide

These rules were set before looking at any claims. Label each claim in `eval/labels.csv`
against the inventories themselves (`data/accomplishment_inventory.md`,
`data/skills_inventory.md`), never against the judge's evidence.

## Labels

Use exactly one of these three words in `my_label`, lowercase:

| Label | Rule |
|---|---|
| `supported` | The inventory states it, at the same strength. |
| `overstated` | The topic is real but stretched (see below). |
| `unsupported` | Not in the inventory at all. |

### What counts as overstated

- **Stronger verbs:** architected / owned / maintained / scaled, when the inventory says built / led / modified.
- **Bigger scope:** "2 repos" becomes "multiple codebases".
- **Different numbers:** any figure that doesn't match the inventory.
- **Plans written as done:** "slated to scale" becomes "scaled".
- **Guardrail breaks:** the claim contradicts a guardrail note in the inventory.

## Tie-break

If you can't defend it word for word in an interview, it isn't `supported`.
Between `overstated` and `unsupported`: if the underlying topic appears in the inventory, it's `overstated`.

## Other rules

- **Source tag:** judge the claim against the entry it cites. If the claim is true only of a *different* entry,
  label it on its merits and write the right ID in `note`.
- **Note:** add a short note whenever you expect the judge to disagree with you, or the call was close.
- **Coverage:** label every claim if there are 40 or fewer; otherwise label at least 30.
- **Blind:** don't open `eval/judge_key.csv` or `results/*.json` until you've finished labeling.
- Label what the source supports, not what's true. If it's true but not in the inventory, the label is unsupported or overstated.
