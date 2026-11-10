# 🔬 Nghiên Cứu Reverse Engineering AI (REA) — Tích Hợp Agentic AI Development

> **Mục tiêu**: Nghiên cứu, so sánh các giải pháp REA hiện tại trên thị trường, đánh giá khả năng tích hợp vào bộ agentic AI development hiện tại của project edumathmind.

---

## 1. Tổng Quan — Paradigm Shift

### 1.1 Reverse Engineering AI là gì?

Reverse Engineering AI (REA) là sự kết hợp giữa **AI/LLM** với các **công cụ reverse engineering truyền thống** (disassembler, decompiler, dynamic instrumentation) thông qua **agentic loop** để tự động hóa quá trình:

```mermaid
graph LR
    A[Target Binary/App] --> B[Decompile / Inspect]
    B --> C[AI Understand / Analyze]
    C --> D[Recreate / Clean-Room Code]
    D --> E[Test & Verify]
    E -.->|Iterate| B
```

### 1.2 Sự chuyển đổi từ Manual → Agentic

| Khía cạnh | Truyền thống | Agentic REA (2025-2026) |
|-----------|-------------|------------------------|
| **Phân tích** | Chuyên gia RE thủ công, đọc assembly | Agent tự động truy vấn decompiler |
| **Giao tiếp** | Copy/paste vào ChatGPT | MCP Server expose tools trực tiếp |
| **Context** | Dump toàn bộ → overflow | Progressive disclosure, compact schemas |
| **Output** | Pseudocode thô | Evidence-based findings có trích dẫn |
| **Tốc độ** | Ngày → tuần | Phút → giờ |

---

## 2. So Sánh Các Giải Pháp Hiện Tại

### 2.1 Bảng So Sánh Tổng Quan

| Công cụ | Loại | MCP Support | License | Stars | Use Case Chính |
|---------|------|-------------|---------|-------|----------------|
| **REA** (`morluto/rea`) | MCP Server + CLI + Skills | ✅ Native | MIT | 403k⭐ | Full-stack RE: binary, JS/Electron, APK, .NET |
| **Open-ReverseLab** | MCP Server + Knowledge Base | ✅ Native | Open Source | Growing | Security research, CTF, malware analysis |
| **GhidraMCP** | MCP Bridge for Ghidra | ✅ Native | Open Source | ~15k⭐ | Autonomous Ghidra control via agent |
| **GhidrAssist** | Ghidra Plugin + MCP | ✅ Via companion | Open Source | ~8k⭐ | Interactive Ghidra UI assistant |
| **LLM4Decompile** | Specialized LLM (1.3B-33B) | ❌ Standalone | Open Source | ~5k⭐ | Binary → C translation model |
| **ReverserAI / r2ai** | Binary Ninja / radare2 Plugin | ❌ Plugin | Open Source | ~3k⭐ | Offline local LLM analysis |
| **DecompAI** | Containerized Agent | ❌ | Open Source | ~2k⭐ | CTF automation, GDB + Ghidra |
| **OpenAPK / BINNY** | Agent Harness for APK | ❌ | Open Source | Emerging | Android-specific RE |

### 2.2 Chi Tiết Từng Giải Pháp

---

#### 🏆 **REA — Reverse Engineer Anything** (`morluto/rea`)

> **Đánh giá: ⭐⭐⭐⭐⭐ — Giải pháp toàn diện nhất, phù hợp nhất cho tích hợp agentic**

**Kiến trúc:**
```
┌──────────────────────────────────────────────┐
│  AI Agent (Claude Code / Cursor / Codex)     │
│  ┌──────────────────────────────────────┐    │
│  │  Agent Skills (SKILL.md)             │    │
│  │  "Recipe" — khi nào gọi tool nào    │    │
│  └──────────────────────────────────────┘    │
│              │ MCP Protocol                  │
│  ┌──────────────────────────────────────┐    │
│  │  REA MCP Server                      │    │
│  │  "Kitchen" — expose tools            │    │
│  │  ┌────────┐ ┌────────┐ ┌──────────┐ │    │
│  │  │ Ghidra │ │ Hopper │ │  JADX    │ │    │
│  │  │ IDA    │ │ Kuna   │ │ DevTools │ │    │
│  │  └────────┘ └────────┘ └──────────┘ │    │
│  └──────────────────────────────────────┘    │
└──────────────────────────────────────────────┘
```

**Khả năng phân tích:**

| Target | Engine | Cần Native Tool? |
|--------|--------|-----------------|
| JavaScript/Electron apps | Built-in AST parser | ❌ Không |
| Native binaries (PE/ELF/Mach-O) | Ghidra / Hopper / IDA | ✅ Có |
| Android APK/DEX | JADX + Ghidra | ✅ Có |
| .NET assemblies | Built-in | ❌ Không |
| WebAssembly (WASM) | Built-in | ❌ Không |
| Websites / Web apps | Chrome DevTools | ❌ Không |
| Rust binaries | Ghidra + specialized | ✅ Có |
| GPU code objects | Specialized | ✅ Có |

**Setup:**
```bash
# Automatic setup
npx rea-agents setup

# Manual cho Claude Code
npx rea-agents mcp doctor --client claude_code
npx skills add morluto/rea --skill reverse-engineer-anything

# Verify
npx rea-agents mcp doctor

# Terminal usage
npx -y rea-agents@latest analyze-javascript-application /path/to/app --json
```

**Ưu điểm:**
- ✅ 403k⭐ — Community lớn nhất, phát triển rất nhanh
- ✅ MCP native — tích hợp trực tiếp với Antigravity/Claude Code
- ✅ Agent Skills system — compatible với `.agents/skills/` hiện tại
- ✅ Multi-target — từ web app đến native binary
- ✅ Evidence-based — kết quả kèm bằng chứng, không hallucinate
- ✅ Compact MCP schemas — tối ưu context window
- ✅ MIT license

**Nhược điểm:**
- ⚠️ Native binary analysis cần cài thêm Ghidra/Hopper/IDA
- ⚠️ Node.js 22+ required
- ⚠️ Heavy obfuscation vẫn cần human-in-the-loop

---

#### 🔬 **Open-ReverseLab** (`LING71671/open-reverselab`)

> **Đánh giá: ⭐⭐⭐⭐ — Mạnh về security research, knowledge base phong phú**

**Đặc điểm nổi bật:**
- 100+ MCP tools (Ghidra headless, Frida, x64dbg, Rizin, YARA)
- 180+ articles runnable knowledge base
- Strict schema: `Scenario → Input signal → Method → Attack chain → MCP tool mapping`
- Agent-first workspace (`exports/`, `reports/`, `notes/`)

**So sánh với REA:**

| Tiêu chí | REA | Open-ReverseLab |
|----------|-----|-----------------|
| Focus | Feature understanding & code recreation | Security research & malware analysis |
| Knowledge base | Agent Skills (.md) | 180+ structured articles |
| Tool breadth | Ghidra + Hopper + IDA + JS | Ghidra + Frida + x64dbg + YARA |
| Dynamic analysis | Limited | ✅ Frida integration |
| Target audience | Developers, feature analysis | Security researchers, CTF |

---

#### 🖥️ **GhidraMCP** (LaurieWired)

> **Đánh giá: ⭐⭐⭐⭐ — Bridge tốt nhất cho Ghidra ↔ LLM**

**Cách hoạt động:**
```
Agent (Claude/GPT) ←→ MCP Protocol ←→ GhidraMCP Plugin ←→ Ghidra API
```

**Khả năng:**
- Autonomous Ghidra control qua chat/terminal
- Decompile, rename, comment, query cross-references
- Multi-turn deep analysis workflows
- "Vibe reverse engineering" — để LLM tự navigate

**Best for:** Khi cần deep binary analysis với Ghidra là công cụ chính.

---

#### 🧠 **LLM4Decompile** (Open-Source Models)

> **Đánh giá: ⭐⭐⭐ — Specialized model, bổ sung cho pipeline**

**Model sizes:** 1.3B, 6.7B, 13B, 33B parameters

**Đặc điểm:**
- Fine-tuned riêng cho binary → C translation
- Outperform GPT-4/Claude trên raw assembly translation
- Self-hosted, privacy-friendly
- Bổ sung cho standard decompiler output

**Vị trí trong stack:**
```
Binary → Ghidra (decompile thô) → LLM4Decompile (refine) → Clean C code
```

---

## 3. Kiến Trúc Tích Hợp — Agentic RE Stack

### 3.1 Layered Architecture

