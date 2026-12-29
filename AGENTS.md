# Reproduction policy

- Keep all original/harmonised datasets, model weights, complete predictions, generated work folders, queues, server identities, and operational records outside Git.
- This repository reports only full-data, pretrained, word/POS-pair, static non-binary BU. Do not add Train5k or bare-word results without an explicit request.
- Default seed is 1111 and the parser budget is ten complete passes, with epoch_size=0 and duplicate trees retained. A separate frozen Stanza POS tagger supplies predicted XPOS; parser actions do not predict POS.
- Preserve the full functional tags used by the reported training runs. The reported constituent metric strips function suffixes. Do not silently change training to category-only labels.
- Share upstream models and tagging policy across controlled comparisons. No new tokenizer or POS training is required by this baseline.
- All reported measures use jp-preprocessing/jp-evalb, shared alignment, and punctuation. Do not replace these scores with EVALB or CoreNLP scores.
- Preserve the exact converter and neural-source identities, dataset/checkpoint hashes, and the established bibliography keys. Record any future method change as a new condition.
