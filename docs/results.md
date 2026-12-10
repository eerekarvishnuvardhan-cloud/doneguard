# Results so far

**Setup:** scripted test robot (6 failure types), one web-form task, 300 runs.
Split: 210 train / 45 val / 45 test. Checker: Qwen2-VL-2B with LoRA, trained 2 epochs on a free Colab T4.

| System | Accuracy | False "done" caught | Real "done" confirmed |
|---|---|---|---|
| Trust the robot's claim | 40% (18/45) | 0/27 | 18/18 |
| Untrained model | 40% (18/45) | 0/27 | 18/18 |
| Fine-tuned checker | 96% (43/45) | 25/27 | 18/18 |

Both errors were `typo_email` cases (missing "@").

## Limitations

- The test set has only 45 examples, so results can move by several points.
- The test uses the same page layout and the same six mistake types as training.
- The mistakes come from a scripted robot, not a real AI agent.
- These numbers show the pipeline works. They are not evidence of general performance.