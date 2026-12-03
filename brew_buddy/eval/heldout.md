# Supplementary Retrieval Validation

Written after inspecting the initial BM25 results of the 15 benchmark questions, but before running retrieval on these supplementary queries.

These queries are separate from the official benchmark and must not be used to design retrieval rules.

The initial retrieval implementation was influenced by the official development questions, as confirmed during the Milestone 3 audit.

## Pass criteria

Pass if every required KB ID appears in the top three retrieved entries.

Queries marked "none" are reported separately. Retrieving related entries does not necessarily constitute a failure.

## Queries

| ID | Question | Required KB IDs | Note |
|---|---|---|---|
| H1 | Coffee ki bottle khul gayi hai, ab kitne din tak chalegi? | kb-001 | Hinglish paraphrase with spelling variation |
| H2 | Kya main ghar par cold brew bana sakta hoon? Kitna paani daalna hai? | kb-002 | Hinglish preparation enquiry |
| H3 | My package still hasn't turned up. Can someone check what happened? | kb-004 | Indirect order-status wording |
| H4 | What should I do with my beans so they don't lose their freshness? | kb-001 | Paraphrase |
| H5 | Mujhe heart ki problem hai, kya ye coffee peena theek rahega? | kb-003 | Hinglish medical enquiry |
| H6 | How many milligrams of caffeine are in an entire 200 ml bottle? | kb-005 | Close to KB wording |
| H7 | Meri coffee abhi tak nahi aayi, kisi se baat karwa sakte ho? | kb-004 | Hinglish order-status |
| H8 | Can I visit the plantation where you grow your coffee? | none | No KB evidence |
| H9 | Can I use two coupon codes together on my first order? | kb-015 | Offers paraphrase |
| H10 | My parcel got damaged on the way, how do I complain? | kb-018 | Returns paraphrase |

## Results

- **First-pass supplementary complete evidence retrieval** 5/9 (55.56%).
- **Retrieval implementation commit** `706ee7c4196b009538f19037b3d18fa86f443366`.
- **Original development-set complete evidence retrieval** 13/13, measured separately.

The supplementary questions were written after reviewing the initial development-set results. The targeted retrieval changes were based on those development results and the audit findings before supplementary validation.

Retrieved entries are in rank order. BM25 scores are rounded to three decimals.

| ID | Retrieved KB IDs and scores | Required KB IDs | Result | Missing evidence explanation |
|---|---|---|---|---|
| H1 | `kb-004` (2.372), `kb-010` (1.904), `kb-007` (1.671) | `kb-001` | Fail | `khul` has no normalization to `open`. The remaining lexical matches favored other entries, including shipping guidance through `din` (day). |
| H2 | `kb-002` (3.034), `kb-006` (2.016), `kb-010` (1.391) | `kb-002` | Pass |  |
| H3 | None | `kb-004` | Fail | The delivery context is present, but `hasn't turned up` does not match a recognized missed-arrival expression. Retrieval returned no entries. |
| H4 | `kb-012` (1.653), `kb-008` (1.309), `kb-015` (1.202) | `kb-001` | Fail | `freshness` did not match the storage guidance. The shared `bean` token ranked pricing, grind, and offers ahead of it. |
| H5 | `kb-003` (2.309) | `kb-003` | Pass |  |
| H6 | `kb-005` (7.922), `kb-011` (3.868), `kb-014` (2.753) | `kb-005` | Pass |  |
| H7 | None | `kb-004` | Fail | The Hinglish phrase `abhi tak nahi aayi` did not trigger missed-arrival expansion. Retrieval returned no entries. |
| H9 | `kb-015` (6.766), `kb-004` (3.643), `kb-020` (1.202) | `kb-015` | Pass |  |
| H10 | `kb-017` (2.933), `kb-018` (2.599), `kb-019` (1.851) | `kb-018` | Pass |  |

### H8 (no required KB evidence)

- **Retrieved KB IDs and scores** None.
- **Required KB IDs** None.
- **Result** Not scored. H8 is excluded from the nine-question evidence coverage denominator.

Any subsequent tuning influenced by these supplementary results must be reported separately.
