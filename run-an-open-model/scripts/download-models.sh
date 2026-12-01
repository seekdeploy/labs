set -e
# Downloads the three Qwen2.5 Instruct GGUF models from Qwen's Hugging Face repos into $MODELS.
mkdir -p "${MODELS:=/var/tmp/models}"; cd "$MODELS"
b=https://huggingface.co/Qwen
curl -sSL --retry 3 -o qwen2.5-0.5b-instruct-q4_k_m.gguf $b/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf
curl -sSL --retry 3 -o qwen2.5-1.5b-instruct-q4_k_m.gguf $b/Qwen2.5-1.5B-Instruct-GGUF/resolve/main/qwen2.5-1.5b-instruct-q4_k_m.gguf
curl -sSL --retry 3 -o qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf $b/Qwen2.5-7B-Instruct-GGUF/resolve/main/qwen2.5-7b-instruct-q4_k_m-00001-of-00002.gguf
curl -sSL --retry 3 -o qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf $b/Qwen2.5-7B-Instruct-GGUF/resolve/main/qwen2.5-7b-instruct-q4_k_m-00002-of-00002.gguf
sha256sum *.gguf > SHA256SUMS
echo DONE
