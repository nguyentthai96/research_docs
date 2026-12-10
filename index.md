---
layout: home

hero:
  name: "Research Docs"
  text: "Tài Liệu Nghiên Cứu Kỹ Thuật Chuyên Sâu"
  tagline: "Kiến trúc hệ thống quy mô lớn, Design Patterns, SOLID/OOP, Realtime & AI Research."
  actions:
    - theme: brand
      text: 🗺️ Khám Phá Bản Đồ Tri Thức
      link: "#ban-do-tri-thuc"
    - theme: alt
      text: 🎓 Cẩm Nang Senior / Tech Lead
      link: /guides/software-engineer-senior-tech-lead-handbook
    - theme: alt
      text: 🚀 Bắt Đầu Đọc Tài Liệu
      link: /guides/system-scaling-performance-guide
    - theme: alt
      text: 🏗️ 23 Design Patterns
      link: /design-patterns/
    - theme: alt
      text: ⭐ GitHub Repository
      link: https://github.com/nguyentthai96/research_docs

features:
  - icon: 🎓
    title: Cẩm Nang Senior / Tech Lead
    details: Tổng hợp toàn diện 12 trụ cột ôn tập Software Engineer → Senior → Technical Lead, Trade-offs, bẫy production, 25 Q&A thực chiến và Cheat Sheet 60 giây.
    link: /guides/software-engineer-senior-tech-lead-handbook
  - icon: 🚀
    title: System Scaling & Performance
    details: Các chỉ số TPS/QPS/RPS/IOPS, phân vị Latency P50-P99.9, kiến trúc qua các mốc 10K đến 1B users và chiến lược caching/sharding thực chiến.
    link: /guides/system-scaling-performance-guide
  - icon: 🏛️
    title: Distributed Systems & Papers
    details: Kiến trúc Microservices 1M TPS, ZooKeeper 1B TPS, Alibaba Nacos, Apache Kafka và so sánh Temporal Saga với Spring Ecosystem.
    link: /papers/
  - icon: ⚡
    title: Realtime, WebRTC & Collaboration
    details: Nghiên cứu chuyên sâu WebRTC, SDP/ICE/TURN relay, thuật toán cộng tác phân tán OT vs CRDT và cơ sở dữ liệu Vector thời gian thực.
    link: /guides/realtime/webrtc_deep_dive
  - icon: 🤖
    title: AI Research & Graph Mining
    details: Frameworks AI Agent (LangGraph, CrewAI, AutoGen), Neo4j GDS, GNN SOTA và các công trình khoa học phát hiện tài khoản giả mạo.
    link: /guides/ai-research/ai_agent_frameworks_deep_dive
  - icon: 🧩
    title: 23 Gang of Four Design Patterns
    details: Hệ thống hóa Creational, Structural, Behavioral patterns bằng sơ đồ Mermaid, mã nguồn mẫu thực tế và ma trận so sánh chi tiết.
    link: /design-patterns/
  - icon: 📐
    title: SOLID & OOP Principles
    details: Phân tích sâu 5 nguyên lý SOLID và 4 trụ cột OOP, các mối quan hệ giữa các đối tượng và cẩm nang refactoring chống anti-patterns.
    link: /solid-principles/
  - icon: 🔴
    title: Redis Deep Dive
    details: Nghiên cứu toàn diện Redis từ cơ bản đến chuyên sâu — kiến trúc single-threaded, 10+ cấu trúc dữ liệu, persistence, Sentinel/Cluster HA, caching patterns, và production checklist.
    link: /guides/redis_deep_dive
  - icon: 🗄️
    title: ORM & Database Engineering
    details: So sánh toàn diện 6 ORM (Prisma, Drizzle, Kysely, Knex, TypeORM, MikroORM) cho Node.js/TypeScript + PostgreSQL. Decision Matrix trọng số, code examples thực tế và khuyến nghị cuối cùng.
    link: /guides/orm_comparison_analysis
  - icon: ☀️
    title: Năng Lượng Mặt Trời (Solar Energy)
    details: Nghiên cứu thiết kế hệ thống điện mặt trời mái nhà, tính toán phụ tải, so sánh Inverter/Pin lưu trữ và phân tích hoàn vốn Anker SOLIX X1.
    link: /solar-energy/
  - icon: 🎯
    title: SOTA Research Skills
    details: Phương pháp luận nghiên cứu tài liệu học thuật đỉnh cao, tra cứu nguồn mở rộng và tổng hợp tri thức chuẩn quốc tế.
    link: /research_skills_sota
---

<div id="ban-do-tri-thuc"></div>

## 🗺️ Bản Đồ Cấu Trúc Toàn Bộ Tài Liệu (Knowledge Map)

