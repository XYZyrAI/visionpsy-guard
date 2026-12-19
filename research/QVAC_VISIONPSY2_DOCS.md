# Tether QVAC VisionPsy2-850M — Technical SDK, Model & Ecosystem Reference

> **Verified:** 2026-12-19 | **Scope:** Official Hugging Face repos, GitHub repos, `model.safetensors` header inspection, npm/PyPI registries, QVAC docs, and llama.cpp release assets. No multi-GB weights were downloaded during research.
> **Tag legend:** `[VERIFIED <URL>]` = directly confirmed from live API, raw file, HTTP HEAD, or fetched page; `[SEARCH SNIPPET]` = confirmed via search index summary; `[UNVERIFIED]` = not directly confirmed / needs runtime test.

---

## 1. Executive Summary & Official Links

**VisionPsy2-850M** is an ~850M-parameter on-device vision-language model (VLM) released by **Tether AI Research** (`Tether Data, S.A. de C.V.`) under the **QVAC** ecosystem (`lastModified: 2026-12-10`, repo pushed `2026-12-03`). It fine-tunes `Qwen/Qwen3.5-0.8B` (keeping its stock `Qwen3_5ForConditionalGeneration` architecture — no `trust_remote_code` or custom patches required) via multi-arm SFT soup, logit distillation, and parallel GRPO RL task-vector merging, including programmatic IoU bounding-box verifiers.

| Resource | URL / ID | Status |
| :--- | :--- | :--- |
| **Main HF Model (BF16 safetensors)** | `qvac/VisionPsy2-850M` | `[VERIFIED https://huggingface.co/qvac/VisionPsy2-850M]` |
| **GGUF Weights (llama.cpp / QVAC SDK)** | `qvac/VisionPsy2-850M-GGUF` | `[VERIFIED https://huggingface.co/qvac/VisionPsy2-850M-GGUF]` |
| **Smaller Sibling (BF16 / GGUF)** | `qvac/VisionPsy2-490M`, `qvac/VisionPsy2-490M-GGUF` | `[VERIFIED https://huggingface.co/qvac/VisionPsy2-490M]` |
| **Official Inference Repo** | `tether-ai-research/qvac-visionpsy2` (Apache-2.0, 48★) | `[VERIFIED https://github.com/tether-ai-research/qvac-visionpsy2]` |
| **VisionPsy2 Technical Blog** | Hugging Face Blog | `[VERIFIED https://huggingface.co/blog/qvac/visionpsy2-blog]` |
| **QVAC SDK Monorepo** | `tetherto/qvac` (Apache-2.0, 981★, pushed `2026-12-19`) | `[VERIFIED https://github.com/tetherto/qvac]` |
| **QVAC Example Apps** | `tetherto/qvac-examples` (Apache-2.0, 20 self-contained demos) | `[VERIFIED https://github.com/tetherto/qvac-examples]` |
| **QVAC Docs & Site** | `https://docs.qvac.tether.io` / `https://qvac.tether.io` | `[VERIFIED https://github.com/tetherto/qvac]` |
| **QVAC Fabric LoRA Fine-Tune Repo** | `tether-ai-research/qvac-fabric-llm-finetune` | `[VERIFIED https://raw.githubusercontent.com/tether-ai-research/qvac-fabric-llm-finetune/main/README.md]` |
| **Legacy Predecessor (v1)** | `tether-ai-research/qvac-visionpsy-nano` (`VisionPsy-Nano-460M`) | `[VERIFIED https://github.com/tether-ai-research/qvac-visionpsy-nano]` |
| **Companion: BotPsy (Tool Calling)** | `qvac/BotPsy-0.8B` / `qvac/BotPsy-0.8B-GGUFs` | `[VERIFIED https://huggingface.co/qvac/BotPsy-0.8B]` |
| **Companion: TranscribePsy2 (ASR)** | `qvac/TranscribePsy2-0.6B` / `qvac/TranscribePsy2-0.6B-ggufs` | `[VERIFIED https://huggingface.co/qvac/TranscribePsy2-0.6B]` |

---

## 2. Public Downloadability & Exact File Sizes

All four VisionPsy2 Hugging Face repos are **public, ungated (`private: false`, `gated: false`)**, and direct `HEAD` requests returned `HTTP 200` with exact `Content-Length` headers `[VERIFIED https://huggingface.co/api/models/qvac/VisionPsy2-850M?blobs=true]` & `[VERIFIED https://huggingface.co/api/models/qvac/VisionPsy2-850M-GGUF?blobs=true]`.

### `qvac/VisionPsy2-850M` (Safetensors — 3,291 downloads)
- `model.safetensors`: **1,706,030,528 bytes (~1.59 GiB / 1.71 GB)** — HTTP 200 confirmed `[VERIFIED https://huggingface.co/qvac/VisionPsy2-850M/resolve/main/model.safetensors]`
- `tokenizer.json`: **12.8 MB**; `chat_template.jinja`: 7.7 KB; `config.json`: 2.7 KB; `preprocessor_config.json`: 390 B; `video_preprocessor_config.json`: 385 B; `generation_config.json`: 163 B; `ATTRIBUTIONS.md`: 58.4 KB

### `qvac/VisionPsy2-850M-GGUF` (62,251 downloads)
Every multimodal run requires **both** an LM GGUF **and** the shared Q8_0 vision projector (`mmproj-VisionPsy2-850M-q8.gguf`, **113,564,288 bytes / ~113.6 MB**, HTTP 200 confirmed).