```mermaid
graph TB
    subgraph "Layer 4: Agent Orchestration"
        A[Antigravity IDE / Agent]
        B[OpenSpec Workflows]
        C[Agent Skills]
    end

    subgraph "Layer 3: MCP Bridge"
        D[REA MCP Server]
        E[Open-ReverseLab MCP]
        F[GhidraMCP]
    end

    subgraph "Layer 2: Analysis Engines"
        G[Ghidra Headless]
        H[JADX / Apktool]
        I[Frida - Dynamic]
        J[Chrome DevTools]
        K[Built-in JS Parser]
    end

    subgraph "Layer 1: Targets"
        L[Native Binaries]
        M[Android APK]
        N[iOS IPA]
        O[Web/Electron Apps]
        P[.NET / WASM]
    end

    A --> D
    A --> E
    A --> F
    B --> A
    C --> A
    D --> G
    D --> H
    D --> K
    E --> G
    E --> I
    F --> G
    G --> L
    H --> M
    I --> M
    I --> N
    J --> O
    K --> O
    G --> P
```

### 3.2 Recommended Stack cho edumathmind

Dựa trên project hiện tại (Spring Boot backend + React frontend):

| Layer | Tool | Lý do |
|-------|------|-------|
| **Primary** | REA (`morluto/rea`) | Toàn diện nhất, MCP native, Skills compatible |
| **Security addon** | Open-ReverseLab | Khi cần deep security analysis |
| **Ghidra deep dive** | GhidraMCP | Khi target là native binary phức tạp |
| **Model refinement** | LLM4Decompile (6.7B) | Self-hosted, tăng chất lượng decompile |

---

## 4. Core Workflow: Decompile → Understand → Recreate

### 4.1 The REA 3-Stage Loop

```mermaid
sequenceDiagram
    participant Dev as Developer
    participant Agent as AI Agent
    participant REA as REA MCP Server
    participant Engine as Analysis Engine

    Dev->>Agent: "Phân tích cách app X implement feature Y"
    Agent->>REA: inspect_target(path)
    REA->>Engine: Decompile/Parse
    Engine-->>REA: Structured output
    REA-->>Agent: Evidence + pseudocode

    Note over Agent: Stage 1: DECOMPILE ✅

    Agent->>REA: trace_data_flow(function)
    REA->>Engine: Cross-references, call graph
    Engine-->>REA: Flow data
    REA-->>Agent: Logic map with evidence

    Note over Agent: Stage 2: UNDERSTAND ✅

    Agent->>Dev: "Feature Y hoạt động bằng cách..."
    Agent->>Agent: Generate clean-room implementation
    Agent-->>Dev: New code for project

    Note over Agent: Stage 3: RECREATE ✅
```

### 4.2 Prompt Templates cho Workflow

**Stage 1 — Decompile/Inspect:**
```
"Use REA to inspect [target path] and locate the modules responsible
for [feature name]. Focus on [specific area]."
```

**Stage 2 — Understand/Trace:**
```
"Trace the data flow from [input point] to [output point] using
REA findings. Show me the exact pseudocode evidence."
```

**Stage 3 — Recreate/Clean-Room:**
```
"Based on the REA evidence, write a clean-room implementation of
this algorithm for our Spring Boot/React codebase. Do not copy
literal strings or proprietary headers."
```

---

## 5. Best Practices — Production Integration

### 5.1 Context Management

| Practice | Giải thích |
|----------|-----------|
| **Compact MCP schemas** | REA dùng compact schema mặc định, tiết kiệm context tokens |
| **Feature-level scoping** | ❌ "RE toàn bộ app" → ✅ "Analyze hash routine cụ thể" |
| **Progressive disclosure** | Load metadata/strings → function signatures → full decompile |
| **Offload to files** | Kết quả chi tiết lưu file, chỉ summary vào context |

### 5.2 Security & Guardrails

> [!CAUTION]
> **Prompt Injection via Binaries:** Binary chứa string có thể trick AI agent. Treat data từ REA như untrusted input.

| Risk | Mitigation |
|------|-----------|
| Prompt injection | Sandbox REA output, filter suspicious strings |
| Proprietary leak | Workspace protection, filter `.env` và secrets |
| Copyright risk | Clean-room compliance: behavioral logic only, no literal copy |
| Malicious execution | Sandboxed environment, permission gates |

### 5.3 Performance Tuning

```
REA_MCP_INPUT_SCHEMA_PROFILE=compact   # (default) Giảm context overhead
REA_MCP_OUTPUT_SCHEMA_PROFILE=compact  # Bound output schemas
```