Hệ thống tài liệu nghiên cứu được tổ chức logic theo **3 tầng kiến trúc tri thức**: từ **Nguyên Lý Nền Tảng (Core Foundations)**, tiến lên **Kỹ Nghệ & Kiến Trúc Phân Tán (High-Scale Systems)**, và mở rộng sang **Công Nghệ Mũi Nhọn & Ứng Dụng Thực Tiễn (Cutting-Edge & Applied Tech)**.

```mermaid
graph TD
    subgraph T1["🧱 TẦNG 1: NGUYÊN LÝ NỀN TẢNG (FOUNDATIONS)"]
        OOP["🧱 OOP Principles<br/>(4 Trụ cột, Quan hệ đối tượng, Refactoring)"]
        SOLID["📐 SOLID Principles<br/>(SRP, OCP, LSP, ISP, DIP)"]
        GoF["🧩 23 GoF Design Patterns<br/>(Creational, Structural, Behavioral)"]
        OOP --> SOLID --> GoF
    end

    subgraph T2["🚀 TẦNG 2: KIẾN TRÚC & PHÂN TÁN (SYSTEM ENGINEERING)"]
        Scaling["🚀 System Scaling & Latency<br/>(10K - 1B Users, P50-P99.9, Caching, Sharding)"]
        Rust["🦀 Rust Systems Programming<br/>(Ownership, Async Tokio, Zero-cost)"]
        Micro["🏛️ Microservices 1M TPS<br/>(Multi-domain, High Concurrency)"]
        MQ["📬 Messaging & Coordination<br/>(Apache Kafka, ZooKeeper 1B TPS, Nacos)"]
        Saga["⏳ Distributed Transactions<br/>(Temporal Saga vs Spring Orchestration)"]
        
        GoF --> Scaling
        GoF --> Micro
        Scaling --> Micro
        Micro --> MQ --> Saga
    end

    subgraph T3["⚡ TẦNG 3: CÔNG NGHỆ MŨI NHỌN & ỨNG DỤNG (APPLIED TECH)"]
        Realtime["⚡ Realtime & WebRTC<br/>(SDP, ICE, STUN/TURN, OT vs CRDT)"]
        AI["🤖 AI Agents & RAG<br/>(LangGraph, CrewAI, Vector DB, KAG)"]
        Graph["🕸️ Graph Mining & Bot Detection<br/>(Neo4j GDS, GNN, SybilGAT, Twibot-22)"]
        Solar["☀️ Solar Energy Engineering<br/>(PV Design, Battery Storage, Anker SOLIX)"]
        ORM["🗄️ ORM & Database Engineering<br/>(Prisma vs Drizzle, 6 ORM Comparison)"]
        
        Saga --> Realtime
        Micro --> AI
        MQ --> Graph
        Scaling --> ORM
    end

    classDef t1 fill:#2e3440,stroke:#81a1c1,stroke-width:1px,color:#eceff4;
    classDef t2 fill:#2e3440,stroke:#a3be8c,stroke-width:1px,color:#eceff4;
    classDef t3 fill:#2e3440,stroke:#ebcb8b,stroke-width:1px,color:#eceff4;
    class OOP,SOLID,GoF t1;
    class Scaling,Rust,Micro,MQ,Saga t2;
    class Realtime,AI,Graph,Solar,ORM t3;
```

---

## 🧭 Lộ Trình Đọc Gợi Ý (Curated Learning Paths)

Tùy theo mục tiêu nghiên cứu và vai trò kỹ thuật, bạn có thể tham khảo một trong 5 lộ trình sau:

