# Running the local models (Llama 3.1 + Latxa-Instruct)

The local phase answers **RQ4**: does a Basque-tuned 8B with tools compete with
frontier models in Basque? It needs a machine with Ollama (CPU works for 8B
quantized; a GPU makes it pleasant).

## 1. Ollama + Llama 3.1

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama pull llama3.1:8b

python -m src.run --approach prompting    --provider ollama --model llama3.1:8b --lang eu --runs 3
python -m src.run --approach single-agent --provider ollama --model llama3.1:8b --lang eu --runs 3
# repeat with --lang en / es
```

## 2. Latxa-Instruct-8B (HiTZ)

Latxa-Instruct is published on Hugging Face as safetensors. Two routes into Ollama:

**A — community GGUF (check first, easiest):** search Hugging Face for
`Latxa-Llama-3.1-8B-Instruct GGUF`. If a trustworthy quantization exists:

```bash
# download the Q4_K_M .gguf, then:
cat > Modelfile <<'EOF'
FROM ./Latxa-Llama-3.1-8B-Instruct.Q4_K_M.gguf
TEMPLATE """{{ if .System }}<|start_header_id|>system<|end_header_id|>

{{ .System }}<|eot_id|>{{ end }}{{ range .Messages }}<|start_header_id|>{{ .Role }}<|end_header_id|>

{{ .Content }}<|eot_id|>{{ end }}<|start_header_id|>assistant<|end_header_id|>

"""
EOF
ollama create latxa-instruct -f Modelfile
```

**B — convert yourself** with llama.cpp (`convert_hf_to_gguf.py` + `llama-quantize`), same Modelfile after.

Then:

```bash
python -m src.run --approach prompting    --provider ollama --model latxa-instruct --lang eu --runs 3
python -m src.run --approach single-agent --provider ollama --model latxa-instruct --lang eu --runs 3
```

⚠️ **Tool-use caveat**: Latxa-Instruct inherits Llama 3.1's chat template, and Ollama's
function calling relies on the model following it. If tool calls come back malformed,
that is itself a finding for RQ4 — record it, don't patch it silently. The telemetry
(`tool_errors`, `tool_unknown`) captures it.

## 3. Fold into the leaderboard

```bash
python -m src.aggregate && python -m src.report && python -m src.site
git add results docs README.md && git commit -m "Local model results" && git push
```
