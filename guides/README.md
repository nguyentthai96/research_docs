# 🧭 Cẩm Nang & Hướng Dẫn Kỹ Thuật Thực Chiến (Engineering Guides)

> Tổng hợp các hướng dẫn chuyên sâu, cẩm nang kiến trúc hệ thống và quy trình kỹ thuật từ nền tảng đến quy mô hàng triệu người dùng.

---

## 🗺️ Bản Đồ Phân Nhóm Guides

```mermaid
graph TD
    Guides["🧭 Engineering Guides"]
    
    Guides --> Handbook["🎓 Cẩm Nang Senior / Tech Lead<br/>(12 Trụ Cột, Trade-offs, 25 Q&A)"]
    Guides --> Scaling["🚀 Scaling & Systems"]
    Guides --> Realtime["⚡ Realtime & WebRTC"]
    Guides --> AI["🤖 AI & Graph Mining"]
    Guides --> RAG["📚 RAG & Vector DB"]
    Guides --> ORM["🗄️ ORM & Database"]
    Guides --> REA["🏢 Digital Transformation & REA"]
    
    REA --> REAIndex["📂 REA Research Hub<br/>(5 tài liệu, Blog Public)"]
    REAIndex --> Enterprise["Số Hóa Doanh Nghiệp Excel/VBA<br/>(Clean-Room, Multi-platform, RAG)"]
    REAIndex --> REAReport["Nghiên Cứu REA AI<br/>(SOTA Reverse Engineering AI Tools)"]
    REAIndex --> READebate["Deep Analysis & Debate REA<br/>(LeanREA vs Full REA, 12 Criteria)"]
    REAIndex --> AntiREA["Phòng Thủ Chống REA<br/>(6 Layer Defense-in-Depth)"]
    REAIndex --> REAPlaybook["Cẩm Nang Thực Chiến REA<br/>(Prompts & Quy Trình 4 Trường Phái)"]
    
    Scaling --> ScalingGuide["System Scaling & Performance Guide<br/>(10K - 1B Users, Latency, Caching, DB)"]
    Scaling --> MQGuide["Message Queue, Broker & Spring Boot<br/>(AMQP, RabbitMQ, Kafka, ACK/NACK, Tuning)"]
    Scaling --> RustGuide["Rust Zero to Hero Guide<br/>(Memory, Concurrency, Async, Tokio)"]
    
    Realtime --> WebRTC["WebRTC Deep Dive<br/>(Signaling, PeerConnection, Media)"]
    Realtime --> SDP["SDP, ICE, STUN & TURN<br/>(NAT Traversal, Relay Architecture)"]
    Realtime --> CRDT["OT vs CRDT Deep Dive<br/>(Distributed Realtime Collaboration)"]
    
    AI --> AIAgents["AI Agent Frameworks Deep Dive<br/>(LangGraph, CrewAI, AutoGen)"]
    AI --> Neo4j["Social Graph Neo4j GDS Deep Dive<br/>(Graph Analytics & Algorithms)"]
    AI --> Face["Face Analysis Deep Dive<br/>(Facial Recognition & Vector Matching)"]
    AI --> Social["Social Network & Profile Analysis<br/>(Workflows & Ecosystem Integration)"]
    
    RAG --> RAGGuide["RAG Database Selection Guide<br/>(Vector DBs, Indexing, Hybrid Search)"]
    RAG --> RAGImpl["RAG Database Implementation Guide<br/>(Chunking, Embedding, Reranking)"]
    RAG --> RAGEval["RAG & KAG Evaluation Guide<br/>(Faithfulness, Context Precision)"]
    
    ORM --> ORMCompare["ORM Comparison Analysis<br/>(6 ORM, Prisma vs Drizzle, Scoring)"]
    ORM --> ORMVerdict["Drizzle vs Prisma Verdict<br/>(4 tiêu chí, Decision Matrix)"]

    classDef default fill:#1e1e2e,stroke:#3b4252,stroke-width:1px,color:#eceff4;
    classDef highlight fill:#2e3440,stroke:#88c0d0,stroke-width:2px,color:#88c0d0;
    class Handbook,ScalingGuide,MQGuide,RustGuide,WebRTC,AIAgents,RAGGuide,ORMCompare highlight;
```

---

## 0. 🎓 Cẩm Nang Ôn Tập Tổng Hợp (Senior / Technical Lead)

| Tài Liệu | Trọng Tâm Kiến Trúc | Cấp Độ | Liên Kết |
|---|---|:---:|:---:|
| **Cẩm Nang Ôn Tập Software Engineer → Senior → Technical Lead** | Tổng hợp toàn diện 12 trụ cột: CS/Concurrency & Runtime, OOP/SOLID/GoF, DB/MVCC/ORM, Redis Caching, Kafka/RabbitMQ/Outbox, Distributed Systems 1M+ TPS, Networking/API, Security Defense-in-Depth, K8s/SRE/Observability, Testing/Frontend/Realtime/AI-RAG, Leadership (ADR/RFC/Tech Debt) & 25 Q&A thực chiến. | `Senior / Lead` | [Đọc ngay →](./software-engineer-senior-tech-lead-handbook) |