::: tabs
== 🎓 Lộ Trình Ôn Tập Senior / Tech Lead
Dành cho kỹ sư ôn tập toàn diện kiến trúc, vận hành production và phỏng vấn cấp độ Senior / Technical Lead:
1. **Cẩm nang tổng hợp 12 trụ cột:** [Cẩm Nang Ôn Tập Senior / Tech Lead](/guides/software-engineer-senior-tech-lead-handbook) (CS/Concurrency, OOP/SOLID/GoF, DB/ORM, Redis, Messaging, Distributed Systems, Security, K8s/SRE, Leadership & 25 Q&A)
2. **Nền tảng thiết kế:** [OOP Principles](/oop-principles/) → [SOLID Principles](/solid-principles/) → [23 GoF Design Patterns](/design-patterns/)
3. **Scaling, Cache & Messaging:** [System Scaling & Performance](/guides/system-scaling-performance-guide) → [Redis Deep Dive](/guides/redis_deep_dive) → [Message Queue, Broker & Spring Boot](/guides/message-queue-broker-architecture-guide)
4. **Kiến trúc phân tán & Saga:** [Microservices 1M TPS](/papers/ARCHITECTURE_microservice_1M_TPS_multi_domain) → [Spring Cloud, K8s, Istio & Temporal](/papers/ANALYSIS_spring_cloud_k8s_istio_temporal_ecosystem) → [Temporal Saga vs Spring](/papers/RESEARCH_temporal_saga_vs_spring_ecosystem)
== 🚀 Lộ Trình 1: Backend & Distributed Systems Architect
Dành cho kỹ sư backend muốn làm chủ kiến trúc chịu tải cao và hệ thống phân tán:
1. **Nền tảng hướng đối tượng:** [OOP Principles](/oop-principles/) → [SOLID Principles](/solid-principles/) → [23 GoF Design Patterns](/design-patterns/)
2. **Kỹ nghệ Scaling:** [System Scaling & Performance Guide](/guides/system-scaling-performance-guide) (nắm vững Latency P50-P99.9, RPS, Caching, DB Sharding)
3. **Lập trình hệ thống:** [Rust Zero to Hero Guide](/guides/rust_zero_to_hero_guide)
4. **Kiến trúc quy mô siêu lớn:** [Microservices 1M TPS Multi-Domain](/papers/ARCHITECTURE_microservice_1M_TPS_multi_domain)
5. **Messaging & Đồng thuận phân tán:** [Message Queue, Broker, RabbitMQ, Kafka & Spring Boot](/guides/message-queue-broker-architecture-guide) → [Apache Kafka Zero to Advanced](/papers/RESEARCH_kafka_zero_to_advanced) → [ZooKeeper 1B TPS](/papers/ANALYSIS_zookeeper_spring_ecosystem_1B_TPS) → [Nacos Deep Dive](/papers/RESEARCH_nacos_deep_dive)
6. **Điều phối giao dịch:** [Temporal Saga vs Spring Ecosystem](/papers/RESEARCH_temporal_saga_vs_spring_ecosystem)
== ⚡ Lộ Trình 2: Realtime Streaming & Collaboration Engineer
Dành cho kỹ sư phát triển hạ tầng thoại, video, streaming và soạn thảo cộng tác thời gian thực:
1. **Giao thức WebRTC:** [WebRTC Deep Dive](/guides/realtime/webrtc_deep_dive) (Signaling, PeerConnection, MediaStream, DataChannel)
2. **Vượt tường lửa mạng:** [SDP, ICE, STUN & TURN Architectures](/guides/realtime/sdp_ice_stun_turn_architectures) (NAT Traversal & Relay servers)
3. **Đồng bộ hóa cộng tác phân tán:** [OT vs CRDT Deep Dive](/guides/realtime/ot_crdt_deep_dive) (Operational Transformation vs CRDT)
4. **Hạ tầng Vector thời gian thực:** [Realtime RAG Database Guide](/guides/realtime/rag_database_guide)
== 🤖 Lộ Trình 3: AI Researcher & Graph Data Scientist
Dành cho chuyên gia trí tuệ nhân tạo, đồ thị mạng xã hội và nghiên cứu học thuật:
1. **Vector Database & RAG:** [RAG Database Selection](/guides/rag_database_guide) → [RAG Implementation Guide](/guides/rag_database_implementation_guide) → [RAG/KAG Evaluation Guide](/guides/rag_kag_evaluation_guide)
2. **Hệ thống AI Agent:** [AI Agent Frameworks Deep Dive](/guides/ai-research/ai_agent_frameworks_deep_dive) (LangGraph, CrewAI, AutoGen)
3. **Phân tích đồ thị:** [Social Graph Neo4j GDS Deep Dive](/guides/ai-research/social_graph_neo4j_gds_deep_dive) → [Facebook Friends Analysis](/guides/facebook_friends_analysis_workflow)
4. **Nghiên cứu học thuật đỉnh cao:** [Fake Account Detection SOTA Synthesis](/papers/SYNTHESIS_fake_account_detection_sota) → [Twibot-22 Benchmark](/papers/02_twibot22_benchmark) → [SybilGAT 2024](/papers/03_sybilgat_2024) → [GNN Comprehensive Survey](/papers/07_gnn_comprehensive_survey) → [LLM Social Bot 2025](/papers/08_llm_social_bot_2025)
== ☀️ Lộ Trình 4: Kỹ Sư Năng Lượng Tái Tạo (Solar Energy)
Dành cho kỹ sư thiết kế và nhà đầu tư hệ thống điện mặt trời mái nhà có lưu trữ:
1. **Tổng quan nghiên cứu:** [Tổng Quan Hệ Thống Năng Lượng Mặt Trời](/solar-energy/) & [Toàn Cảnh Nghiên Cứu](/solar-energy/solar-energy-system-research)
2. **Khảo sát & Phụ tải:** [Phân Tích Nhu Cầu Tiêu Thụ Điện](/solar-energy/01-phan-tich-nhu-cau)
3. **Tính toán thiết kế:** [Thiết Kế Cấu Hình Hệ Thống PV](/solar-energy/02-thiet-ke-he-thong)
4. **Đánh giá thiết bị:** [So Sánh Thiết Bị & Pin Lưu Trữ](/solar-energy/03-so-sanh-thiet-bi)
5. **Kinh tế & Hoàn vốn:** [Tính Toán Hoàn Vốn Đầu Tư (NPV/IRR)](/solar-energy/04-tinh-toan-hoan-von)
6. **Pháp lý & Vận hành:** [Quy Định Pháp Lý Đấu Nối](/solar-energy/05-quy-dinh-phap-ly) → [Lộ Trình Vận Hành & O&M](/solar-energy/06-lo-trinh-van-hanh)
7. **Giải pháp thực tế:** [Phân Tích Chuyên Sâu Anker SOLIX X1](/solar-energy/08-anker-solix) → [Tổng Kết & Đề Xuất](/solar-energy/07-tong-ket)
:::

