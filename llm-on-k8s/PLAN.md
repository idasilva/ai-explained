# Project: Run an LLM on Kubernetes (step by step)

Goal: deploy an open model inside my own cluster, put a small RAG app on top,
monitor it, and block bad releases with evals in the pipeline.

What I learn: model serving, GPUs on Kubernetes, RAG, AI observability, and eval gates.

---

## Rules for Claude Code (read first)

- Work on **one phase at a time**. Show me the plan for the phase before writing files.
- **Ask before** any command that creates cloud resources or costs money (`terraform apply`, GPU nodes).
- Never commit secrets. Use `.env` (git-ignored) and `.env.example`.
- Keep it simple. Explain each new file in 2–3 lines so I learn it.
- After each phase, update the checklist at the end of this file.

---

## Phase 1 — Run a model locally (free, no GPU)

1. Create a local cluster with **kind**.
2. Deploy a very small open model (for example `Qwen2.5-0.5B-Instruct`) with **vLLM** (CPU mode)
   or **Ollama** as a Kubernetes `Deployment` + `Service`.
3. Call it with `curl` using the **OpenAI-compatible API** (`/v1/chat/completions`).

**Done when:** `curl` returns an answer from the model running in my cluster.

## Phase 2 — Move to the cloud with a GPU (EKS)

1. **Terraform:** EKS cluster + a **GPU node group** (for example `g5.xlarge` or `g6.xlarge`),
   with `min_size = 0` so it can scale to zero.
2. GPU support: EKS GPU AMI + **NVIDIA device plugin**. Check with `nvidia-smi` in a test pod.
3. Deploy **vLLM** on the GPU node (Helm chart or plain manifests, deployed with **ArgoCD**).
   - Pin the model name and version.
   - Store the model weights on a PVC or S3, so pods don't download them on every start.
   - Add readiness/liveness probes (vLLM has `/health`).

**Done when:** the model answers from EKS, and the GPU node scales to zero when I stop it.
**Cost guard:** set an AWS budget alert, and scale the GPU node group to 0 after each session.

## Phase 3 — Monitor it

1. Install **kube-prometheus-stack** (Prometheus + Grafana).
2. Scrape vLLM's `/metrics` endpoint.
3. Add the **NVIDIA DCGM exporter** for GPU metrics.
4. Dashboard with: requests per second, latency (p50/p95), tokens per second,
   queue size, GPU use, GPU memory, and **cost per hour**.

**Done when:** I can see the dashboard move while I send requests.

## Phase 4 — A small RAG app on top

1. **FastAPI** app with one endpoint: `POST /ask`.
2. Load a few documents (for example my own runbooks or public docs).
3. Split them into chunks, create **embeddings**, and store them in **pgvector** (or Chroma).
4. On each question: find the top 3 chunks, send question + chunks to vLLM, return the answer
   **with the source** of each chunk.
5. Docker image + Kubernetes manifests, deployed by ArgoCD.

**Done when:** `/ask` answers questions from my documents and shows the sources.

## Phase 5 — Evals and the pipeline gate

1. **Golden dataset:** 20–30 questions with the expected answer and expected source.
2. **Grader script:** checks if the right source was found and the answer has the key facts.
   Print a score (0–100%) and the failed cases.
3. **Baseline:** save the first score in `evals/baseline.json`.
4. **CI (GitHub Actions):**
   - On every pull request: build, run unit tests, run evals.
   - **Fail the pipeline** if the score is lower than the baseline.
5. Save the eval results as pipeline artifacts.

**Done when:** a bad change (for example a broken prompt) makes the pipeline fail.

## Phase 6 — Safe rollout (bonus)

1. Use **Argo Rollouts** for a **canary**: send 10% of traffic to the new model or prompt.
2. Watch latency and errors in Prometheus; roll back automatically if they get worse.
3. Try a model swap (for example a bigger model) and compare score, latency, and cost.

**Done when:** I can change the model with a canary and roll back with one command.

---

## Folder structure (suggested)

```
llm-on-k8s/
├── PLAN.md
├── infra/terraform/        # EKS + GPU node group
├── k8s/                    # vLLM, app, monitoring (ArgoCD apps)
├── app/                    # FastAPI RAG app + Dockerfile
├── evals/                  # dataset, grader, baseline.json
└── .github/workflows/      # CI with the eval gate
```

## Checklist

- [ ] Phase 1 — local model on kind
- [ ] Phase 2 — vLLM on EKS GPU
- [ ] Phase 3 — monitoring dashboard
- [ ] Phase 4 — RAG app
- [ ] Phase 5 — eval gate in CI
- [ ] Phase 6 — canary rollout

## Story for interviews (fill in at the end)

- Problem:
- What I built:
- Numbers: latency, cost per 1k requests, eval score before/after:
- What I learned:
