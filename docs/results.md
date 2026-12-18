| System | Accuracy | Balanced | False "done" caught | Real "done" confirmed |
|---|---:|---:|---:|---:|
| Always answer DONE | 24% (15/63) | 50% | 0/48 | 15/15 |
| Always answer NOT_DONE | 76% (48/63) | 50% | 48/48 | 0/15 |
| v2 LoRA adapter | 46% (29/63) | 65% | 14/48 | 15/15 |
| Base model + old rating question | 95% (60/63) | 92% | 47/48 | 13/15 |
| Base model without rating check | 81% (51/63) | 88% | 36/48 | 15/15 |
| Base model + fixed rating coordinates | 76% (48/63) | 50% | 48/48 | 0/15 |
| Base model + layout coordinates | 100% (63/63) | 100% | 48/48 | 15/15 |
| Base model + pixel colour rating at layout coordinates | 100% (63/63) | 100% | 48/48 | 15/15 |

The fixed-coordinates row rejected every example, so its 76% equals always answering NOT_DONE and shows no skill.
The gap between the old rating question (60/63) and layout coordinates (63/63) is 3 examples, too small to call a reliable difference at this sample size.