---

## 📚 Bản Đồ Chỉ Mục Chi Tiết Theo Nội Dung (Full Topic Directory)

### 0. 🎓 Cẩm Nang Ôn Tập Tổng Hợp (Senior / Technical Lead)

| Bài Viết | Trọng Tâm Nghiên Cứu | Phân Loại |
|---|---|:---:|
| [🎓 Cẩm Nang Ôn Tập Software Engineer → Senior → Technical Lead](/guides/software-engineer-senior-tech-lead-handbook) | Tổng hợp toàn diện 12 trụ cột: CS/Concurrency & Runtime, OOP/SOLID/GoF, DB/MVCC/ORM, Redis Caching, Kafka/RabbitMQ/Outbox, Distributed Systems 1M+ TPS, Networking/API, Security Defense-in-Depth, K8s/SRE/Observability, Testing/Frontend/Realtime/AI-RAG, Leadership (ADR/RFC/Tech Debt) & 25 Q&A thực chiến (tích hợp đọc TTS trên web). | `Master Guide` |

---

### 1. 🚀 System Engineering & Scaling

| Bài Viết | Trọng Tâm Nghiên Cứu | Phân Loại |
|---|---|:---:|
| [🚀 System Scaling & Performance Guide](/guides/system-scaling-performance-guide) | Khái niệm TPS/QPS/RPS/IOPS, phân vị Latency P50-P99.9, kiến trúc qua các mốc 10K → 500K → 1M → 10M → 1B Users, Caching, DB Sharding, Connection Pooling, Load Testing k6. | `Guide` |
| [🦀 Rust Zero to Hero Guide](/guides/rust_zero_to_hero_guide) | Cẩm nang Rust toàn diện: Ownership, Borrowing, Concurrency an toàn, Zero-cost Abstractions, Async Runtime Tokio. | `Guide` |
| [🔴 Redis Deep Dive](/guides/redis_deep_dive) | Kiến trúc single-threaded, 10+ cấu trúc dữ liệu, persistence (RDB/AOF), Sentinel/Cluster HA, caching patterns, Streams, production checklist. | `Deep Dive` |
| [🔴 Redis Streams Deep Dive](/guides/redis_streams_deep_dive) | Nghiên cứu chuyên sâu Redis Streams: Consumer Groups, cơ chế XADD/XREAD, so sánh với Kafka/RabbitMQ. | `Deep Dive` |

👉 *Xem toàn bộ chuyên mục tại: [🧭 Engineering Guides Hub](/guides/)*

---

### 2. 🏛️ Hệ Thống Phân Tán & Message Queue (Distributed Systems)