| File | Quant | Imatrix | LM Size (MB) | Total w/ `mmproj` | Δ vs BF16 GGUF (68.98 Avg) | Recommendation |
| :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `VisionPsy2-850M-bf16.gguf` | BF16 | n/a | 1,516.7 MB | ~1,630 MB | 0.00 | Unquantized reference |
| `VisionPsy2-850M-q8_0.gguf` | Q8_0 | no | 811.8 MB (HTTP 200) | ~925 MB | **+0.02** | Best quality / effectively lossless |
| `VisionPsy2-850M-q5_k_m-imat.gguf` | Q5_K_M | yes | 578.0 MB | ~692 MB | **−0.07** | Best 5-bit |
| `VisionPsy2-850M-q5_k_m.gguf` | Q5_K_M | no | 578.0 MB | ~692 MB | −0.18 | Prefer `-imat` |
| `VisionPsy2-850M-q4_k_m-imat.gguf` | Q4_K_M | yes | **463.7 MB** (HTTP 200) | **~577 MB** | **−0.36** | **Official deployment sweet spot** |
| `VisionPsy2-850M-iq4_xs-imat.gguf` | IQ4_XS | yes | 504.1 MB | ~618 MB | −0.70 | Skip (bigger & worse than Q4_K_M-imat) |
| `VisionPsy2-850M-iq4_nl-imat.gguf` | IQ4_NL | yes | 516.0 MB | ~630 MB | −0.84 | Skip (bigger & worse than Q4_K_M-imat) |
| `VisionPsy2-850M-q4_0.gguf` | Q4_0 | no | 501.5 MB | ~615 MB | −1.50 | Legacy latency benches only |
| `mmproj-VisionPsy2-850M-q8.gguf` | Q8_0 (ViT+merger) | n/a | 113.6 MB (HTTP 200) | — | — | **Mandatory for all GGUF runs** |

*(Source: `[VERIFIED https://huggingface.co/qvac/VisionPsy2-850M-GGUF/raw/main/README.md]` & HF API `?blobs=true`.)*

### `qvac/VisionPsy2-490M-GGUF` (14,859 downloads — ultra-small alternative)
Pruned to 16 LM layers, FFN 1828, vocab 144,256 (`q4_k_m-imat`: **244.3 MB** + `mmproj`: **113.6 MB** = **~358 MB**; `bf16`: 801.6 MB; `fp32`: 1,596.8 MB) `[VERIFIED https://huggingface.co/api/models/qvac/VisionPsy2-490M-GGUF?blobs=true]`. Overall benchmark avg **60.98** vs 850M's **69.30** (actually slightly higher on MME-RealWorld: 59.79 vs 56.72, but much weaker on OmniDocBench/CC-OCR/MMMU) `[VERIFIED https://raw.githubusercontent.com/tether-ai-research/qvac-visionpsy2/main/README.md]`.

---

## 3. Architecture & Exact `config.json` Specifications

Extracted directly from `config.json`, `preprocessor_config.json`, `video_preprocessor_config.json`, `generation_config.json`, and the 58,680-byte `model.safetensors` JSON header (HTTP Range bytes `0..58687`) `[VERIFIED https://huggingface.co/qvac/VisionPsy2-850M/raw/main/config.json]`:

| Component | Spec |
| :--- | :--- |
| **Architecture Class** | `Qwen3_5ForConditionalGeneration` (`model_type: qwen3_5`), **473 BF16 tensors** |
| **Base Model** | `Qwen/Qwen3.5-0.8B` (MTP head dropped: `mtp_num_hidden_layers: 0`) |
| **Parameter Count** | ~850M total (~750M LM + ~100M vision encoder & merger) |
| **Precision (HF)** | `bfloat16` (`tie_word_embeddings: true` — no separate `lm_head` tensor) |
| **LM Backbone** | **24 layers**, hybrid **3:1** layout: **18 `linear_attention` (Gated DeltaNet)** + **6 `full_attention`** (`layers 3, 7, 11, 15, 19, 23`; `full_attention_interval: 4`) |
| **LM Hidden / FFN** | `hidden_size: 1024`, `intermediate_size: 3584`, `hidden_act: silu`, `rms_norm_eps: 1e-6` |
| **Full-Attention Heads** | `num_attention_heads: 8`, `num_key_value_heads: 2` (GQA), `head_dim: 256`, `attn_output_gate: true`, `attention_bias: false` |
| **Linear-Attention (DeltaNet)** | `linear_conv_kernel_dim: 4`, `linear_num_key_heads: 16`, `linear_key_head_dim: 128`, `linear_num_value_heads: 16`, `linear_value_head_dim: 128`, `mamba_ssm_dtype: float32` |
| **RoPE / Position** | `mrope_interleaved: true`, `mrope_section: [11, 11, 10]`, `partial_rotary_factor: 0.25`, `rope_theta: 10000000` |
| **Vocabulary** | `248,320` (full Qwen3.5 multilingual vocab) |
| **Context Length** | `max_position_embeddings: 262,144` in `config.json`, **evaluated & officially configured at `131,072` tokens** |
| **Vision Encoder (`model.visual`)** | `qwen3_5_vision`: **12 layers**, `hidden_size: 768`, `intermediate_size: 3072`, `num_heads: 12`, `hidden_act: gelu_pytorch_tanh`, `patch_size: 16`, `temporal_patch_size: 2`, `num_position_embeddings: 2304`, `deepstack_visual_indexes: []` |
| **Connector (`visual.merger`)** | 2×2 spatial patch merger (`spatial_merge_size: 2`) + 2-layer MLP (`3072 -> 3072 -> 1024`) |
| **Image Preprocessing** | `Qwen3VLProcessor` / `Qwen2VLImageProcessorFast`; `shortest_edge: 65536` (~64 visual tokens min), `longest_edge: 16777216` (~16,384 visual tokens max), `image_mean/std: [0.5, 0.5, 0.5]` `[VERIFIED https://huggingface.co/qvac/VisionPsy2-850M/raw/main/preprocessor_config.json]` |
| **Video Preprocessing** | `Qwen3VLVideoProcessor` present in repo (`shortest_edge: 4096`, `longest_edge: 25165824`), though official vLLM `serve.sh` disables video (`"video": 0`) `[VERIFIED https://huggingface.co/qvac/VisionPsy2-850M/raw/main/video_preprocessor_config.json]` |
| **`llama.cpp` Arch Strings** | `qwen35` (LM) + `qwen3vl_merger` (mmproj) via `libmtmd` |
| **HF `transformers_version`** | Config authored with `5.9.0`; minimum required `>=5.9` |

