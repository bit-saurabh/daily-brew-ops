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

- First-pass complete evidence retrieval: Pending (/9).
- Queries with no required evidence: Pending (H8).
- Retrieval implementation commit: Pending.

The first-pass results will be measured after the targeted retrieval improvements. These improvements are based on development-set results and audit findings, not supplementary validation results.

Any subsequent tuning influenced by these supplementary results must be reported separately.