| Bài Viết | Trọng Tâm Nghiên Cứu | Phân Loại |
|---|---|:---:|
| [🏛️ Microservices 1M TPS Multi-Domain](/papers/ARCHITECTURE_microservice_1M_TPS_multi_domain) | Kiến trúc tổng thể hệ thống microservices đa domain chịu tải 1,000,000 TPS: Partitioning, Caching hierarchy, Async execution. | `Architecture` |
| [☁️ Spring Cloud, K8s, Istio & Temporal Ecosystem](/papers/ANALYSIS_spring_cloud_k8s_istio_temporal_ecosystem) | Bức tranh tích hợp toàn diện: Container Orchestration (K8s), Service Mesh (Istio), Spring Cloud microservices và Workflow Engine (Temporal). | `Analysis` |
| [🦁 ZooKeeper Ecosystem 1B TPS](/papers/ANALYSIS_zookeeper_spring_ecosystem_1B_TPS) | Kiến trúc cụm ZooKeeper chịu tải 1 tỷ truy vấn/ngày kết hợp hệ sinh thái Spring Boot: Quorum sizing, Cache sync, Read replicas. | `Analysis` |
| [📬 Apache Kafka Zero to Advanced](/papers/RESEARCH_kafka_zero_to_advanced) | Cẩm nang Kafka chuyên sâu: Broker architecture, Partition log, Consumer group rebalance, Exactly-once semantics, Production tuning. | `Deep Research` |
| [📨 Message Queue, Broker, AMQP, RabbitMQ, Kafka & Spring Boot](/guides/message-queue-broker-architecture-guide) | Phân biệt Queue vs Broker, AMQP vs RabbitMQ vs Kafka, ACK/NACK & 4 cơ chế thay thế, lộ trình 6 bước tự build Broker, cấu hình hay sai/bảo mật/hiệu năng Spring Boot & câu hỏi phỏng vấn Senior. | `Guide` |
| [🔬 Nghiên Cứu Apache ZooKeeper](/papers/RESEARCH_apache_zookeeper) | Thuật toán đồng thuận Zab, cấu trúc dữ liệu znode, Watcher notification, cơ chế bầu chọn Leader và giải pháp chống Split-brain. | `Deep Research` |
| [📘 Hướng Dẫn ZooKeeper + Spring Boot](/papers/GUIDE_zookeeper_spring_boot) | Thực hành kết nối ZooKeeper qua Apache Curator, cấu hình Distributed Lock, Leader Election và đăng ký dịch vụ trong Spring Boot. | `Guide` |
| [🌐 Alibaba Nacos Deep Dive](/papers/RESEARCH_nacos_deep_dive) | Phân tích sâu Alibaba Nacos: Cơ chế Service Discovery (Raft/Distro protocol), Dynamic Config Management và so sánh với Eureka/Consul. | `Deep Research` |
| [⏳ Temporal Saga vs Spring Ecosystem](/papers/RESEARCH_temporal_saga_vs_spring_ecosystem) | So sánh chi tiết kiến trúc điều phối giao dịch phân tán: Workflow-driven Saga (Temporal) đối đầu Choreography/Orchestration truyền thống trong Spring. | `Deep Research` |

👉 *Xem toàn bộ chuyên mục tại: [🏛️ Distributed Systems & Papers Hub](/papers/)*

---

### 3. ⚡ Realtime Architecture & WebRTC

| Bài Viết | Trọng Tâm Nghiên Cứu | Phân Loại |
|---|---|:---:|
| [⚡ WebRTC Deep Dive](/guides/realtime/webrtc_deep_dive) | Kiến trúc hạ tầng WebRTC: Signaling protocol, PeerConnection state machine, MediaStream audio/video codecs, DataChannel SCTP. | `Deep Dive` |
| [🌐 SDP, ICE, STUN & TURN Architectures](/guides/realtime/sdp_ice_stun_turn_architectures) | Cơ chế NAT Traversal: Session Description Protocol offer/answer, ICE candidate gathering, STUN binding và TURN relay fallback. | `Deep Dive` |
| [🔄 OT vs CRDT Deep Dive](/guides/realtime/ot_crdt_deep_dive) | So sánh giải thuật đồng bộ dữ liệu thời gian thực: Operational Transformation (Google Docs) vs Conflict-free Replicated Data Types (Figma, Automerge, Yjs). | `Deep Dive` |
| [📊 Realtime RAG Database Guide](/guides/realtime/rag_database_guide) | Tích hợp cơ sở dữ liệu Vector để truy xuất ngữ nghĩa và làm giàu ngữ cảnh thời gian thực. | `Guide` |

---

### 4. 🤖 AI Research, RAG & Vector Systems

| Bài Viết | Trọng Tâm Nghiên Cứu | Phân Loại |
|---|---|:---:|
| [🤖 AI Agent Frameworks Deep Dive](/guides/ai-research/ai_agent_frameworks_deep_dive) | So sánh kiến trúc các framework hàng đầu: LangGraph, CrewAI, AutoGen. Cơ chế State Management, Human-in-the-loop, Tool Execution. | `Deep Dive` |
| [📚 RAG Database Guide](/guides/rag_database_guide) | Tiêu chí chọn Vector Database: Pinecone, Qdrant, Milvus, pgvector, Weaviate. Indexing HNSW/IVF, Hybrid Search (Dense + Sparse). | `Guide` |
| [🛠️ RAG Database Implementation Guide](/guides/rag_database_implementation_guide) | Hướng dẫn xây dựng pipeline RAG hoàn chỉnh: Chunking strategies, Embedding models, Semantic Caching, Cross-Encoder Reranking. | `Guide` |
| [📈 RAG & KAG Evaluation Guide](/guides/rag_kag_evaluation_guide) | Phương pháp luận đánh giá hệ thống RAG & Knowledge-Augmented Generation: Faithfulness, Answer Relevance, Context Precision, Ragas. | `Guide` |
| [🕸️ Social Graph Neo4j GDS Deep Dive](/guides/ai-research/social_graph_neo4j_gds_deep_dive) | Khai phá dữ liệu mạng xã hội với Neo4j Graph Data Science: PageRank, Betweenness, Louvain Community Detection, FastRP Embedding. | `Deep Dive` |
| [👤 Face Analysis Deep Dive](/guides/ai-research/face_analysis_deep_dive) | Pipeline xử lý và nhận diện khuôn mặt: Face Detection, Alignment, Feature Extraction, Vector Similarity Search. | `Deep Dive` |
| [🔗 Ecosystem Integration Profile Analysis](/guides/ai-research/ecosystem_integration_profile_analysis) | Tích hợp dữ liệu hồ sơ người dùng đa nguồn và phân tích hành vi trong hệ sinh thái số. | `Deep Dive` |
| [👥 Facebook Friends Analysis Workflow](/guides/facebook_friends_analysis_workflow) | Quy trình thu thập, làm sạch và trực quan hóa mạng lưới liên kết xã hội cá nhân. | `Workflow` |
| [🕵️ Fake Account Detection Literature Review](/guides/sota_literature_review_fake_account_detection) | Tổng hợp tài liệu nghiên cứu học thuật nền tảng về phát hiện bot và tài khoản mạng xã hội giả mạo. | `Review` |