*(Note: 1 visual token ≈ 32×32 pixels after 16×16 patching + 2×2 spatial merger; e.g., 512×512 ≈ 256 visual tokens, 1024×1024 ≈ 1,024 visual tokens, 1920×1080 ≈ ~2,000 visual tokens — well within the trained 64–16,384 budget.)*

---

## 4. License & Legal Provenance

- **License:** **Apache 2.0** (both `qvac/VisionPsy2-850M`, `qvac/VisionPsy2-850M-GGUF`, `tether-ai-research/qvac-visionpsy2`, `tetherto/qvac`, and `tetherto/qvac-examples`) `[VERIFIED https://huggingface.co/qvac/VisionPsy2-850M/raw/main/README.md]`.
- **Upstream Lineage & Training Data Attributions:**
  - Base model: `Qwen/Qwen3.5-0.8B` (Apache 2.0)
  - Teacher / Judge models: `Qwen/Qwen3.5-2B` (Apache 2.0), `Qwen/Qwen3.6-27B` (Apache 2.0)
  - Datasets: `nvidia/Nemotron-Image-Training-v3` (CC-BY 4.0), subset of `HuggingFaceM4/FineVision` (CC-BY 4.0, note underlying dataset subsets may carry source-specific terms), `ChrisDing1105/MMIF-23k` (Apache 2.0). Full notices live in `ATTRIBUTIONS.md` (58.4 KB).
- **Important wording nuance:** While the HF YAML license field is strictly `apache-2.0`, the model card / GitHub README include *"released for research and educational exploration"* / *"under the Apache 2.0 license for research and educational purposes"* language (not a non-commercial license restriction, but worth noting in hackathon write-ups and keeping safety disclaimers). Verify exact DoraHacks track rules for commercial/open-source licensing compatibility.

---

## 5. Benchmarks, Performance & Realistic Capabilities

Evaluated in-house via VLMEvalKit in **non-thinking mode**, greedy decoding (`temperature=0`), LLM judge `Qwen3.6-27B` `[VERIFIED https://huggingface.co/qvac/VisionPsy2-850M/raw/main/README.md]`.

### Headline Scores (HF BF16 via vLLM vs Key Benchmarks)
- **Overall 26-benchmark mean:** **69.30** (beats `Qwen3.5-2B` at 69.25, `LFM3-VL-2B` at 68.36, `Qwen3.5-0.8B` at 59.70, `InternVL3.5-1B` at 58.90, `VisionPsy2-490M` at 60.98)
- **Strengths (where it excels):**
  - **Document & OCR (77.8 avg):** DocVQA **95.55**, OCRBench **87.50**, TextVQA **85.90**, ChartQA **81.20**, CC-OCR **76.67**, InfoVQA **75.19**, OmniDocBench **70.80**
  - **Multi-image comparison:** MUIRBench **68.42** (+12.42 over Qwen3.5-0.8B!)
  - **Hallucination resistance:** POPE F1 **88.07**
  - **Knowledge / Diagrams / Science:** ScienceQA **88.89**, MME-Cognition **89.20**, AI2D **79.27**, MathVista **68.70**