---

## 1. 🚀 System Engineering & Scaling

Các tài liệu nghiên cứu và cẩm nang thực chiến về hiệu năng, đo lường độ trễ và mở rộng hệ thống:

| Tài Liệu | Trọng Tâm Kiến Trúc | Cấp Độ | Liên Kết |
|---|---|:---:|:---:|
| **System Scaling & Performance Guide** | Phân tích TPS/QPS/RPS/IOPS, phân vị Latency P50-P99.9, kiến trúc qua các mốc 10K → 500K → 1M → 10M → 1B Users, Caching & DB Sharding. | `Nâng Cao` | [Đọc ngay →](./system-scaling-performance-guide) |
| **Message Queue, Broker, RabbitMQ, Kafka & Spring Boot** | Phân biệt Queue vs Broker, AMQP vs RabbitMQ vs Kafka, ACK/NACK & 4 cơ chế thay thế, lộ trình 6 bước tự build Broker, cấu hình hay sai/bảo mật/hiệu năng Spring Boot & câu hỏi phỏng vấn Tech Lead. | `Senior / Lead` | [Đọc ngay →](./message-queue-broker-architecture-guide) |
| **Rust Zero to Hero Guide** | Lập trình hệ thống hiệu năng cao, Ownership/Borrowing, Concurrency không data-race, Async runtime Tokio. | `Từ Đầu → Pro` | [Đọc ngay →](./rust_zero_to_hero_guide) |

---

## 2. ⚡ Realtime Architecture & WebRTC

Hạ tầng truyền thông âm thanh/hình ảnh thời gian thực, vượt tường lửa mạng và đồng bộ trạng thái phân tán:

| Tài Liệu | Trọng Tâm Kiến Trúc | Cấp Độ | Liên Kết |
|---|---|:---:|:---:|
| **WebRTC Deep Dive** | Kiến trúc WebRTC, Signaling flow, PeerConnection API, MediaStream, DataChannel. | `Chuyên Sâu` | [Đọc ngay →](./realtime/webrtc_deep_dive) |
| **SDP, ICE, STUN & TURN Architecture** | Giao thức truyền thông Session Description Protocol, ICE Candidate gathering, cơ chế NAT Traversal và TURN relay. | `Chuyên Sâu` | [Đọc ngay →](./realtime/sdp_ice_stun_turn_architectures) |
| **OT vs CRDT Deep Dive** | Thuật toán giải quyết xung đột trong văn bản cộng tác thời gian thực: Operational Transformation vs Conflict-free Replicated Data Types. | `Nâng Cao` | [Đọc ngay →](./realtime/ot_crdt_deep_dive) |
| **Realtime RAG Database Guide** | Tích hợp cơ sở dữ liệu Vector phục vụ truy xuất thông tin ngữ nghĩa thời gian thực. | `Thực Chiến` | [Đọc ngay →](./realtime/rag_database_guide) |

---

## 3. 🤖 AI Research, Graph Mining & Profile Analysis

Nghiên cứu các framework Multi-Agent, phân tích mạng đồ thị xã hội và nhận diện thực thể:

| Tài Liệu | Trọng Tâm Kiến Trúc | Cấp Độ | Liên Kết |
|---|---|:---:|:---:|
| **AI Agent Frameworks Deep Dive** | So sánh chi tiết LangGraph, CrewAI, AutoGen; cơ chế Memory, Tool Calling, Multi-Agent Orchestration. | `Chuyên Sâu` | [Đọc ngay →](./ai-research/ai_agent_frameworks_deep_dive) |
| **Social Graph Neo4j GDS Deep Dive** | Ứng dụng Neo4j Graph Data Science trong phân tích đồ thị: Centrality, Community Detection, Node Embedding. | `Nâng Cao` | [Đọc ngay →](./ai-research/social_graph_neo4j_gds_deep_dive) |
| **Face Analysis Deep Dive** | Pipeline nhận diện khuôn mặt, trích xuất đặc trưng vector và đối sánh embedding. | `Thực Chiến` | [Đọc ngay →](./ai-research/face_analysis_deep_dive) |
| **Ecosystem Integration Profile Analysis** | Tích hợp hệ sinh thái phân tích dữ liệu đa nguồn và định danh người dùng. | `Thực Chiến` | [Đọc ngay →](./ai-research/ecosystem_integration_profile_analysis) |
| **Facebook Friends Analysis Workflow** | Quy trình thu thập, tiền xử lý và trực quan hóa mạng lưới liên kết bạn bè mạng xã hội. | `Thực Chiến` | [Đọc ngay →](./facebook_friends_analysis_workflow) |
| **Fake Account Detection Literature** | Tổng quan tài liệu nghiên cứu học thuật về nhận diện bot và tài khoản mạng xã hội giả mạo. | `Nghiên Cứu` | [Đọc ngay →](./sota_literature_review_fake_account_detection) |

---

## 4. 📚 Database & RAG Systems

Quy trình thiết kế, triển khai và đánh giá độ chính xác của hệ thống RAG (Retrieval-Augmented Generation):