---

### 5. 📜 Nghiên Cứu Học Thuật & Bot Detection (Academic Papers)

| Bài Viết | Trọng Tâm Nghiên Cứu | Năm / Chuẩn |
|---|---|:---:|
| [📊 Fake Account Detection SOTA Synthesis](/papers/SYNTHESIS_fake_account_detection_sota) | Tổng hợp toàn diện các phương pháp tiên tiến nhất (State-of-the-Art) phát hiện tài khoản giả mạo trên mạng xã hội. | `SOTA Survey` |
| [🤖 Twibot-22 Benchmark](/papers/02_twibot22_benchmark) | Phân tích tập dữ liệu đồ thị mạng xã hội Twibot-22: 1M người dùng, 170M quan hệ, đánh giá các mô hình SOTA bot detection. | `Benchmark` |
| [🛡️ SybilGAT (2024)](/papers/03_sybilgat_2024) | Mạng nơ-ron đồ thị Graph Attention Network kết hợp đa quan hệ để phát hiện tấn công Sybil quy mô lớn. | `Paper 2024` |
| [🔍 Graph Clustering Survey](/papers/04_graph_clustering_survey) | Khảo sát chuyên sâu các thuật toán phân cụm đồ thị: Spectral Clustering, Louvain, Infomap và Deep Graph Clustering. | `Survey` |
| [📸 Instagram Fake Detection](/papers/05_instagram_fake_detection) | Phân tích đặc trưng hành vi và ảnh đại diện phục vụ nhận diện tài khoản giả mạo trên Instagram. | `Paper` |
| [🎯 Cluster-Aware Anomaly Detection](/papers/06_cluster_aware_anomaly) | Thuật toán phát hiện bất thường trên đồ thị có nhận biết cấu trúc cụm cộng đồng (Cluster-aware). | `Paper` |
| [📈 GNN Comprehensive Survey](/papers/07_gnn_comprehensive_survey) | Khảo sát toàn cảnh các mô hình Graph Neural Networks: GCN, GAT, GraphSAGE, GIN và phương pháp huấn luyện phân tán. | `Survey` |
| [💬 LLM Social Bot (2025)](/papers/08_llm_social_bot_2025) | Nhận diện và phòng chống thế hệ social bot mới được trang bị khả năng sinh nội dung thông minh bằng LLM. | `Paper 2025` |

---

### 6. 📐 Kỹ Nghệ Phần Mềm & Nguyên Lý Thiết Kế (Patterns & Principles)

#### 🧩 23 Gang of Four Design Patterns

| Bài Viết | Nhóm Mẫu Thiết Kế | Chi Tiết Các Mẫu |
|---|---|---|
| [📖 Giới Thiệu Chung](/design-patterns/) | Tổng quan GoF | Triết lý thiết kế, phân loại 3 nhóm, nguyên tắc lựa chọn pattern. |
| [1. Creational Patterns](/design-patterns/01-creational-patterns) | Khởi Tạo | Factory Method, Abstract Factory, Builder, Prototype, Singleton. |
| [2. Structural Patterns](/design-patterns/02-structural-patterns) | Cấu Trúc | Adapter, Bridge, Composite, Decorator, Facade, Flyweight, Proxy. |
| [3a. Behavioral Patterns Part 1](/design-patterns/03a-behavioral-patterns-part1) | Hành Vi (Phần 1) | Chain of Responsibility, Command, Iterator, Mediator, Memento. |
| [3b. Behavioral Patterns Part 2](/design-patterns/03b-behavioral-patterns-part2) | Hành Vi (Phần 2) | Observer, State, Strategy, Template Method, Visitor. |
| [4. So Sánh Các Pattern](/design-patterns/04-pattern-comparison) | Ma Trận So Sánh | Strategy vs State, Factory vs Abstract Factory, Proxy vs Decorator vs Adapter. |
| [5. Phối Hợp Các Pattern](/design-patterns/05-pattern-combinations) | Kết Hợp Mẫu | Cách phối hợp nhiều pattern để xây dựng kiến trúc mở rộng và linh hoạt. |