- **Relative Weaknesses (design around these!):**
  - **Fine-grained spatial / visual puzzle reasoning:** BabyVision **15.72** (still low!)
  - **Dense/hard OCR v2:** OCRBench v2 **49.43** (complex layouts/handwriting/tables drop sharply vs DocVQA's 95.55)
  - **Real-world cluttered scenes:** MME-RealWorld **56.72** (note 490M scored 59.79), MMIU **53.95**
  - **Hard academic reasoning:** MMMU **46.67**
  - **Strict instruction formatting:** MM-IFEval **58.35** (use **JSON Schema constrained decoding** in `llama-server` / `@qvac/sdk` whenever structured action output matters!)

### On-Device Mobile Latency Reference (`Q4_0` GGUF)
| Device | TTFT (512×512) | TTFT (2048×1024) | Decode tok/s | Peak RAM (512) | Peak RAM (2048) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Apple iPhone 17 (GPU) | 0.22 s | 2.76 s | 98.4 tok/s | 812 MiB | 1,024 MiB |
| Samsung Galaxy S26+ (GPU) | 2.08 s | 33.10 s | 74.9 tok/s | 1,209 MiB | 1,429 MiB |
| Google Pixel 11 Pro (GPU) | 2.51 s | 37.62 s | 55.1 tok/s | 1,280 MiB | 1,496 MiB |

*Takeaway for live Computer Use / camera apps:* Keep input screenshots resized around **512–1024 px** (not 4K/2048×1024) for mobile/CPU responsiveness — prefill grows dramatically with visual token count!

---

## 6. Prompt Format, Chat Template, Special Tokens & Grounding/Tool Schema

Extracted directly from `chat_template.jinja` and `tokenizer_config.json` `[VERIFIED https://huggingface.co/qvac/VisionPsy2-850M/raw/main/chat_template.jinja]` & `[VERIFIED https://huggingface.co/qvac/VisionPsy2-850M/raw/main/tokenizer_config.json]`.

### Two Non-Negotiable Prompt Rules
1. **Put the image BEFORE the text** in every user message block.
2. **Keep `enable_thinking=False` (non-thinking mode)** across all runtimes.

### Exact Rendered Prompt Structure
```text
<|im_start|>system
{optional system prompt / tools XML block}<|im_end|>
<|im_start|>user
<|vision_start|><|image_pad|><|vision_end|>{user text prompt}<|im_end|>
<|im_start|>assistant
<think>

</think>

```
> **Subtle Template Discovery:** Line 149 of `chat_template.jinja` literally comments:
> `{#- VisionPsy2 is a non-thinking model: always pre-fill an empty think block, regardless of enable_thinking. #}`
> `{{- '<|im_start|>assistant\n<think>\n\n</think>\n\n' }}`
> So in Hugging Face `transformers`, `apply_chat_template(..., add_generation_prompt=True, enable_thinking=False)` always pre-fills an empty `<think>\n\n</think>\n\n` block. **However**, `llama-server` and `@qvac/sdk` default to thinking ON and must be explicitly told to turn it off (see §8), otherwise answers land in `reasoning_content` and `content` comes back empty!

### Key Special & Added Tokens (`tokenizer_config.json`)
| ID | Token | Special? | Role |
| :---: | :--- | :---: | :--- |
| `248044` | `<|endoftext|>` | Yes | Pad token / text EOS (`text_config.eos_token_id`) |
| `248045` | `<|im_start|>` | Yes | Turn start |
| `248046` | `<|im_end|>` | Yes | Turn end / primary EOS (`config.json`, `generation_config.json` uses `[248046, 248044]`) |
| `248047` / `248048` | `<|object_ref_start|>` / `<|object_ref_end|>` | Yes | Inherited Qwen3.5 grounding label delimiters |
| `248049` / `248050` | `<|box_start|>` / `<|box_end|>` | Yes | Inherited Qwen3.5 bounding box delimiters |
| `248051` / `248052` | `<|quad_start|>` / `<|quad_end|>` | Yes | Inherited Qwen3.5 quad polygon delimiters |
| `248053` / `248054` | `<|vision_start|>` / `<|vision_end|>` | Yes | Image/video block wrappers |
| `248055` / `248056` / `248057` | `<|vision_pad|>` / `<|image_pad|>` / `<|video_pad|>` | Yes | Vision placeholder tokens |
| `248058` / `248059` | `<tool_call>` / `</tool_call>` | No | XML tool-call wrappers (used by `chat_template.jinja`) |
| `248066` / `248067` | `<tool_response>` / `</tool_response>` | No | Tool response wrappers |
| `248068` / `248069` | `<think>` / `</think>` | No | Reasoning delimiters (empty block pre-filled) |

### Tool-Calling Format (from `chat_template.jinja`)
When `tools=[...]` is passed, the template injects an XML tool schema into the system prompt and instructs the model to reply with:
```xml
<tool_call>
<function=example_function_name>
<parameter=example_parameter_1>
value_1
</parameter>
</function>
</tool_call>
```
*(Caveat: VisionPsy2-850M is vision-first, not specifically benchmarked for multi-step tool-calling like `BotPsy-0.8B`; for Computer Use reliability, use **structured JSON Schema output** in `llama-server` / `@qvac/sdk` or verify tool-calling empirically before relying on raw XML parsing.)*

### GUI Grounding / Bounding Box Coordinates
- **Blog confirmation:** VisionPsy2-850M was GRPO RL-trained with *"strict programmatic verifiers for OCR transcription (edit distance), key-information extraction (ANLS), tables (TEDS), **bounding boxes (IoU)**"* `[VERIFIED https://huggingface.co/blog/qvac/visionpsy2-blog]`.
- **Coordinate convention:** Inherited `Qwen3.5` family standard uses **normalized `[0, 1000]` coordinates** (`[x_min, y_min, x_max, y_max]`, pixel = `coord / 1000 * dim`) `[SEARCH SNIPPET]`. The VisionPsy2 blog/model card itself does **not** explicitly document an exact prompt template or bbox schema string — `[UNVERIFIED]` until tested against a real screenshot once weights are downloaded! *(Recommendation for Computer Use apps: test both raw prompt grounding AND JSON Schema-constrained `{ "action": "click", "x": 0..1000, "y": 0..1000 }` outputs, plus hybrid OCR/DOM/Set-of-Mark overlays — SoM labels play straight into VisionPsy2's 95.55 DocVQA / 87.5 OCR strength!)*

### Recommended Decoding Parameters
- **Default (benchmark & reliable agents):** Greedy — `do_sample=False` / `temperature=0`, `repeat_penalty=1.0` (no presence penalty).
- **Varied text (Qwen3.5 non-thinking preset):** `temperature=0.7, top_p=0.8, top_k=20, presence_penalty=1.5` *(note: `transformers` `generate()` does NOT support `presence_penalty`; use `vLLM` or `llama.cpp` if you want it)* `[VERIFIED https://raw.githubusercontent.com/tether-ai-research/qvac-visionpsy2/main/hf-inference/usage_inference.py]`.

---

## 7. Inference & SDK Options Matrix

| Runtime | Package / Version | Format | Windows RTX 4090 Support | Structured JSON Schema? | Hosted API? | Notes |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| **Hugging Face `transformers`** | `transformers>=5.9`, `torch>=2.4`, `torchvision>=0.19`, `accelerate>=1.0`, `huggingface_hub>=1.0`, `Pillow>=10.0` `[VERIFIED https://raw.githubusercontent.com/tether-ai-research/qvac-visionpsy2/main/hf-inference/requirements.txt]` | BF16 safetensors (~1.59 GiB) | **Excellent** (CUDA) | Via outlines/custom logits only | No | Easiest for Python scripting, eval, and **LoRA fine-tuning** |
| **`llama.cpp` (`libmtmd`)** | Pinned tag `b11938` (`llama-mtmd-cli`, `llama-server`) `[VERIFIED https://raw.githubusercontent.com/tether-ai-research/qvac-visionpsy2/main/llama-cpp-inference/scripts/config.sh]` | GGUF + `mmproj` (~577 MB Q4_K_M-imat / ~925 MB Q8_0) | **Excellent — Prebuilt Windows CUDA 12.4/13.4 & Vulkan & CPU zips exist!** `[VERIFIED https://github.com/ggml-org/llama.cpp/releases/expanded_assets/b11938]` | **Yes** (`json_schema` / GBNF in OpenAI API) | Localhost OpenAI API | Zero C++ compile needed; ultra-low RAM/VRAM; fastest iteration for desktop apps |
| **QVAC SDK (JS/TS)** | `@qvac/sdk` (tested w/ `0.24.0`; npm `latest` is **`0.27.0`**, Apache-2.0) + `bare-runtime-win32-x64` (`1.40.2`) `[VERIFIED https://registry.npmjs.org/%40qvac%2Fsdk/latest]` | GGUF + `mmproj` | **Yes** (`win32-x64`, Windows 10+, Vulkan >=1.4 & CUDA) `[VERIFIED https://docs.qvac.tether.io/sdk/platform-support/]` | **Yes** (`response_format: { type: "json_schema" }`) `[SEARCH SNIPPET]` | No (local / P2P) | **Best bonus points for "Built with QVAC SDK" showcase**; watch SDK default overrides (§8)! |
| **QVAC SDK (Python)** | `tetherto-qvac-sdk` (PyPI `latest`: **`0.27.0`**, Python `>=3.10`) `[VERIFIED https://pypi.org/pypi/tetherto-qvac-sdk/json]` | GGUF + `mmproj` | Yes (`win32-x64`) | Yes (same worker schema) | No | Self-contained Bare worker, no Node needed; `[UNVERIFIED]` exact vision kwargs parity with JS `0.24.0` snippet |
| **QVAC CLI / Local Server** | `@qvac/cli` (npm `latest`: **`0.23.0`**, Apache-2.0) `[VERIFIED https://registry.npmjs.org/%40qvac%2Fcli/latest]` | GGUF | Yes | Yes | Localhost `127.0.0.1:11435/v1` | OpenAI-compatible server (`qvac sdk serve --openai`) |
| **vLLM** | `vllm==0.25.1`, **pin `transformers==5.14.1`** `[VERIFIED https://raw.githubusercontent.com/tether-ai-research/qvac-visionpsy2/main/vllm-inference/scripts/setup.sh]` | BF16 safetensors | **Poor on native Windows** (Linux/WSL2 only for vLLM CUDA wheels) | Yes | Localhost `127.0.0.1:8000/v1` | Newer transformers breaks Qwen3-VL image parsing in vLLM 0.25.1 (`Found 1 <|image_pad|> tokens...` error) |
| **Ollama** | Not in default Ollama library registry `[SEARCH SNIPPET]` | Would require custom Modelfile/import | N/A | — | No | `qwen35` + `qwen3vl_merger` GGUF support in Ollama `[UNVERIFIED]` — prefer `llama.cpp` |
| **ONNX / WebGPU** | No official ONNX export published | — | N/A | — | No | QVAC docs note browser WebGPU supports **LLM completion only** (`shader-f16`) `[VERIFIED https://docs.qvac.tether.io/sdk/platform-support/]` |
| **Hosted API / HF Providers** | `inferenceProviderMapping: {}` `[VERIFIED https://huggingface.co/api/models/qvac/VisionPsy2-850M?expand[]=inferenceProviderMapping]` | — | — | — | **None** | Local/edge-only model; no official hosted API, OpenRouter, Together, or Fireworks endpoint |

**Exact Verified `llama.cpp` `b11938` Windows Prebuilt Release Assets** `[VERIFIED https://github.com/ggml-org/llama.cpp/releases/expanded_assets/b11938]`:
- CUDA 12.4: `llama-b11938-bin-win-cuda-12.4-x64.zip` **AND** `cudart-llama-bin-win-cuda-12.4-x64.zip` (extract both into the same folder!)
- CUDA 13.4: `llama-b11938-bin-win-cuda-13.4-x64.zip` **AND** `cudart-llama-bin-win-cuda-13.4-x64.zip`
- Vulkan (no CUDA toolkit needed): `llama-b11938-bin-win-vulkan-x64.zip`
- CPU-only fallback: `llama-b11938-bin-win-cpu-x64.zip`

---

## 8. Copy-Paste Quickstart Snippets (Verified From Official Repos)

### A. Hugging Face Transformers (Python) `[VERIFIED https://raw.githubusercontent.com/tether-ai-research/qvac-visionpsy2/main/hf-inference/usage_inference.py]`
```python
import torch
from transformers import AutoModelForImageTextToText, AutoProcessor

model_id = "qvac/VisionPsy2-850M"
processor = AutoProcessor.from_pretrained(model_id)
model = AutoModelForImageTextToText.from_pretrained(
    model_id, dtype=torch.bfloat16, device_map="auto"
).eval()

messages = [{"role": "user", "content": [
    {"type": "image", "url": "sample.png"},  # local path or http(s) URL; IMAGE FIRST
    {"type": "text", "text": "Extract all fields as JSON."},
]}]
inputs = processor.apply_chat_template(
    messages, add_generation_prompt=True, tokenize=True, return_dict=True,
    return_tensors="pt", enable_thinking=False,
).to(model.device)

with torch.inference_mode():
    out = model.generate(**inputs, max_new_tokens=256, do_sample=False)
print(processor.decode(out[0, inputs["input_ids"].shape[1]:], skip_special_tokens=True))
```

### B. `llama.cpp` (`llama-server` OpenAI-compatible API) `[VERIFIED https://raw.githubusercontent.com/tether-ai-research/qvac-visionpsy2/main/llama-cpp-inference/scripts/serve.sh]`
```powershell
.\llama-server.exe `
  -m models\VisionPsy2-850M-q8_0.gguf `
  --mmproj models\mmproj-VisionPsy2-850M-q8.gguf `
  --alias VisionPsy2-850M `
  -c 32768 -ngl 99 `
  --image-min-tokens 64 --image-max-tokens 16384 `
  --jinja --chat-template-kwargs "{\"enable_thinking\":false}" `
  --host 127.0.0.1 --port 8080
```
*(Use `-c 131072` for full benchmark context, or `-c 16384`/`32768` to save RAM/VRAM on smaller GPUs; `-ngl 0` for CPU-only. Use `--mmproj` + `--image` with `llama-mtmd-cli.exe` for one-shot CLI inference.)*

### C. QVAC SDK (`@qvac/sdk`, Windows x64) `[VERIFIED https://huggingface.co/qvac/VisionPsy2-850M-GGUF/raw/main/README.md]`
```bash
npm i @qvac/sdk@0.24.0 bare-runtime-win32-x64   # README tested @qvac/sdk 0.24.0; latest is 0.27.0 [UNVERIFIED compat]
```
**Critical SDK default overrides** (the SDK defaults differ from VisionPsy2's evaluation config!):
```javascript
import { loadModel, completion, unloadModel, VERBOSITY } from "@qvac/sdk";
import { resolve } from "node:path";

const modelId = await loadModel({
  modelSrc: resolve("./models/VisionPsy2-850M-q4_k_m-imat.gguf"),
  modelType: "llamacpp-completion",
  modelConfig: {
    projectionModelSrc: resolve("./models/mmproj-VisionPsy2-850M-q8.gguf"),
    device: "gpu",                 // or "cpu"
    ctx_size: 131072,              // SDK default is 1024! (lower e.g. 16384/32768 if tight on RAM)
    "image-min-tokens": 64,        // SDK default is 8!
    "image-max-tokens": 16384,     // SDK default is 4096!
    "image-max-megapixels": 1000,  // SDK default is 50 (rejects huge images)
    image_tile_mode: "disabled",   // match llama.cpp preprocessing
    verbosity: VERBOSITY.ERROR,
  },
});

const run = completion({
  modelId,
  history: [{
    role: "user",
    content: [
      { type: "media", path: resolve("image.jpg") },   // IMAGE FIRST
      { type: "text", text: "Describe this image." },
    ],
  }],
  stream: true,
  generationParams: {
    temp: 0,
    repeat_penalty: 1,     // SDK default is 1.1!
    predict: 2048,
    reasoning_budget: 0,   // SDK default turns thinking ON!
  },
});
for await (const event of run.events) {
  if (event.type === "contentDelta") process.stdout.write(event.text);
}
await unloadModel({ modelId });
```

---

## 9. Fine-Tuning & LoRA Reference (Game Track / Domain Adaptation)

Verified directly against the actual `model.safetensors` tensor keys (473 tensors) of `qvac/VisionPsy2-850M` `[VERIFIED https://huggingface.co/qvac/VisionPsy2-850M/resolve/main/model.safetensors]`:

### Exact Module Names for Hugging Face `peft` `LoraConfig`
Because `VisionPsy2-850M` has a **hybrid 3:1 Gated DeltaNet + Full Attention** backbone, standard Llama/Qwen2 target lists (`q_proj, k_proj, v_proj, o_proj`) **only hit 6 of the 24 layers**!

1. **Full-attention layers (6 layers: `3, 7, 11, 15, 19, 23`):**
   - `model.language_model.layers.<i>.self_attn.{q_proj, k_proj, v_proj, o_proj}`
2. **Gated DeltaNet linear-attention layers (18 layers: `0–2, 4–6, 8–10, 12–14, 16–18, 20–22`):**
   - `model.language_model.layers.<i>.linear_attn.{in_proj_qkv, in_proj_z, in_proj_a, in_proj_b, out_proj}`
   - *(Non-Linear params in linear_attn: `conv1d.weight` [6144,1,4], `A_log` [16], `dt_bias` [16], `norm.weight` [128] — leave frozen for LoRA.)*
3. **MLP blocks (all 24 LM layers):**
   - `model.language_model.layers.<i>.mlp.{gate_proj, up_proj, down_proj}`
4. **Vision Encoder (12 ViT blocks: `blocks.0..11`) — freeze by default for small datasets, unfreeze/LoRA only if domain pixels differ drastically:**
   - `model.visual.blocks.<i>.attn.{qkv, proj}`
   - `model.visual.blocks.<i>.mlp.{linear_fc1, linear_fc2}`
5. **Spatial Patch Merger (optional lightweight visual adapter):**
   - `model.visual.merger.{linear_fc1, linear_fc2}` (`[3072,3072]` and `[1024,3072]`)

**Recommended LM-only `target_modules` (Regex avoids accidentally touching `model.visual.*`):**
```python
target_modules = r"model\.language_model\.layers\.\d+\.(self_attn\.(q|k|v|o)_proj|linear_attn\.(in_proj_qkv|in_proj_z|in_proj_a|in_proj_b|out_proj)|mlp\.(gate|up|down)_proj)"
```
*(Alternatively, `target_modules="all-linear"` hits all linear layers including vision — filter/freeze `model.visual` explicitly if you only want LM adaptation.)*

### VLM LoRA Best Practices
- **Assistant/completion-only loss:** Mask out `<|vision_start|><|image_pad|>...<|vision_end|>` and user prompt tokens with `-100` so heavy visual token counts don't dilute gradient signal.
- **No quantization needed on RTX 4090:** Full **BF16 weights are only ~1.6 GiB**! You can run standard BF16 LoRA (or even full fine-tuning!) easily inside 20.6 GiB free VRAM with `gradient_checkpointing` and small batch size + grad accumulation.
- **On-device LoRA alternative:** Tether provides `tether-ai-research/qvac-fabric-llm-finetune` (GGML/llama.cpp LoRA fine-tuning across CUDA/Vulkan/Metal) — note `[UNVERIFIED]` whether `qvac-fabric-llm-finetune` currently supports multimodal (`qwen35` + `mmproj`) vision inputs vs text-only LLMs; **prefer HF `transformers` + `peft` (BF16) on RTX 4090**, then merge (`merge_and_unload()`) and convert to GGUF via `llama.cpp`'s `convert_hf_to_gguf.py` if shipping in QVAC SDK!

---

## 10. Companion QVAC Models & Starter Examples

### Relevant Companion Models (All Public, Ungated, Apache-2.0)
| Model | Size (`GGUF` / BF16) | Role / Pairing Idea |
| :--- | :--- | :--- |
| `qvac/VisionPsy2-490M-GGUF` | ~358 MB total (`q4_k_m-imat` + `mmproj`) | Ultra-fast fallback for mobile/low-end edge devices `[VERIFIED https://huggingface.co/api/models/qvac/VisionPsy2-490M-GGUF?blobs=true]` |
| `qvac/BotPsy-0.8B` / `BotPsy-0.8B-GGUFs` | BF16: 1,627 MB / `q4_k_m-imat`: **504.8 MB** / `q8_0`: 774.2 MB | **Function-calling / agentic tool-use** LLM (also built on `Qwen3.5-0.8B`!): VisionPsy2 sees screen/image → BotPsy routes structured multi-step tool calls `[VERIFIED https://huggingface.co/qvac/BotPsy-0.8B/raw/main/README.md]` |
| `qvac/TranscribePsy2-0.6B-ggufs` | `q4_0-imat`: **410.9 MB** / `q8_0`: 714.9 MB | Multilingual European ASR (25 languages, Parakeet-TDT-0.6B-v3 fine-tune) for voice-driven vision agents `[VERIFIED https://huggingface.co/qvac/TranscribePsy2-0.6B/raw/main/README.md]` |
| `qvac/TranscribePsy-250M-EU-sub-gguf` | **290.8 MB** | Smaller 8-language ASR option |

### Relevant Example Apps in `tetherto/qvac-examples` `[VERIFIED https://raw.githubusercontent.com/tetherto/qvac-examples/main/README.md]`
Great architectural templates (all Apache-2.0, local-first, no API keys):
- **`qvac-invoice-manager-demo`** — Scans/receipts → JSON Schema grammatically enforced structured table + arithmetic rechecked in code → CSV export (matches VisionPsy2's 95.55 DocVQA strength!)
- **`qvac-realtime-vision`** — Webcam + `@qvac/onnx` object/hand detection + VLM narration + two body-controlled mini-games
- **`qvac-smart-camera`** — `@qvac/onnx` YOLOv10 boxes + VLM risk verdict
- **`qvac-desk-tidy-demo`** — Local file/screenshot sorting via VLM description + embeddings, undoable plan
- **`qvac-gym-training`** — Multi-frame video sampling (10 frames) → VLM form coaching
- **`qvac-prompt-injection-game-demo`** — Local multi-model Bare pipeline inside browser UI

---

## 11. Hardware Recommendation: This Windows Machine + Consumer Tiers

### This Machine (Verified Coordinator Specs)
- **GPU:** NVIDIA GeForce **RTX 4090** (24,564 MiB VRAM, ~**20,610 MiB free**)
- **RAM:** 31.8 GB total (~**7.8 GB free currently**) — *watch system RAM when loading PyTorch wheels or big HF caches!*
- **Disk:** **C: 33.1 GB free** (DO NOT put venv/torch/HF cache on C:!), **D: 3,558.6 GB free** (put ALL venvs, npm cache, HF cache, and models on `D:\`!)
- **Runtimes:** Python 3.12.10 (no torch/transformers/peft installed globally), Node v26.15.0, `npm.cmd` 11.21.3, `git` present; no `uv`, `conda`, `ffmpeg`, or `docker` on PATH.

**Recommended Stack on This Machine:**
1. **Env / Cache Hygiene:** Create Python venv + set `HF_HOME`, `PIP_CACHE_DIR`, and model downloads on **`D:\`** (e.g., `D:\qvac-cache\...`) to keep `C:` safe above 30 GB free.
2. **Primary Hackathon Inference (App Demo / Everyday & Computer Use):**
   - **Option 1 (Recommended for fastest reliability & low RAM):** Prebuilt Windows **`llama.cpp` `b11938` (`win-cuda-12.4-x64` + `cudart` OR `win-vulkan-x64`)** running `VisionPsy2-850M-q8_0.gguf` + `mmproj-VisionPsy2-850M-q8.gguf` (~925 MB total, effectively lossless `+0.02` vs BF16!). Blazing fast on RTX 4090, OpenAI-compatible localhost HTTP server, native `json_schema` grammar enforcement, uses <2 GB RAM/VRAM! *(Also check GPU driver CUDA version via `nvidia-smi` before choosing `12.4` vs `13.4`.)*
   - **Option 2 (For QVAC Ecosystem Integration Bonus):** **`@qvac/sdk@0.24.0` + `bare-runtime-win32-x64`** (Node.js) pointing to `q4_k_m-imat` (~577 MB) or `q8_0` (~925 MB) with all §8C overrides. Wrap in an Electron/Node backend or showcase side-by-side — verifies native offline QVAC execution!
3. **Training / LoRA / Eval (Game Track or Custom Grounding):**
   - **Python 3.12 venv on `D:\`** with PyTorch CUDA + `transformers>=5.9` + `torchvision` + `peft` + `accelerate` loading `qvac/VisionPsy2-850M` in BF16 (~1.6 GiB VRAM!). An RTX 4090 with 20.6 GiB free VRAM can train LoRA in minutes — **even full fine-tuning fits comfortably**, and remember to keep DataLoader `num_workers=0` or low to stay inside ~7.8 GB free system RAM!

### Consumer Machine Tier Matrix (for Demo Portability / Judges)
| Hardware Tier | Recommended Runtime & Quant | RAM / VRAM Footprint |
| :--- | :--- | :--- |
| **Desktop GPU (8–24 GB VRAM)** | `llama.cpp` CUDA/Vulkan + `Q8_0` (+ `mmproj`), or BF16 `transformers` | ~1.0–2.5 GB VRAM |
| **Integrated GPU / Laptop (8–16 GB RAM)** | `llama.cpp` Vulkan or `@qvac/sdk` + `Q4_K_M-imat` (+ `mmproj`), `-c 8192` | ~0.8–1.5 GB RAM |
| **CPU-Only Windows/Linux/Mac** | `llama.cpp` `-ngl 0` + `VisionPsy2-850M-q4_k_m-imat` (or `490M` at ~358 MB) | ~0.6–1.2 GB RAM (resize images ≤512 px!) |
| **Phones (iOS/Android)** | `@qvac/sdk` (Swift/Kotlin/Expo) + `VisionPsy2-490M`/`850M` `Q4_K_M-imat` | ~0.8–1.3 GB Peak RSS |

---

## 12. Known Quirks, Pitfalls & Troubleshooting Checklist

1. **`Unrecognized model type qwen3_5`** → Upgrade to `transformers>=5.9` (for vLLM `0.25.1`, pin **exactly `transformers==5.14.1`** to avoid Qwen3-VL image token mismatch errors!).
2. **Empty `content` / rambling `<think>` output** → Always pass:
   - `transformers`: `enable_thinking=False`
   - `vLLM`: `extra_body={"chat_template_kwargs": {"enable_thinking": False}}`
   - `llama-mtmd-cli`: `--jinja`
   - `llama-server`: `--jinja --chat-template-kwargs '{"enable_thinking":false}'`
   - `@qvac/sdk`: `generationParams: { reasoning_budget: 0, repeat_penalty: 1, temp: 0 }`
3. **Missing `mmproj` file** → GGUF LM files will NOT accept images without `mmproj-VisionPsy2-850M-q8.gguf`!
4. **Wrong `@qvac/sdk` defaults** → Default `ctx_size=1024`, `image-min-tokens=8`, `image-max-tokens=4096`, `image-max-megapixels=50`, `repeat_penalty=1.1`, and thinking ON will silently degrade accuracy vs official benchmarks. Override all six explicitly.
5. **Image placed after text** → Hurts multimodal accuracy; always put image content items **before** the text item.
6. **Large image prefill latency** → Dynamic resolution up to 16,384 visual tokens makes 2048×1024 screenshots take **15× longer** to prefill on mobile GPUs than 512×512. Downscale/crop regions of interest (or cap `--image-max-tokens`) for interactive loops.
7. **System RAM pressure on this dev PC** → Free RAM is ~7.8 GB (even though VRAM is 20.6 GB free). Avoid loading large datasets into memory simultaneously; keep HF cache & venv on `D:\`.
8. **Hybrid LoRA traps** → Only targeting `q_proj/k_proj/v_proj/o_proj` skips 75% of the model (18 DeltaNet layers!). Use the regex in §9.
9. **Verify `@qvac/sdk` version drift** → VisionPsy2 docs explicitly tested `@qvac/sdk@0.24.0`, while npm `latest` is `0.27.0`. Pin `0.24.0` first if hitting schema/config surprises, then test upgrading.
10. **Verify exact bbox format once weights are downloaded** → Smoke-test `qvac/VisionPsy2-850M` on a labeled UI screenshot right after downloading to confirm whether `[x1,y1,x2,y2]` in `[0,1000]` or `<|box_start|>` tokens give highest IoU/click accuracy.
