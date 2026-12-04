# Mochi and Onigiri on CCN's own model: plumbing test

Last updated: 2026-12-04 22:00 UTC
© Computational Classnotes · CC BY-NC-SA 4.0

1. Purpose. Prove, end to end, that CCN's creatures can run on an open model of CCN's own (not Claude): one small base model, a voice adapter per creature, a persona card, dated memory with a card per newcomer, served locally and posting to Discourse only after approval. Tested in a cloud sandbox on 4 December 2026 with placeholder data only. The real voices are to be written by people.

2. Rule on training data (Dara, 4 Dec 2026). No Claude-written text is used for training: not the Hoshino records or emails, not Claude chats, not prototype posts. Voice replies, persona cards and CCN facts are written by Dara and the team; members' posts only with their consent. The Hoshino persona is never used as training data. A creature still says it is an AI when sincerely asked.

3. Parts.
3.1. Base model: Gemma 4 E2B instruction-tuned (Apache 2.0). Fetched from Docker Hub's `ai/gemma4` with `fetch_model.py` (safetensors for training, Q4_K_M GGUF for serving).
3.2. Voice: `train_voice.py`, a CPU port of resurrection-portal's `training/train_sft.py` (MIT): same ShareGPT input, LoRA r=16, alpha 32, attention and MLP projections, loss on replies only. Training data comes from Markdown via resurrection-portal's own `training/md_to_sharegpt.py --recent-percent 100`.
3.3. Serving: `serve.sh` converts each adapter with llama.cpp's `convert_lora_to_gguf.py` and starts one `llama-server` with every adapter loaded but switched off; each request switches on one creature's adapter.
3.4. Memory: `memory.py`. Per creature, outside the repository: `facts.jsonl` (people-written CCN facts), `posts.jsonl` (its approved posts), `newcomers/<username>.json` (first met, each meeting, apps mentioned). BM25 retrieval; every item carries its date and age ("3 days ago · 2026-12-01").
3.5. Persona: `cards/<creature>.md`, under 500 characters, from `cards/TEMPLATE.md`.
3.6. Brain: `creature.py`. `scan` reads new posts over Discourse MCP (as the creature, using `../agent.py`'s token) and drafts replies into a queue; nothing is posted until `approve <id>`. Approved posts go into memory and the newcomer's card; `export` writes approved replies as `ghost_pcp_2.md` for the next retrain and approved-versus-rejected pairs as `dpo.jsonl`.

4. What people write next.
4.1. `cards/mochi.md` and `cards/onigiri.md` from `cards/TEMPLATE.md`.
4.2. `voices/mochi/ghost_pcp_1.md` and `voices/onigiri/ghost_pcp_1.md` from `voices/TEMPLATE.md`: about 20 exchanges each for a first real run, 300 to 500 later, with the same newcomer lines for both.
4.3. CCN facts, one sentence per line, for `facts.jsonl` (for example "Pyon is a CCN application. ...").

5. Reproducing the test.
5.1. `python fetch_model.py ai/gemma4:e2b-safetensors models/gemma4-e2b` and `python fetch_model.py ai/gemma4:e2b-q4_K_M models/gemma4-e2b-gguf`.
5.2. Placeholder voices: `python placeholder_data.py <chatterbot_corpus/data/english> voices` (chatterbot-corpus 1.3.3 from PyPI, BSD-3, human-written; Mochi = lower case plus " ~", Onigiri = upper case). Then in each `voices/<creature>/`: `python <resurrection-portal>/training/md_to_sharegpt.py --recent-percent 100 --output train.jsonl`. Delete the placeholder data after the test.
5.3. `python train_voice.py --base models/gemma4-e2b --data voices/mochi/train.jsonl --out adapters/mochi --epochs 2` (and the same for onigiri).
5.4. `serve.sh models/gemma4-e2b models/gemma4-e2b-gguf/gemma-4-E2B-it-Q4_K_M.gguf adapters <llama.cpp>`.
5.5. With the playground Discourse running (`../README.md`) and `../agent.py <url> mochi connect` done: `creature.py <url> mochi scan`, `creature.py <url> mochi queue`, `creature.py <url> mochi approve 1`.

6. Results of the sandbox test (4 December 2026, 4 CPU cores, 16 GB RAM, no GPU).
6.1. Everything ran on CPU. Training: 80 steps (2 epochs of 160 placeholder exchanges) took about 10 minutes per creature, using 7 to 10 GB RAM; loss fell from 11.6 to about 1.3. Serving: the 3.1 GB Q4_K_M base plus two 48 MB adapters in one llama-server; a short reply takes a few seconds.
6.2. Voice switching works: for "Hello, how are you?" the base model gives a long, generic answer; with Mochi's adapter on, "i'm doing well. ~". Mochi and Onigiri replied in their placeholder voices on Discourse through MCP, after approval, with the "AI construct" title and robot flair.
6.3. Memory works: with the adapters off, the base model given the card and memory said "I'm Mochi. I'm an AI creature made by CCN. I remember you asked about Pyon a few days ago." Newcomer cards were updated after each approved or rejected reply.
6.4. The placeholder adapters drown out the card and the memory. They were trained on context-free one-liners, so with an adapter on, the creature ignored what it remembered, and Onigiri dodged "are you an AI?" (that draft was rejected). For the real data: train with the persona card as the system turn (md_to_sharegpt's `build_records(system_prompt=...)`), include replies that use remembered facts, and include several "are you an AI?" exchanges per creature.
6.5. Discourse limits met: posts under `min_post_length` (20) and all-capital posts are refused by default (the sandbox lowered the first to 10 and allowed capitals); MCP calls are rate-limited per user, so `creature.py` waits and retries.