#### 📐 SOLID Principles

| Bài Viết | Nguyên Lý | Khái Niệm Cốt Lõi |
|---|---|---|
| [📖 Giới Thiệu SOLID](/solid-principles/) | Tổng quan | Lịch sử hình thành, mục tiêu giảm technical debt và chi phí bảo trì. |
| [1. Single Responsibility (SRP)](/solid-principles/01-single-responsibility) | Đơn Trách Nhiệm | Mỗi class/module chỉ nên có một lý do duy nhất để thay đổi. |
| [2. Open/Closed Principle (OCP)](/solid-principles/02-open-closed) | Đóng/Mở | Mở cho việc mở rộng (extension), đóng cho việc sửa đổi (modification). |
| [3. Liskov Substitution (LSP)](/solid-principles/03-liskov-substitution) | Thay Thế Liskov | Class con phải có khả năng thay thế hoàn hảo cho class cha mà không làm hỏng tính đúng đắn. |
| [4. Interface Segregation (ISP)](/solid-principles/04-interface-segregation) | Phân Tách Interface | Nhiều interface nhỏ gọn, tập trung tốt hơn một interface khổng lồ với nhiều method dư thừa. |
| [5. Dependency Inversion (DIP)](/solid-principles/05-dependency-inversion) | Đảo Ngược Phụ Thuộc | Module cấp cao không phụ thuộc module cấp thấp; cả hai đều phụ thuộc vào abstraction. |
| [6. Tổng Hợp & Thực Hành](/solid-principles/06-synthesis-and-practice) | Ca Điển Hình | Bài tập tái cấu trúc mã nguồn thực tế áp dụng đồng thời cả 5 nguyên lý SOLID. |

#### 🧱 OOP Principles