| Tài Liệu | Trọng Tâm Kiến Trúc | Cấp Độ | Liên Kết |
|---|---|:---:|:---:|
| **RAG Database Selection Guide** | Tiêu chí lựa chọn Vector Database (Pinecone, Qdrant, Milvus, pgvector, Weaviate), Hybrid Search, Indexing HNSW/IVF. | `Toàn Diện` | [Đọc ngay →](./rag_database_guide) |
| **RAG Database Implementation Guide** | Hướng dẫn xây dựng pipeline RAG hoàn chỉnh: Chunking, Embedding, Semantic Cache, Reranking. | `Thực Chiến` | [Đọc ngay →](./rag_database_implementation_guide) |
| **RAG & KAG Evaluation Guide** | Khung đánh giá chất lượng RAG/KAG: Faithfulness, Answer Relevance, Context Precision, Ragas framework. | `Nâng Cao` | [Đọc ngay →](./rag_kag_evaluation_guide) |

---

## 5. 🗄️ ORM & Database Engineering

Phân tích, so sánh và đánh giá các ORM/Query Builder trong hệ sinh thái Node.js/TypeScript kết nối PostgreSQL/MySQL:

| Tài Liệu | Trọng Tâm Kiến Trúc | Cấp Độ | Liên Kết |
|---|---|:---:|:---:|
| **ORM Comparison Analysis (Merged Final)** | So sánh toàn diện 6 ORM (Prisma, Drizzle, Kysely, Knex, TypeORM, MikroORM), Decision Matrix trọng số 150 điểm, code examples thực tế EduMathMind, schema migration guide. | `Toàn Diện` | [Đọc ngay →](./orm_comparison_analysis) |
| **Drizzle vs Prisma — Verdict & Deep Debate** | Phân tích sâu 4 tiêu chí trọng tâm (Performance, Complex Query, Stored Procedure, Dễ phát triển), 12-round head-to-head, weighted scoring, khuyến nghị cuối cùng. | `Chuyên Sâu` | [Đọc ngay →](./orm_drizzle_vs_prisma_verdict) |

---

## 6. 🏢 Chuyển Đổi Số Doanh Nghiệp & Reverse Engineering AI (REA)

> 📂 **Đã tổ chức thành bộ tài liệu chuyên đề riêng** — [Xem REA Research Hub →](./rea-research/README.md)

Chiến lược hiện đại hóa hệ thống legacy (Excel/VBA, p-code, DLL, ODBC) sang kiến trúc phần mềm đa nền tảng hiện đại, nghiên cứu công nghệ Reverse Engineering AI, và phòng thủ chống REA:

| Tài Liệu | Trọng Tâm Kiến Trúc | Cấp Độ | Liên Kết |
|---|---|:---:|:---:|
| **📂 REA Research Hub (Index)** | Tổng mục lục 5 tài liệu REA, lộ trình đọc khuyến nghị, key takeaways, blog kinh nghiệm public. | `Tổng Quan` | [Đọc ngay →](./rea-research/README.md) |
| **Số Hóa Doanh Nghiệp: Từ Excel/VBA Sang Đa Nền Tảng** | Bóc tách logic VBA/UserForm, xử lý rào cản nhị phân/mật khẩu bằng REA, Clean-Room Architecture (Web, Mobile, Desktop), số hóa hợp đồng & pháp lý bằng RAG, lộ trình chuyển đổi zero-risk. | `Chiến Lược` | [Đọc ngay →](./rea-research/enterprise_excel_vba_digital_transformation_roadmap) |
| **Nghiên Cứu Reverse Engineering AI (REA)** | Nghiên cứu SOTA các giải pháp REA (morluto/rea, Open-ReverseLab, GhidraMCP, LLM4Decompile), so sánh 12 tiêu chí, tích hợp agentic loop. | `Chuyên Sâu` | [Đọc ngay →](./rea-research/rea_research_report) |
| **Deep Analysis & Debate: REA cho Antigravity IDE** | Phân tích chi tiết 207 MCP tools I/O format, so sánh REA Full vs LeanREA vs Behavioral RE, 4 vòng debate và khuyến nghị kiến trúc Subagent cách ly. | `Chuyên Sâu` | [Đọc ngay →](./rea-research/rea_deep_analysis_debate) |
| **Cẩm Nang Thực Chiến REA: Hướng Dẫn & Prompts Mẫu** | Hướng dẫn vận hành chi tiết, thư viện prompt mẫu chuẩn hóa và kịch bản thực tế cho 4 trường phái: LeanREA, REA Full, Open-ReverseLab và Behavioral RE. | `Thực Chiến` | [Đọc ngay →](./rea-research/rea_practical_implementation_playbook) |
| **🛡️ Phòng Thủ Chống REA — 6 Layer Defense** | Mô hình Defense-in-Depth 6 lớp: API Hardening, Client-Side Protection, Anti-Bot, Runtime Hardening, Crypto Defense, Monitoring. Code mẫu NestJS/Express/Docker. | `Thực Chiến` | [Đọc ngay →](./rea-research/anti-rea-defense-guide) |