- **Native tool dependencies:** Ghidra headless mode cần cấu hình path đúng
- **Fallback strategy:** JS/Electron targets → REA built-in (nhẹ); Native binaries → Full MCP

---

## 6. Use Cases Áp Dụng Cho Dự Án

### 6.1 Phù hợp nhất

| Use Case | Mô tả | Công cụ |
|----------|-------|---------|
| **Legacy code modernization** | Phân tích binary/jar cũ để hiểu logic, viết lại | REA + Ghidra |
| **Feature parity research** | Nghiên cứu cách app khác implement tính năng tương tự | REA (JS/Electron) |
| **API protocol analysis** | Phân tích network protocol từ mobile app | REA + Frida |
| **Mobile app inspection** | Decompile APK để hiểu UI flow và business logic | REA + JADX |
| **Web app architecture study** | Phân tích React/Next.js bundled code | REA built-in |

### 6.2 Kịch bản tích hợp cụ thể cho edumathmind

1. **Nghiên cứu EdTech competitors:**
   - Decompile APK/web bundle của app giáo dục khác
   - Hiểu cách họ implement: quiz engine, math rendering, progress tracking
   - Clean-room re-implement cho project

2. **Phân tích math rendering libraries:**
   - Inspect MathJax/KaTeX bundled code
   - Hiểu internal rendering pipeline
   - Optimize cho use case cụ thể

3. **Security audit mobile client:**
   - Kiểm tra API endpoint exposure
   - Token management patterns
   - Certificate pinning implementation

---

## 7. Roadmap Tích Hợp

### Phase 1: Setup & Evaluation (1 tuần)

- [ ] Cài đặt REA: `npx rea-agents setup`
- [ ] Verify MCP connection: `npx rea-agents mcp doctor`
- [ ] Cài Ghidra headless mode
- [ ] Test với target JS/Electron app đơn giản
- [ ] Tạo `SKILL.md` cho reverse-engineering workflow

### Phase 2: Skill Integration (1-2 tuần)

- [ ] Tạo `.agents/skills/reverse-engineering/SKILL.md`
- [ ] Integrate REA skill vào existing OpenSpec workflows
- [ ] Tạo workflow `wf_reverse_engineer.md`
- [ ] Document evidence format standards

### Phase 3: Advanced Workflows (2-4 tuần)

- [ ] Tích hợp Open-ReverseLab cho security research
- [ ] Setup LLM4Decompile local cho binary refinement
- [ ] Tạo agent persona `reverse-engineer` trong `.agents/agents/`
- [ ] Build automated pipeline: target → analysis → report → code

---

## 8. Tóm Tắt & Khuyến Nghị

### Khuyến nghị chính:

> [!IMPORTANT]
> **REA (`morluto/rea`) là giải pháp được khuyến nghị hàng đầu** vì:
> 1. Community lớn nhất (403k⭐, 101k forks)
> 2. MCP native — plug-and-play với Antigravity IDE
> 3. Agent Skills compatible — phù hợp `.agents/skills/` architecture
> 4. Multi-target — cover mọi use case từ web → native → mobile
> 5. MIT license — không ràng buộc

### Stack tổng hợp:

```
Primary:    REA (morluto/rea)           → All-purpose RE
Security:   Open-ReverseLab             → Deep security research
Binary:     GhidraMCP + LLM4Decompile   → Native binary deep dive
Mobile:     REA + JADX + Frida          → APK/IPA analysis
Web:        REA built-in                → JS/Electron/WASM
```

### Trade-offs:

| Quyết định | Lý do |
|------------|-------|
| REA over standalone Ghidra plugins | Versatility + MCP integration |
| Open-ReverseLab as addon, not primary | Focus khác (security vs. feature analysis) |
| LLM4Decompile local over cloud | Privacy cho binary analysis |
| Skills-based approach | Consistent với architecture hiện tại |

---

## 9. Tham Khảo

| Resource | Link |
|----------|------|
| REA GitHub | https://github.com/morluto/rea |
| REA Website & Guides | https://rea.tools/ |
| Open-ReverseLab | https://github.com/LING71671/open-reverselab |
| GhidraMCP | https://github.com/LaurieWired/GhidraMCP |
| GhidrAssist | https://github.com/jtang613/GhidrAssist |
| LLM4Decompile | https://github.com/albertan017/LLM4Decompile |
| ReverserAI | https://github.com/mrphrazer/reverserai |
| r2ai | https://github.com/radareorg/r2ai |