| Bài Viết | Chủ Đề | Nội Dung Trọng Tâm |
|---|---|---|
| [📖 Giới Thiệu OOP](/oop-principles/) | Tổng quan | Lịch sử và tầm quan trọng của tư duy lập trình hướng đối tượng. |
| [1. Bốn Trụ Cột OOP](/oop-principles/01-four-pillars-of-oop) | Trụ Cột | Đóng gói (Encapsulation), Kế thừa (Inheritance), Đa hình (Polymorphism), Trừu tượng (Abstraction). |
| [2. Quan Hệ Giữa Các Đối Tượng](/oop-principles/02-object-relationships) | Quan Hệ Đối Tượng | Phân biệt Association, Aggregation, Composition, Generalization và Dependency. |
| [3. Nguyên Lý Thiết Kế OOP](/oop-principles/03-design-principles) | Nguyên Tắc Vàng | DRY (Don't Repeat Yourself), KISS, YAGNI, Law of Demeter, Composition over Inheritance. |
| [4. Áp Dụng Trong Thực Tế](/oop-principles/04-oop-in-practice) | Thực Hành Refactor | Nhận diện và hóa giải các Code Smells kinh điển (God Class, Feature Envy, Long Method). |

---

### 7. ☀️ Kỹ Thuật Năng Lượng Mặt Trời (Solar Energy Engineering)

| Bài Viết | Giai Đoạn Dự Án | Nội Dung Kỹ Thuật |
|---|---|---|
| [☀️ Giới Thiệu Dự Án](/solar-energy/) | Tổng quan | Mục tiêu, phạm vi nghiên cứu hệ thống điện mặt trời mái nhà có lưu trữ (BESS). |
| [📊 Toàn Cảnh Nghiên Cứu](/solar-energy/solar-energy-system-research) | Bức Tranh Toàn Cảnh | Khung phương pháp luận nghiên cứu và phân tích kỹ thuật - kinh tế toàn diện. |
| [1. Phân Tích Nhu Cầu Phụ Tải](/solar-energy/01-phan-tich-nhu-cau) | Khảo Sát | Đo đạc biểu đồ tiêu thụ điện, phân bố công suất theo khung giờ cao điểm / thấp điểm. |
| [2. Thiết Kế Cấu Hình Hệ Thống](/solar-energy/02-thiet-ke-he-thong) | Thiết Kế Kỹ Thuật | Tính toán chuỗi tấm pin PV, góc nghiêng tối ưu bức xạ mặt trời, dây dẫn và bảo vệ DC/AC. |
| [3. So Sánh Thiết Bị & Công Nghệ](/solar-energy/03-so-sanh-thiet-bi) | Lựa Chọn Thiết Bị | So sánh Inverter (On-grid, Hybrid, Off-grid) và các dòng pin lưu trữ (LiFePO4, NMC, Lead-Acid). |
| [4. Phân Tích Tài Chính & Hoàn Vốn](/solar-energy/04-tinh-toan-hoan-von) | Tài Chính | Mô hình tính toán dòng tiền, thời gian hoàn vốn (Payback period), chỉ số NPV và IRR. |
| [5. Quy Định Pháp Lý & Tiêu Chuẩn](/solar-energy/05-quy-dinh-phap-ly) | Pháp Lý | Tiêu chuẩn PCCC hệ thống điện mặt trời, thủ tục đấu nối lưới điện và an toàn vận hành. |
| [6. Kế Hoạch Vận Hành & Bảo Trì](/solar-energy/06-lo-trinh-van-hanh) | Vận Hành O&M | Lộ trình bảo dưỡng định kỳ, vệ sinh tấm pin, hệ thống giám sát từ xa qua IoT và bảo hành. |
| [7. Tổng Kết & Khuyến Nghị](/solar-energy/07-tong-ket) | Quyết Định Đầu Tư | Bảng ma trận so sánh các phương án và lộ trình triển khai chi tiết cho hộ gia đình/doanh nghiệp. |
| [8. Phân Tích Chuyên Sâu Anker SOLIX X1](/solar-energy/08-anker-solix) | Ca Nghiên Cứu | Đánh giá hệ thống All-in-one Anker SOLIX X1: Kiến trúc module, Inverter Hybrid, an toàn LFP. |

---

### 🎯 SOTA Skills & Tools

- [🎯 Research Skills SOTA](/research_skills_sota): Phương pháp luận nghiên cứu học thuật đỉnh cao, tra cứu tài liệu khoa học trên ArXiv, PubMed, Semantic Scholar, CrossRef và phân tích citation tự động.

---

### 8. 🗄️ ORM & Database Engineering

| Bài Viết | Trọng Tâm Nghiên Cứu | Phân Loại |
|---|---|:---:|
| [🔍 ORM Comparison Analysis (Merged Final)](/guides/orm_comparison_analysis) | So sánh toàn diện 6 ORM (Prisma, Drizzle, Kysely, Knex, TypeORM, MikroORM), benchmark performance, type safety, query capabilities, Decision Matrix trọng số 150 điểm, schema migration guide Prisma → Drizzle, và stack công nghệ final. | `Toàn Diện` |
| [⚖️ Drizzle vs Prisma — Verdict & Deep Debate](/guides/orm_drizzle_vs_prisma_verdict) | Phân tích sâu 4 tiêu chí trọng tâm (Performance, Complex Query, Stored Procedure, Dễ phát triển), 12-round head-to-head, weighted scoring 103/130 vs 74/130, và khuyến nghị cuối cùng cho dự án EduMathMind. | `Verdict` |

---

### 9. 🏢 Chuyển Đổi Số Doanh Nghiệp & Reverse Engineering AI (REA)

| Bài Viết | Trọng Tâm Nghiên Cứu | Phân Loại |
|---|---|:---:|
| [🚀 Số Hóa Doanh Nghiệp: Từ Excel/VBA Sang Đa Nền Tảng](/guides/rea-research/enterprise_excel_vba_digital_transformation_roadmap) | Bóc tách logic VBA/UserForm, xử lý rào cản nhị phân/mật khẩu bằng REA, Clean-Room Architecture (Web, Mobile, Desktop), số hóa hợp đồng & pháp lý bằng RAG, lộ trình chuyển đổi zero-risk. | `Chiến Lược` |
| [🔬 Nghiên Cứu Reverse Engineering AI (REA)](/guides/rea-research/rea_research_report) | Nghiên cứu SOTA các giải pháp REA (morluto/rea, Open-ReverseLab, GhidraMCP, LLM4Decompile), so sánh 12 tiêu chí, tích hợp agentic loop. | `Chuyên Sâu` |
| [⚖️ Deep Analysis & Debate: REA cho Antigravity IDE](/guides/rea-research/rea_deep_analysis_debate) | Phân tích chi tiết 207 MCP tools I/O format, so sánh REA Full vs LeanREA vs Behavioral RE, 4 vòng debate và khuyến nghị kiến trúc Subagent cách ly. | `Chuyên Sâu` |
| [🛠️ Cẩm Nang Thực Chiến REA: Hướng Dẫn & Prompts](/guides/rea-research/rea_practical_implementation_playbook) | Hướng dẫn vận hành chi tiết, thư viện prompt mẫu chuẩn hóa và kịch bản thực tế cho 4 trường phái: LeanREA, REA Full, Open-ReverseLab và Behavioral RE. | `Thực Chiến` |
| [🛡️ Phòng Thủ Chống REA — 6 Layer Defense](/guides/rea-research/anti-rea-defense-guide) | Mô hình Defense-in-Depth 6 lớp: API Hardening, Client-Side Protection, Anti-Bot, Runtime Hardening, Crypto Defense, Monitoring. Code mẫu NestJS/Express/Docker. | `Thực Chiến` |
