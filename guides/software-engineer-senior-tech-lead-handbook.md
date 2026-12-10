---
title: "🧭 Cẩm Nang Ôn Tập Toàn Diện: Software Engineer → Senior → Technical Lead"
description: "Hệ thống hóa 12 trụ cột tri thức cốt lõi, đánh đổi kiến trúc (Context → Decision → Trade-offs), bẫy production và 25 câu hỏi phỏng vấn chuẩn Senior / Technical Lead."
---
# 🧭 Cẩm Nang Ôn Tập Toàn Diện: Software Engineer → Senior → Technical Lead

> **Mục tiêu tài liệu**: Hệ thống hóa toàn bộ nền tảng tri thức, nguyên lý kiến trúc, quyết định đánh đổi (**Context → Decision → Trade-offs**), bẫy vận hành thực tế và bộ câu hỏi phỏng vấn chuẩn **Senior Software Engineer / Technical Lead**.
> **Phạm vi tổng hợp**: Kết nối xuyên suốt toàn bộ các chuyên đề chuyên sâu trong [Research Docs](/) từ nền tảng OOP/SOLID/GoF, CS & Runtime Internals, Database/SQL/ORM, Redis Caching, Kafka/RabbitMQ, Distributed Systems & 1M+ TPS, Networking/API, Security Defense-in-Depth, Cloud-Native/K8s/SRE, Frontend/Realtime/AI-RAG đến năng lực Technical Leadership.

---

## 📋 Mục Lục Nhanh

1. [Nền Tảng CS, Concurrency &amp; Runtime Internals](#1-nen-tang-cs-concurrency-runtime-internals)
2. [OOP, Clean Code, SOLID &amp; 23 GoF Design Patterns](#2-oop-clean-code-solid-23-gof-design-patterns)
3. [Database Engineering, SQL Internals, Sharding &amp; ORM](#3-database-engineering-sql-internals-sharding-orm)
4. [Caching &amp; In-Memory Systems (Redis Deep Dive)](#4-caching-in-memory-systems-redis-deep-dive)
5. [Messaging, Event Streaming &amp; Async Architecture](#5-messaging-event-streaming-async-architecture)
6. [Kiến Trúc Phân Tán, High Scale &amp; Consensus](#6-kien-truc-phan-tan-high-scale-consensus)
7. [Networking, Protocols &amp; API Design](#7-networking-protocols-api-design)
8. [Security Engineering &amp; Defense-in-Depth](#8-security-engineering-defense-in-depth)
9. [Cloud-Native, Kubernetes, CI/CD, Observability &amp; SRE](#9-cloud-native-kubernetes-cicd-observability-sre)
10. [Testing Strategy, Frontend, Realtime &amp; AI/RAG Architecture](#10-testing-strategy-frontend-realtime-ai-rag-architecture)
11. [Technical Leadership, System Design Process &amp; Decision-Making](#11-technical-leadership-system-design-process-decision-making)
12. [Ngân Hàng 25 Câu Hỏi Phỏng Vấn Senior / Technical Lead &amp; Cheat Sheet](#12-ngan-hang-25-cau-hoi-phong-van-senior-technical-lead-cheat-sheet)

---

## 🗺️ Bản Đồ Tri Thức 4 Tầng Năng Lực

```mermaid
flowchart TD
    subgraph T1["TẦNG 1: NỀN TẢNG KỸ THUẬT & CODE CRAFT"]
        CS["1. CS, OS, Concurrency & Runtime Internals"]
        OOP["2. OOP, Clean Code, SOLID & 23 GoF Patterns"]
        CS --> OOP
    end

    subgraph T2["TẦNG 2: DỮ LIỆU, CACHE & MESSAGING"]
        DB["3. Database Internals, SQL, Sharding & ORM"]
        CACHE["4. Redis Deep Dive & Multi-Level Caching"]
        MQ["5. Messaging, Broker, Kafka, RabbitMQ & Outbox"]
        DB --> CACHE --> MQ
    end

    subgraph T3["TẦNG 3: KIẾN TRÚC PHÂN TÁN & PRODUCTION"]
        DIST["6. Distributed Systems, Consensus, Saga & 1M+ TPS"]
        NET["7. Networking, Protocols & API Dessign"]
        SEC["8. Security Engineering & 6-Layer Defense"]
        SRE["9. Cloud-Native, K8s, CI/CD & Observability/SRE"]
        DIST --> NET --> SEC --> SRE
    end

    subgraph T4["TẦNG 4: CHUYÊN NGÀNH & TECHNICAL LEADERSHIP"]
        SPEC["10. Testing, Frontend Fiber/State, Realtime & AI/RAG"]
        LEAD["11. Technical Leadership, ADR/RFC & Tech Debt"]
        QA["12. Ngân Hàng 25 Câu Hỏi Phỏng Vấn & Cheat Sheet"]
        SPEC --> LEAD --> QA
    end

    T1 --> T2 --> T3 --> T4
```

System Design, DB/MVCC & Sharding, Kafka/RabbitMQ & Saga, K8s/SRE hoặc Technical Leadership - Senior / Technical Lead, Mock Interview Senior / Tech Lead (CS & Concurrency internals, ACID/MVCC, Networking/HTTP3/gRPC, K8s/SRE/Observability, quy trình System Design 45 phút, ADR/RFC, quản trị Tech Debt và ngân hàng 25 câu hỏi phỏng vấn kèm Cheat Sheet)

### Bảng Phân Tầng Kỳ Vọng Theo Cấp Bậc

| Trục Đánh Giá                    | Mid / Software Engineer                          | Senior Software Engineer                                          | Technical Lead / Staff                                                                         |
| ------------------------------------ | ------------------------------------------------ | ----------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- |
| **Phạm vi tác động**       | Feature hoặc Module đơn lẻ                   | Hệ thống hoặc Service hoàn chỉnh                             | Đa service, liên team và kiến trúc toàn sản phẩm                                       |
| **Xử lý mơ hồ**            | Cần đặc tả rõ ràng trước khi lập trình | Tự làm rõ spec, phát hiện edge cases và failure modes       | Định hình bài toán, đặt constraints và ra ADR trước khi code                         |
| **Tư duy đánh đổi**       | Biết giải pháp này chạy được             | Biết vì sao chọn X thay Y và giới hạn gãy của X           | Cân bằng giữa Kỹ thuật, Chi phí, Thời gian ra mắt, Năng lực team và Exit Cost       |
| **Chất lượng & Vận hành** | Viết unit test, sửa lỗi khi được báo      | Thiết kế idempotency, index, monitoring, tránh bottleneck      | Chịu trách nhiệm SLA/SLO, zero-downtime migration, postmortem và chuẩn toàn team         |
| **Ảnh hưởng con người**   | Tự hoàn thành công việc đúng hạn         | Code review chuyên sâu, gỡ vướng đồng đội, mentor junior | Nhân rộng năng lực kỹ thuật, thống nhất chuẩn mực và kết nối với Product/C-level |

---

## 1. ⚙️ Nền Tảng CS, Concurrency & Runtime Internals

> Đây là tầng phân biệt kỹ sư chỉ biết sử dụng framework với kỹ sư đủ năng lực chẩn đoán sự cố production ở cấp độ hệ điều hành, bộ nhớ và xử lý đồng thời.

### 1.1 Cấu Trúc Dữ Liệu Thực Chiến Trong Hệ Thống Lớn

| Cấu trúc                        | Độ phức tạp                             | Ứng dụng thực chiến                                              | Điểm cốt lõi cần nhớ                                                                                                                 |
| --------------------------------- | ------------------------------------------- | -------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------ |
| **B+Tree**                  | Search/Insert `O(log N)`                  | Index mặc định của PostgreSQL, MySQL InnoDB                      | Tối ưu cho truy vấn đọc và range scan theo page đĩa (4 KB đến 16 KB); ghi ngẫu nhiên tốn chi phí tách node                  |
| **LSM-Tree**                | Write `O(1)` tuần tự, Read `O(log N)` | RocksDB, Cassandra, ScyllaDB                                         | Biến random write thành append-only WAL + MemTable + SSTable; bắt buộc dùng Bloom Filter và Compaction để giảm Read Amplification |
| **Consistent Hashing**      | `O(log N)` tìm node trên vòng          | Sharding, Distributed Cache, Load Balancer                           | Thêm hoặc bớt node chỉ làm dịch chuyển khoảng K/N keys; cần Virtual Nodes để tránh lệch tải giữa các máy                  |
| **Bloom Filter**            | `O(k)` kiểm tra bit                      | Chống Cache Penetration, lọc file SSTable                          | Có thể báo nhầm dương (False Positive) nhưng không bao giờ bỏ sót âm (Zero False Negative); bản chuẩn không hỗ trợ xóa   |
| **HyperLogLog**             | `O(1)`, ~12 KB RAM                        | Đếm Unique Visitors (Redis `PFADD`/`PFCOUNT`)                  | Đếm hàng trăm triệu phần tử không trùng với sai số chuẩn ~0.81% chỉ trong 12 KB bộ nhớ                                      |
| **Timing Wheel / Min-Heap** | Tick `O(1)` / Heap `O(log N)`           | Theo dõi timeout của hàng triệu `in_flight` message, Scheduler | Loại bỏ thao tác quét toàn bộ danh sách `O(N)` mỗi giây                                                                         |
| **Inverted Index + HNSW**   | Full-text / ANN vector                      | Elasticsearch (BM25), pgvector và Qdrant (`HNSW`)                 | Đồ thị phân tầng HNSW cho recall cao và truy vấn nhanh nhưng tiêu tốn nhiều RAM                                                 |

### 1.2 Concurrency, Locking & Memory Model

- **Process vs Thread vs Virtual Thread / Coroutine vs Event Loop**:

  - **OS Thread**: Chiếm bộ nhớ stack lớn (khoảng 1 MB mặc định) và context switch qua kernel mode tốn kém; phù hợp tác vụ CPU-bound với số luồng xấp xỉ số nhân CPU.
  - **Virtual Thread (Java 21+) / Goroutine (Go) / Tokio Task (Rust)**: Lập lịch M:N trong user space, chi phí chỉ vài KB, gánh được hàng trăm nghìn tác vụ I/O song song. **Lưu ý thực chiến**: Trên Java Virtual Thread, tránh giữ `synchronized` monitor bọc quanh I/O blocking (trước Java 24 gây *pinning* carrier thread) — nên dùng `ReentrantLock`.
  - **Single-Threaded Event Loop (Node.js, Redis)**: Không phát sinh lock contention trên state nội bộ và đạt thông lượng I/O rất cao qua `epoll`/`kqueue`, nhưng **tuyệt đối tránh CPU-bound nặng hoặc gọi hàm đồng bộ blocking** vì sẽ đóng băng toàn bộ request khác.
- **4 Điều kiện gây Deadlock (Coffman) và cách phá vỡ**:

  1. *Mutual Exclusion* (giữ độc quyền tài nguyên).
  2. *Hold and Wait* (giữ khóa A trong khi chờ khóa B).
  3. *No Preemption* (không cưỡng chế thu hồi khóa).
  4. *Circular Wait* (vòng tròn chờ A → B → A).

  - **Giải pháp thực tế**: Quy ước **thứ tự khóa cố định** (ví dụ luôn khóa `account_id` nhỏ hơn trước), luôn thiết lập **lock timeout**, hoặc chuyển sang **Optimistic Locking** dùng cột `version`.
- **Optimistic Locking vs Pessimistic Locking**:

  - *Pessimistic* (`SELECT ... FOR UPDATE`): Phù hợp khi tranh chấp ghi rất cao (*high contention*), nhưng giữ khóa DB lâu làm giảm thông lượng đồng thời.
  - *Optimistic* (`UPDATE ... SET qty = qty - 1, version = version + 1 WHERE id = ? AND version = ?`): Không giữ khóa qua mạng, hiệu quả ở mức tranh chấp thấp đến trung bình; khi xung đột tăng đột biến sẽ gây bão retry.

### 1.3 Runtime Internals & Quản Lý Bộ Nhớ

- **JVM (Java / Spring Boot)**:
  - Phân biệt **Heap** (Young Generation Eden/Survivor và Old Generation) với **Metaspace** (chứa class metadata nằm ngoài heap) và **Thread Stack**.
  - **GC Trade-off**: `G1GC` cân bằng thông lượng và độ trễ; `ZGC` (generational) giữ thời gian dừng Stop-The-World dưới 1 ms cho heap lớn. Trong container Kubernetes, luôn thiết lập `-XX:MaxRAMPercentage` khoảng 70–75% để chừa RAM cho Metaspace, off-heap buffers (Netty) và OS Page Cache.
- **Rust Systems Programming**:
  - Đạt an toàn bộ nhớ ngay tại compile-time mà không cần Garbage Collector thông qua **Ownership** (mỗi giá trị có đúng 1 owner), **Borrowing** (nhiều tham chiếu đọc `&T` hoặc duy nhất 1 tham chiếu ghi `&mut T`), và **Lifetimes**.
  - Chặn đứng data race tại compile-time qua hai trait `Send` và `Sync`.
  - *Xem chi tiết tại*: [🦀 Rust Zero to Hero Guide](/guides/rust_zero_to_hero_guide).

---

## 2. 🧩 OOP, Clean Code, SOLID & 23 GoF Design Patterns

> Tổng hợp tinh hoa từ bộ tài liệu [OOP Principles](/oop-principles/), [SOLID Principles](/solid-principles/) và [23 GoF Design Patterns](/design-patterns/).

### 2.1 Bốn Trụ Cột OOP & Nguyên Lý Thiết Kế Bổ Sung

- **Bốn trụ cột OOP** ([chi tiết](/oop-principles/01-four-pillars-of-oop)):
  - **Encapsulation**: Bảo vệ tính toàn vẹn dữ liệu và nghiệp vụ bên trong đối tượng; tránh **Anemic Domain Model** (class chỉ chứa getter/setter rỗng còn toàn bộ logic dồn sang Service).
  - **Abstraction**: Phơi bày hợp đồng (*what*) và che giấu chi tiết cài đặt (*how*).
  - **Inheritance** (`IS-A`): Tái sử dụng kết hợp đa hình nhưng tạo liên kết chặt nhất (*tight coupling*).
  - **Polymorphism**: Xử lý thống nhất nhiều kiểu con qua cùng một interface tại runtime, loại bỏ `if/else` và `switch` theo loại đối tượng.
- **Năm mức quan hệ giữa các đối tượng** ([chi tiết](/oop-principles/02-object-relationships)):
  `Dependency` (dùng tạm trong tham số/method) → `Association` (liên kết lâu dài) → `Aggregation` (chứa đựng nhưng vòng đời độc lập) → `Composition` (sở hữu trọn vẹn vòng đời) → `Generalization` (kế thừa).
- **Nguyên tắc vàng thiết kế** ([chi tiết](/oop-principles/03-design-principles)):
  - **DRY**: Không trùng lặp *tri thức nghiệp vụ* (tránh gộp máy móc hai đoạn code tình cờ giống cú pháp nhưng thay đổi vì hai lý do khác nhau).
  - **KISS & YAGNI**: Không tạo abstraction cho tương lai giả định (*Speculative Generality*); áp dụng **Rule of Three** (chỉ tách abstraction khi logic lặp lại đủ 3 lần rõ ràng).
  - **Law of Demeter**: Tránh chuỗi gọi sâu xuyên qua nội bộ đối tượng khác (`order.getCustomer().getAddress().getCity()`).
  - **Composition over Inheritance**: Dễ hoán đổi hành vi tại runtime và tránh phình cây kế thừa.

### 2.2 Ma Trận Thực Chiến 5 Nguyên Lý SOLID

| Nguyên lý        | Câu hỏi kiểm tra nhanh                                      | Dấu hiệu vi phạm phổ biến                                                             | Hướng xử lý & Lưu ý tránh lạm dụng                                                                    |
| ------------------ | -------------------------------------------------------------- | ------------------------------------------------------------------------------------------ | -------------------------------------------------------------------------------------------------------------- |
| **S — SRP** | Class này phục vụ bao nhiêu **actor/stakeholder**?   | God Class dài quá 200–500 dòng, constructor nhận hơn 5 dependencies, Shotgun Surgery | Tách theo actor và lý do thay đổi; không tách vụn vô nghĩa gây khó theo dõi luồng                |
| **O — OCP** | Thêm biến thể mới có phải sửa code cũ đang chạy ổn? | Chuỗi `switch(type)` lặp đi lặp lại                                                 | Strategy, Provider SPI, Plugin; không ép OCP cho nhánh nghiệp vụ cố định                               |
| **L — LSP** | Subclass thay cho parent có làm hỏng hành vi kỳ vọng?    | Override ném `UnsupportedOperationException` (*Refused Bequest*)                      | Không siết chặt precondition, không nới lỏng postcondition; dùng Composition khi không đúng `IS-A` |
| **I — ISP** | Client có bị ép phụ thuộc method không dùng?            | Fat Interface chứa 15–20 method hỗn tạp                                                | Tách interface nhỏ gọn theo nhóm client (ví dụ tách Read port và Write port)                           |
| **D — DIP** | Domain nghiệp vụ có phụ thuộc trực tiếp DB/SDK?         | Domain import ORM entity, HTTP client hoặc Kafka client (*Leaky Abstraction*)           | Domain định nghĩa Port (interface); tầng Infrastructure cài đặt Adapter                                 |

> [!IMPORTANT]
> **Chuỗi sụp đổ kinh điển** (xem [Tổng Hợp &amp; Thực Chiến SOLID](/solid-principles/06-synthesis-and-practice)): Vi phạm **SRP** (God Class) thường kéo theo **Fat Interface** (ISP) → **Refused Bequest** (LSP) + **Switch on Type** (OCP) + **Concrete Dependency** (DIP) → mã nguồn không thể viết unit test cô lập.

### 2.3 Phân Biệt Các Cặp GoF Design Patterns Dễ Nhầm Nhất

> Xem đầy đủ 23 mẫu và ma trận so sánh tại [23 GoF Design Patterns](/design-patterns/), [So Sánh Các Pattern](/design-patterns/04-pattern-comparison) và [Chiến Lược Kết Hợp Pattern](/design-patterns/05-pattern-combinations).

1. **Factory Method vs Abstract Factory vs Builder**:
   - **Factory Method**: Tạo **1 sản phẩm**, giao cho subclass quyết định lớp khởi tạo.
   - **Abstract Factory**: Tạo **1 họ nhiều sản phẩm liên quan** đồng bộ với nhau.
   - **Builder**: Lắp ráp **1 đối tượng phức tạp theo từng bước** và trả về ở bước cuối (`build()`).
2. **Bộ Tứ Wrapper (Adapter vs Bridge vs Decorator vs Proxy)**:
   - **Adapter**: Hai interface **khác nhau** — dùng để dịch từ giao diện cũ/bên thứ ba sang giao diện chuẩn nội bộ.
   - **Bridge**: Tách **2 trục thay đổi độc lập** (Abstraction × Implementation) ngay từ lúc thiết kế.
   - **Decorator**: Giữ **cùng interface** — xếp chồng nhiều lớp để cộng thêm chức năng (logging, nén, cache).
   - **Proxy**: Giữ **cùng interface** — kiểm soát quyền truy cập tới đối tượng thật (lazy load, phân quyền, rate limit, remote proxy).
3. **State vs Strategy vs Template Method**:
   - **State vs Strategy** có sơ đồ lớp giống hệt nhau, nhưng trong **State** các trạng thái biết nhau và tự chuyển tiếp theo máy trạng thái (ví dụ `Draft → Paid → Shipped`); còn **Strategy** do client truyền thuật toán từ ngoài vào và các strategy độc lập hoàn toàn.
   - **Template Method** dùng kế thừa (khung thuật toán cố định ở lớp cha, lớp con override vài bước), trong khi **Strategy** dùng composition (đổi toàn bộ thuật toán ở runtime).
4. **Observer vs Mediator vs Command vs Chain of Responsibility**:
   - **Observer** phát tán sự kiện 1-nhiều phi tập trung; **Mediator** làm trạm điều phối trung tâm giảm kết nối chéo giữa nhiều thành phần.
   - **Command** đóng gói yêu cầu thành đối tượng để xếp hàng đợi, retry hoặc Undo/Redo (thường kết hợp **Memento**).
   - **Chain of Responsibility** đẩy request qua chuỗi filter/middleware nối tiếp nhau.

### 2.4 Code Smells & Quy Tắc Refactor An Toàn

- **Code Smells cần bắt ngay khi review** ([chi tiết](/oop-principles/04-oop-in-practice)): God Class, Anemic Domain Model, Feature Envy (hàm dùng dữ liệu của class khác nhiều hơn chính class mình), Primitive Obsession (dùng `String`/`double` cho `Email`/`Money` thay vì Value Object), Shotgun Surgery, Inappropriate Intimacy.
- **Kỷ luật Refactor**: Không trộn refactoring và thêm feature vào cùng một PR/commit; đảm bảo test hiện hữu đang xanh trước khi sửa; tiến từng bước nhỏ; không refactor mã sắp bị loại bỏ hoặc chưa hiểu rõ hành vi.

---

## 3. 🗄️ Database Engineering, SQL Internals, Sharding & ORM

> Tổng hợp từ [Microservices 1M TPS Architecture](/papers/ARCHITECTURE_microservice_1M_TPS_multi_domain), [ORM Comparison Analysis](/guides/orm_comparison_analysis) và [Drizzle vs Prisma Verdict](/guides/orm_drizzle_vs_prisma_verdict).

### 3.1 Indexing & Tối Ưu Truy Vấn

- **Quy tắc Index B+Tree**:
  - **Leftmost Prefix Rule**: Composite index `(tenant_id, status, created_at)` hỗ trợ tốt điều kiện bắt đầu từ `tenant_id`, nhưng **không dùng được** nếu `WHERE` bỏ qua `tenant_id` và chỉ lọc theo `status` hoặc `created_at`.
  - **Covering Index (`INCLUDE`)**: Đặt đủ cột cần đọc trong index để PostgreSQL thực hiện **Index-Only Scan**, tránh phải nhảy vào table heap lấy dữ liệu.
  - **Các bẫy vô hiệu hóa Index**: Bọc cột indexed trong hàm (`WHERE LOWER(email) = ...` nếu chưa có functional index), `LIKE '%abc'` có wildcard đứng đầu, ép kiểu ngầm giữa `varchar` và `int`, `OR` thiếu index hai nhánh, và dùng `SELECT *` trong production query.
  - **Partial Index**: `CREATE INDEX idx_active_users ON users(email) WHERE is_active = true;` giúp giảm kích thước index và giảm chi phí cập nhật khi ghi.
- **Đọc `EXPLAIN ANALYZE`**: Luôn soi `Seq Scan` trên bảng lớn, độ lệch lớn giữa `estimated` và `actual rows` (dấu hiệu thống kê cũ cần `ANALYZE`), `Buffers: shared hit/read`, và `Sort Method: external merge Disk` (tràn `work_mem`).

### 3.2 ACID, Isolation Levels & MVCC

| Isolation Level            | Dirty Read | Non-Repeatable Read | Phantom Read                  | Write Skew         | Cơ chế thực tế (PostgreSQL vs InnoDB)                                                                                                                        |
| -------------------------- | ---------- | ------------------- | ----------------------------- | ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Read Uncommitted** | Có thể   | Có thể            | Có thể                      | Có                | Thực tế hầu như không dùng (PostgreSQL nâng về Read Committed)                                                                                           |
| **Read Committed**   | Không     | Có thể            | Có thể                      | Có                | Mặc định của PostgreSQL; mỗi câu SQL thấy snapshot mới nhất tại lúc bắt đầu câu đó                                                              |
| **Repeatable Read**  | Không     | Không              | Không (PG) / Có theo chuẩn | **Có** (PG) | Mặc định MySQL InnoDB; PostgreSQL dùng Snapshot Isolation nên chặn được Phantom Read nhưng **vẫn dính Write Skew**                             |
| **Serializable**     | Không     | Không              | Không                        | Không             | PostgreSQL dùng SSI (Serializable Snapshot Isolation); InnoDB dùng Gap/Next-Key Lock — chi phí cao nhất và ứng dụng phải biết retry mã lỗi `40001` |

- **MVCC & Autovacuum trên PostgreSQL**: Khi `UPDATE` hoặc `DELETE`, PostgreSQL không ghi đè trực tiếp mà tạo phiên bản row mới (`xmin`/`xmax`). Bản ghi cũ thành **dead tuples** gây phình bảng (*Table Bloat*) cho tới khi `VACUUM` dọn sạch. Vì vậy, dùng PostgreSQL làm job queue (`pg-boss` / `SKIP LOCKED`) có tải insert/delete cực cao sẽ nhanh chóng đụng nút thắt **Autovacuum** và **Connection Pool**.

### 3.3 High-Scale Data Patterns (100M+ Records)

1. **CQRS & Tách Store**: Write Model trên PostgreSQL chuẩn hóa; Read Model đẩy sang Elasticsearch (full-text/analytics) và Redis (hot read).
2. **Range Partitioning + Data Lifecycle**: Chia partition theo `created_at` (theo tháng hoặc tuần) để chuyển vòng đời dữ liệu **HOT → WARM → COLD → ARCHIVE** bằng `DETACH PARTITION` tức thì, không gây lock nặng như `DELETE` hàng triệu dòng.
3. **Horizontal Sharding (Citus / Vitess)**: Phân tán bảng lớn theo Shard Key (`tenant_id`, `user_id`). **Đánh đổi**: Truy vấn xuyên shard và giao dịch phân tán rất đắt đỏ — mọi luồng truy vấn chính phải kèm Shard Key.
4. **Pagination `O(1)` (Cursor / Keyset Pagination)**:
   - Tránh `OFFSET 1000000 LIMIT 20` vì DB vẫn phải đọc và bỏ qua 1 triệu dòng đầu.
   - Chuyển sang Keyset: lọc theo `(created_at, id) < (:cursorTime, :cursorId)` với index `(created_at DESC, id DESC)` để tốc độ truy xuất giữ ổn định bất kể trang thứ bao nhiêu.
5. **Connection Pooling**: DB chỉ chịu tốt một số lượng kết nối đồng thời hữu hạn (thường cấu hình pool mỗi node app nhỏ gọn theo số nhân CPU, kết hợp **PgBouncer ở chế độ Transaction Pooling** đứng giữa hàng trăm pod ứng dụng và PostgreSQL).
6. **Multi-Currency & Timezone**:
   - **Tiền tệ**: Tuyệt đối không dùng `float`/`double` (`0.1 + 0.2 != 0.3`). Lưu dưới dạng **số nguyên theo đơn vị nhỏ nhất** (`amount_cents`: `long`) hoặc `DECIMAL`/`BigDecimal` đi kèm mã tiền tệ ISO-4217.
   - **Thời gian**: Lưu toàn bộ bằng **UTC** (`timestamptz` / `Instant`); quy đổi sang múi giờ địa phương ở tầng hiển thị; cron job nghiệp vụ đa múi giờ phải khai báo tường minh `ZoneId` (ví dụ `Asia/Ho_Chi_Minh`).

### 3.4 Quản Trị Soft Delete, Audit & Lựa Chọn ORM

- **Quy tắc Soft Delete & Audit**:
  - Dùng `is_active` làm **Single Source of Truth** cho trạng thái hiệu lực; `deleted_at` chỉ phục vụ audit (tránh truy vấn nghiệp vụ bằng `deleted_at IS NULL`).
  - Khi soft delete: cập nhật `is_active = false`, `deleted_at = NOW()`, `updated_by = userId` và **giữ nguyên `updated_at`** (chỉ đổi khi chỉnh sửa dữ liệu nghiệp vụ).
  - **Phân loại bảng**: *Strong Entity* dùng đủ Soft Delete + Audit; *Junction/Weak Entity* (bảng trung gian N-N) dùng **hard delete** khi hủy liên kết; *Operational/Immutable Log* dùng trạng thái và chính sách retention.
- **Lựa chọn ORM trong Node.js/TypeScript & Java**:
  - **Drizzle / Kysely** (*SQL-first, type-safe*): Không chạy Rust IPC binary overhead (cold start ~50 ms so với ~500 ms của Prisma), kiểm soát tốt CTE, Window Functions, complex join và stored procedure.
  - **Prisma** (*Schema-first, DX nhanh*): Tốt cho CRUD chuẩn, dễ tiếp cận với team fullstack, nhưng query phức tạp phải rơi xuống `$queryRaw` làm mất type safety.
  - **JPA / Hibernate (Spring Boot)**: Mạnh về Domain Model và Unit of Work, nhưng bắt buộc kiểm soát **N+1** (`JOIN FETCH` / `@EntityGraph`), tắt **OSIV (`spring.jpa.open-in-view: false`)** để tránh giữ kết nối DB trong suốt vòng đời HTTP request, và dùng DTO projection cho các truy vấn đọc.

---

## 4. 🔴 Caching & In-Memory Systems (Redis Deep Dive)

> Tổng hợp từ [Redis Deep Dive](/guides/redis_deep_dive) và [Redis Streams Deep Dive](/guides/redis_streams_deep_dive).

### 4.1 Kiến Trúc Nội Bộ & Cấu Trúc Dữ Liệu

- **Single-Threaded Execution + Multi-Threaded I/O (Redis 6.0+)**: Toàn bộ command thực thi tuần tự trên 1 main thread nên từng lệnh là **atomic** không cần khóa, còn việc đọc/parse socket I/O có thể chạy trên nhiều I/O threads. Hệ quả quan trọng: **một lệnh `O(N)` chậm trên tập dữ liệu lớn (như `KEYS *`, `SMEMBERS` triệu phần tử, Lua script nặng) sẽ làm treo toàn bộ Redis server**.
- **Chọn đúng cấu trúc dữ liệu**:
  - `Hash`: Lưu hồ sơ đối tượng, cập nhật lẻ từng field bằng `HSET` mà không phải serialize lại cả chuỗi JSON lớn; Redis 7.4+ hỗ trợ TTL trên từng field (`HEXPIRE`).
  - `Sorted Set (ZSet)`: Bảng xếp hạng thời gian thực, hàng đợi ưu tiên, Delayed Job Queue, và **Sliding Window Rate Limiter** (`score = timestamp`).
  - `Bitmap`: Điểm danh DAU và tự dựng Bloom Filter gọn nhẹ (10 triệu user chỉ tốn khoảng 1.25 MB RAM).
  - `HyperLogLog`: Đếm số lượng phần tử duy nhất quy mô lớn chỉ với 12 KB bộ nhớ.
  - `Streams`: Event log nhẹ hỗ trợ Consumer Group (`XADD`, `XREADGROUP`, `XACK`, `XPENDING`, `XCLAIM`).

### 4.2 Persistence, High Availability & Redis Cluster

- **Persistence**:
  - **RDB**: Chụp ảnh snapshot định kỳ qua `fork()` copy-on-write (cần dư RAM đề phòng khi workload ghi lớn), phục hồi nhanh nhưng có thể mất dữ liệu giữa hai lần snapshot.
  - **AOF (`appendfsync everysec`)**: Ghi nhật ký mọi lệnh thay đổi dữ liệu, mất tối đa khoảng 1 giây khi sập nguồn; cần cơ chế AOF rewrite để tránh file phình to.
  - **Hybrid Persistence (Redis 4.0+ — khuyến nghị Production)**: Kết hợp phần đầu RDB snapshot và phần đuôi AOF delta.
- **Sentinel vs Redis Cluster**:
  - **Master-Replica + Sentinel**: Dùng khi dữ liệu vừa 1 node RAM nhưng cần High Availability; cụm Sentinel số lẻ (tối thiểu 3) giám sát và tự động failover. Lưu ý replication mặc định là bất đồng bộ nên vẫn có cửa sổ mất dữ liệu nhỏ khi master sập đột ngột.
  - **Redis Cluster**: Chia **16,384 Hash Slots** (`CRC16(key) % 16384`) qua nhiều Master shard để mở rộng RAM và thông lượng ghi. Sử dụng **Hash Tags** dạng `{user:1001}:profile` để ép các key liên quan rơi vào cùng 1 slot mới thực thi được `MGET`/`MULTI`/Lua đa key.

### 4.3 Multi-Level Caching, 3 Thảm Họa Cache & Distributed Lock

```mermaid
flowchart LR
    REQ["App Request"] --> L1["L1 Cache (In-Process Caffeine, TTL 5-30s)"]
    L1 -->|"Miss"| L2["L2 Cache (Redis Cluster, TTL + Jitter)"]
    L2 -->|"Miss + Singleflight Lock"| DB["Primary / Read Replica DB"]
```

- **Chiến lược ghi/xóa Cache**:
  - **Cache-Aside (Lazy Loading)**: Phổ biến nhất. Khi cập nhật dữ liệu, ưu tiên **cập nhật DB trước rồi `DEL` Cache** thay vì ghi đè cache, nhằm hạn chế hai luồng ghi ngược thứ tự gây dữ liệu cũ tồn tại vĩnh viễn.
  - **Write-Through**: Ghi đồng bộ cả Cache và DB.
  - **Write-Behind (Write-Back)**: Ghi vào Cache trước rồi đẩy batch bất đồng bộ xuống DB — tối đa hóa tốc độ ghi nhưng có rủi ro mất dữ liệu nếu node cache gặp sự cố.
- **Ba thảm họa Cache và cách phòng chống**:
  1. **Cache Stampede (Thundering Herd)**: Một hot key hết hạn khiến hàng chục nghìn request cùng đánh thẳng xuống DB. → **Khắc phục**: Dùng *Distributed Lock / Singleflight* (chỉ 1 luồng truy vấn DB và nạp lại cache), hoặc *Probabilistic Early Expiration* làm mới trước khi hết hạn.
  2. **Cache Penetration**: Kẻ tấn công hoặc bug truy vấn liên tục các ID không tồn tại (`id = -999`), luôn miss cache và xuyên thẳng vào DB. → **Khắc phục**: Cache kết quả rỗng/null với TTL ngắn (30–60 giây) kết hợp **Bloom Filter** chặn sớm.
  3. **Cache Avalanche**: Hàng loạt key hết hạn cùng một thời điểm (hoặc toàn bộ cụm Redis sập) làm DB quá tải dây chuyền. → **Khắc phục**: Cộng **Random TTL Jitter** khi đặt TTL, có lớp L1 Cache và Circuit Breaker bảo vệ DB.
- **Quản trị bộ nhớ & Eviction**: Luôn đặt TTL cho mọi cache key; đặt `allkeys-lru` hoặc `allkeys-lfu` cho cụm pure cache, và tuyệt đối đặt `noeviction` nếu Redis lưu lock, session bắt buộc hoặc stream/queue.
- **Distributed Lock & Bẫy Redlock**:
  - Trên 1 instance: dùng `SET lock:key <uuid> NX PX 30000` và giải phóng khóa bằng **Lua script so sánh đúng `<uuid>` mới `DEL`** để tránh worker A bị chậm quá 30 giây quay lại xóa nhầm khóa của worker B.
  - **Cảnh báo kỹ thuật**: Khóa phân tán dựa trên TTL có thể bị xuyên thủng nếu một node bị **GC Stop-The-World** hoặc lệch đồng hồ. Với tác vụ tài chính hoặc lưu trữ đòi hỏi tính đúng đắn tuyệt đối, bắt buộc kết hợp **Fencing Token** (số thứ tự tăng đơn điệu cấp bởi DB/ZooKeeper/etcd để storage từ chối mọi yêu cầu ghi mang token cũ hơn).

---

## 5. 📨 Messaging, Event Streaming & Async Architecture

> Tổng hợp chuyên sâu từ [Message Queue, Broker, AMQP, RabbitMQ, Kafka &amp; Spring Boot](/guides/message-queue-broker-architecture-guide) và [Apache Kafka Zero to Advanced](/papers/RESEARCH_kafka_zero_to_advanced).

### 5.1 So Sánh Các Nền Tảng Messaging

| Tiêu chí                      | RabbitMQ (AMQP 0-9-1)                                                    | Apache Kafka                                                               | Redis Streams               | DB Queue (`pg-boss`)                                                      |
| ------------------------------- | ------------------------------------------------------------------------ | -------------------------------------------------------------------------- | --------------------------- | --------------------------------------------------------------------------- |
| **Bản chất**            | Message Broker dựa trên hàng đợi thông minh                        | Distributed Append-Only Commit Log                                         | Event Log lưu trên RAM    | Bảng job trong PostgreSQL (`SKIP LOCKED`)                                |
| **Giao thức**            | AMQP 0-9-1 / 1.0, MQTT, STOMP                                            | Giao thức nhị phân riêng trên TCP (zero-copy `sendfile`)            | RESP trên TCP              | SQL / PostgreSQL wire                                                       |
| **Cơ chế giao nhận**   | **Push** + ACK (xóa khỏi queue sau khi ACK)                      | **Pull** theo **Offset** (giữ log theo retention để replay) | Pull theo ID + `XACK`     | Polling `FOR UPDATE SKIP LOCKED`                                          |
| **Định tuyến**         | Rất mạnh qua Exchange (`direct`, `topic`, `fanout`, `headers`) | Ghi vào Topic → Partition (băm theo key)                                | Theo tên Stream            | Theo tên queue / bảng                                                     |
| **Thứ tự (Ordering)**   | 1 queue với 1 consumer (hoặc Consistent Hash + Single Active Consumer) | Tuyệt đối **trong phạm vi 1 Partition**                          | Trong 1 Stream              | Khó đảm bảo khi nhiều worker                                           |
| **Điểm gãy khi scale** | Tràn RAM Broker nếu Consumer chậm mà thiếu `prefetch`/limit       | Quá nhiều partition, Hot Partition, lag vượt retention                 | Giới hạn dung lượng RAM | Tranh chấp DB connection pool, IOPS và **Table Bloat / Autovacuum** |

### 5.2 Chống Dual-Write & Đạt Effectively-Once

```mermaid
flowchart LR
    API["Business Service"] -->|"1. Cùng 1 ACID Transaction"| DB[("Business Table + outbox_events")]
    DB -->|"2. CDC Debezium (WAL) hoặc Polling SKIP LOCKED"| RELAY["Outbox Relay"]
    RELAY -->|"3. Publish (acks=all, idempotence=true)"| BROKER["Kafka / RabbitMQ"]
    BROKER -->|"4. At-Least-Once"| CONSUMER["Consumer Service"]
    CONSUMER -->|"5. Cùng 1 DB Tx: Business Write + UNIQUE(event_id)"| TARGET[("Target DB + processed_events")]
```

- **Quy tắc chống mất và chống trùng**:
  - `ACK/NACK` hay `Offset Commit` chỉ bảo đảm **At-Least-Once** (Consumer có thể ghi DB thành công rồi sập ngay trước khi gửi ACK → Broker giao lại lần 2).
  - Muốn đạt **Effectively-Once**, bắt buộc phối hợp hai đầu:
    1. **Đầu gửi (Chống Dual-Write)**: Không bao giờ `db.save()` rồi gọi `broker.publish()` tách rời. Sử dụng **Transactional Outbox Pattern** ghi bảng nghiệp vụ và bảng `outbox_events` trong cùng một ACID transaction, sau đó relay qua CDC (Debezium đọc WAL) hoặc polling `SKIP LOCKED`.
    2. **Kafka Durability chuẩn vàng**: `replication.factor >= 3`, `min.insync.replicas = 2`, `unclean.leader.election.enable = false`, Producer bật `acks=all` và `enable.idempotence=true`.
    3. **Đầu nhận (Idempotent Consumer)**: Gắn `event_id` duy nhất cho mỗi sự kiện; Consumer chèn `event_id` vào bảng `processed_events` (có `UNIQUE` constraint) trong **cùng transaction** với cập nhật nghiệp vụ. Khi gặp lỗi duplicate key (`23505` ở PostgreSQL), rollback và gửi ACK ngay.

### 5.3 Xử Lý Poison Pill & Bẫy Cấu Hình Spring Boot (Tech Lead Checklist)

- **Xử lý Poison Message**:
  - **RabbitMQ**: Nhờ ACK/NACK độc lập từng message, đặt `NACK(requeue=false)` (kiểm tra `x-death` quá ngưỡng) để đẩy sang **DLQ**, không chặn các message hợp lệ phía sau.
  - **Kafka**: Không NACK riêng lẻ 1 bản ghi được; chặn ở offset lỗi sẽ gây **Head-of-Line Blocking** toàn Partition. Giải pháp: dùng chuỗi **Non-blocking Retry Topics** (`topic-retry-5s` → `topic-retry-1m` → `topic-dlt`) khi không bắt buộc thứ tự tuyệt đối, hoặc `pause()` partition kèm backoff + alert khi bắt buộc thứ tự.
- **Lỗ hổng & Cấu hình chết người trên Spring Boot**:
  - **Spring Kafka**: Tắt `enable.auto.commit=false`; bọc deserializer bằng **`ErrorHandlingDeserializer`** (nếu không `SerializationException` tại `poll()` sẽ làm consumer crash vòng lặp vô tận không vào tới `DefaultErrorHandler`); **cấm `spring.json.trusted.packages: "*"` khi bật `use.type.headers=true`** (nguy cơ RCE giả mạo `__TypeId__` — phải khóa cứng `use.type.headers=false` + `value.default.type` hoặc dùng Schema Registry); bật `CooperativeStickyAssignor` + `group.instance.id` (Static Membership) để rolling deploy trên K8s không gây bão Rebalance; hạ `max.block.ms` ở Producer để tránh treo HTTP thread 60 giây khi Kafka gặp sự cố.
  - **Spring RabbitMQ**: Bật `publisher-confirm-type: correlated` + `publisher-returns: true` + `template.mandatory: true` tránh mất message âm thầm khi không có queue đích; đặt **`default-requeue-rejected: false`** kèm DLQ (mặc định là `true` làm poison pill đốt 100% CPU!); cấm dùng `SimpleMessageConverter` mặc định (Java Deserialization RCE) mà thay bằng `Jackson2JsonMessageConverter` + `@Valid`; **tách 2 `ConnectionFactory` riêng** cho Publisher và Consumer để memory alarm trên Publisher không làm treo lây Consumer.

---

## 6. 🏛️ Kiến Trúc Phân Tán, High Scale & Consensus

> Tổng hợp từ [System Scaling &amp; Performance Guide](/guides/system-scaling-performance-guide), [Microservices 1M TPS Multi-Domain](/papers/ARCHITECTURE_microservice_1M_TPS_multi_domain), [Spring Cloud + K8s + Istio + Temporal](/papers/ANALYSIS_spring_cloud_k8s_istio_temporal_ecosystem), [Temporal Saga vs Spring Ecosystem](/papers/RESEARCH_temporal_saga_vs_spring_ecosystem), [Apache ZooKeeper](/papers/RESEARCH_apache_zookeeper) và [Alibaba Nacos Deep Dive](/papers/RESEARCH_nacos_deep_dive).

### 6.1 CAP, PACELC & Read-Your-Writes Consistency

- **CAP & PACELC**: Mạng phân tán luôn có thể xảy ra **Partition (P)**, do đó phải chọn giữa **CP** (từ chối phục vụ khi mất quorum để giữ tính nhất quán: ZooKeeper, etcd, Raft) và **AP** (tiếp tục trả dữ liệu dù có thể stale: DNS, Eureka). Ngay cả khi mạng **bình thường (Else)**, **PACELC** nhắc rằng ta vẫn phải đánh đổi giữa **Latency (L)** và **Consistency (C)** (ví dụ synchronous multi-AZ replication tăng độ trễ ghi).
- **Read-Your-Writes trong CQRS / Read Replicas**: Khi người dùng vừa tạo đơn (ghi vào PostgreSQL) rồi chuyển ngay sang màn hình danh sách (đọc từ Elasticsearch hoặc Read Replica), dữ liệu có thể chưa kịp đồng bộ. Ba chiến lược xử lý chuẩn:
  1. **Write-Through Read**: Nếu chính chủ vừa thao tác trong khoảng thời gian ngắn (ví dụ dưới 10 giây), định tuyến đọc tạm về Write DB / Primary.
  2. **Causal Version Token**: Ghi trả về `X-Version: 42`; đọc gửi kèm `X-After-Version: 42` để Read Model kiểm tra đã xử lý tới version 42 chưa (nếu chưa thì đợi ngắn hoặc fallback Write DB).
  3. **Optimistic UI**: Frontend hiển thị ngay dữ liệu từ response của thao tác ghi trong lúc Read Model hội tụ ngầm.

### 6.2 Consensus, Coordination & Chống Overlap Hệ Sinh Thái

- **ZooKeeper (ZAB Protocol) & Giới Hạn Ghi**:
  - Cụm ensemble phải có **số lẻ `2n + 1` nodes** để bầu quorum `n + 1` và chống Split-Brain.
  - **Giới hạn chí mạng**: Mọi lệnh ghi đều đi qua duy nhất 1 Leader (~5,000–10,000 writes/giây), thêm node không tăng khả năng ghi mà còn tăng độ trễ quorum. Vì vậy hệ sinh thái hiện đại đã chuyển từ ZooKeeper sang **KRaft** (Kafka 4.x) hoặc dùng **etcd/K8s** cho metadata nhỏ, **Redis** cho cache/lock tốc độ cao.
- **Ma trận chống Overlap khi triển khai Spring Boot trên Kubernetes + Istio**:
  - **Service Discovery**: Dùng **Kubernetes CoreDNS + Istio** — không chạy song song Eureka hay Nacos làm discovery để tránh xung đột sổ đăng ký. (Chỉ chọn 1 giữa Nacos hoặc Consul khi chạy trên VM/Hybrid ngoài K8s).
  - **Load Balancing**: Giao toàn quyền cho **Istio Envoy Sidecar** — tắt Spring Cloud LoadBalancer để tránh double routing.
  - **Circuit Breaker**: Kết hợp cả 2 tầng bổ trợ nhau — **Istio** xử lý cô lập ở tầng mạng (outlier detection, connection pool), **Resilience4j** xử lý fallback ở tầng nghiệp vụ.

### 6.3 Distributed Transactions: Saga Pattern & Temporal Durable Execution

- **Tại sao tránh 2PC (Two-Phase Commit)**: Là giao thức blocking giữ khóa trên nhiều DB qua coordinator, làm sụt giảm availability và không thể áp dụng qua API đối tác ngoài (ngân hàng, ví điện tử).
- **Saga Pattern**: Chia giao dịch phân tán thành chuỗi local transactions `T1 → T2 → ... → Tn`; khi bước `k` thất bại, chạy ngược chuỗi **Compensating Transactions** `C(k-1) → ... → C1`. Mọi hành động bù trừ là *semantic undo* và bắt buộc phải **idempotent + retryable**.
  - **Choreography (Kafka Events)**: Phù hợp quy trình đơn giản 2–4 bước, ít nhánh rẽ; khi quy trình dài dễ rối luồng và khó theo dõi trạng thái tổng thể.
  - **Orchestration (Temporal / Camunda)**: Có bộ điều phối tập trung, quản lý timeout, retry, compensation và lịch trình đa múi giờ minh bạch.
  - **Temporal Durable Execution**: Lưu toàn bộ **Event History** bất biến; khi worker crash và khởi động lại, Temporal replay lịch sử để khôi phục chính xác trạng thái code. **Quy tắc bắt buộc**: Code bên trong Workflow phải **Deterministic** (không sinh số ngẫu nhiên, không đọc đồng hồ hệ thống trực tiếp, không gọi I/O trực tiếp — mọi side-effect phải gói trong **Activity**).

### 6.4 Resilience Patterns & Graceful Shutdown Trên Kubernetes

- **5 Tuyến phòng thủ ổn định hệ thống**:
  1. **Timeout Everywhere**: Mọi kết nối DB, HTTP, RPC đều phải có connect timeout và read timeout — thiếu timeout là nguyên nhân số 1 gây tràn thread pool dây chuyền.
  2. **Retry + Exponential Backoff + Full Jitter**: Chỉ retry lỗi tạm thời trên thao tác **Idempotent**, luôn thêm Jitter để tránh mọi client dội lại cùng lúc.
  3. **Circuit Breaker** (`Closed` → `Open` → `Half-Open`): Ngắt mạch tức thì khi downstream lỗi vượt ngưỡng.
  4. **Bulkhead**: Tách biệt thread pool và connection pool theo từng downstream để sự cố của 1 đối tác không kéo sập toàn service.
  5. **Rate Limiting & Load Shedding**: Token Bucket (cho phép burst), Leaky Bucket (làm mượt tốc độ), Sliding Window (Redis ZSet/Lua); khi quá tải cực đoan phải từ chối sớm request độ ưu tiên thấp (`429`/`503`).
- **Quy trình Graceful Shutdown (K8s + Istio + Spring Boot)**:
  - `t = 0s`: K8s gửi `SIGTERM` đồng thời chạy `preStop` hook (`sleep 10s`) để Istio/kube-proxy kịp gỡ IP Pod khỏi danh sách endpoints.
  - `t = 10s`: Spring Boot (`server.shutdown=graceful`) ngừng nhận kết nối mới, chờ tối đa `timeout-per-shutdown-phase` (ví dụ 30s) để xử lý xong các **in-flight requests** và đóng Kafka consumer/DB pool sạch sẽ trước khi `terminationGracePeriodSeconds` hết hạn.

### 6.5 Performance Engineering & Lộ Trình Scale 10K → 1B Users

- **Phân biệt Metrics**: `1 RPS` (HTTP request) có thể sinh ra `3 QPS` (DB query) + `2 OPS` (Cache), nhưng chỉ hoàn thành `1 TPS` (giao dịch nghiệp vụ đầu-cuối).
- **Tại sao Average đánh lừa — Latency Percentiles**: Giá trị trung bình che giấu nhóm outlier nghiêm trọng. Nếu `P99 = 2 giây` trên 10 triệu user, nghĩa là có **100,000 người dùng** đang chịu trải nghiệm chậm 2 giây (Amazon ghi nhận tăng 100 ms độ trễ làm giảm 1% doanh thu).
- **Con số tham chiếu cần nhớ**: L1 cache `0.5 ns` | RAM `100 ns` | Same-DC RTT `0.5 ms` | Redis GET `0.1–0.5 ms` | Indexed DB query `1–5 ms` | Cross-region API `50–300 ms` | DNS + TLS handshake `70–270 ms`.
- **Scaling Roadmap**:
  - **10K–100K Users**: **Modular Monolith** sạch sẽ + 1 DB tối ưu index + Redis Cache + CDN. Chưa tách Microservices để tránh chi phí phân tán sớm.
  - **500K–1M Users**: Stateless app auto-scale sau Load Balancer, Read Replicas cho DB, Message Queue cho tác vụ nền, Multi-AZ.
  - **10M Users**: Microservices theo Bounded Context, CQRS + Kafka, Sharding/Partitioning DB, Multi-level Cache (L1 + L2).
  - **100M–1B Users**: Multi-region Active-Active, Geo-DNS/Anycast, Edge Compute, **Cell-based Architecture** (cô lập blast radius theo từng cell).
- **Công thức Capacity Planning**: `Required Capacity = Peak_RPS × Safety_Factor (2x) × Growth_Factor (1.5x)`.

---

## 7. 🌐 Networking, Protocols & API Design

### 7.1 Transport & Load Balancing

- **DNS → TCP → TLS 1.3 → HTTP/2 & HTTP/3**:
  - **TCP** cần 3-way handshake; khi chạy **HTTP/2** (multiplexing nhiều stream trên 1 TCP connection), việc mất 1 gói tin TCP sẽ chặn toàn bộ stream còn lại (*TCP Head-of-Line Blocking*).
  - **HTTP/3 (QUIC trên UDP)** tích hợp sẵn **TLS 1.3** (1-RTT, hoặc 0-RTT — lưu ý 0-RTT dễ bị replay attack nếu dùng cho API ghi không idempotent), tách độc lập từng stream để triệt tiêu TCP HoL Blocking trên mạng di động.
- **L4 vs L7 Load Balancer**:
  - **L4 (TCP/UDP)**: Định tuyến theo IP/Port, không giải mã TLS, hiệu năng cực cao.
  - **L7 (HTTP/gRPC)**: Terminate TLS, đọc path/header/cookie để thực hiện Canary Routing, Auth, Rate Limiting và nén dữ liệu. Kiến trúc chuẩn thường đặt L4 ở lớp ngoài cùng dẫn vào L7 Ingress/API Gateway bên trong.

### 7.2 API Paradigms, Chuẩn Lỗi RFC 7807 & Zero-Downtime Evolution

| Kiểu API                          | Ưu điểm nổi bật                                                                                          | Bẫy & Rủi ro                                                                                 | Trường hợp sử dụng tối ưu                                                              |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------- |
| **REST (JSON)**              | Phổ biến, tận dụng HTTP caching, dễ debug và tích hợp                                                 | Over/under-fetching, không hỗ trợ streaming 2 chiều                                        | Public API, tích hợp đối tác, CRUD chuẩn                                                |
| **gRPC (HTTP/2 + Protobuf)** | Payload nhị phân rất nhỏ, hợp đồng chặt chẽ, streaming 2 chiều                                      | Browser không gọi trực tiếp được (cần proxy)                                           | Giao tiếp nội bộ giữa các Microservices                                                  |
| **GraphQL**                  | Client lấy đúng trường cần (đạt ISP), gom nhiều nguồn                                               | Nguy cơ N+1 (phải dùng DataLoader), query lồng sâu gây DoS                               | BFF cho nhiều nền tảng Web/Mobile có nhu cầu field khác nhau                            |
| **SSE vs WebSocket**         | **SSE**: 1 chiều Server → Client trên HTTP chuẩn, tự reconnect; **WS**: 2 chiều full-duplex | WebSocket stateful giữ kết nối dài gây khó scale & cần PubSub đồng bộ giữa các pod | **SSE**: AI token streaming, thông báo; **WS**: Chat, game, bảng giá realtime |

- **Chuẩn phản hồi lỗi RFC 7807 (`ProblemDetail`)**:
  - Tập trung xử lý lỗi tại **1 `@ControllerAdvice` duy nhất**, ánh xạ các lớp con của `BusinessException` về đúng HTTP status (`400`, `403`, `404`, `409`, `422`, `500`), trả chuẩn `ProblemDetail` (`type`, `title`, `status`, `detail`, `instance` + mã lỗi/field errors) và tuyệt đối không lộ stack trace hay tên bảng DB ra ngoài.
- **Zero-Downtime API & Schema Evolution (Expand-and-Contract)**:
  1. *Expand*: Thêm cột nullable hoặc field mới tương thích ngược.
  2. *Migrate*: Deploy code mới hỗ trợ đọc/ghi song song cả format cũ và mới, tiến hành backfill dữ liệu.
  3. *Contract*: Chuyển toàn bộ client sang contract mới (gắn header `Sunset` cảnh báo khai tử bản cũ) rồi mới xóa cột/endpoint cũ.

---

## 8. 🛡️ Security Engineering & Defense-in-Depth

> Tổng hợp từ [Phòng Thủ Chống REA — 6 Layer Defense](/guides/rea-research/anti-rea-defense-guide) và chuẩn bảo mật API/Logging doanh nghiệp.

### 8.1 Authentication, Session & Token Lifecycle

- **OAuth 2.0 + OIDC + JWT**:
  - SPA/Mobile dùng **Authorization Code + PKCE** kèm `state` chống CSRF và so khớp chính xác `redirect_uri`. Giao tiếp Server-to-Server dùng **Client Credentials** kết hợp **mTLS** / IP allowlist / chữ ký HMAC.
  - Ký JWT bằng thuật toán bất đối xứng (**RS256/ES256**), **cấm `alg: none`**, kiểm tra đầy đủ các claim `iss`, `aud`, `exp`, `nbf`, `jti`.
  - **Access Token ngắn hạn (5–15 phút)** đi kèm **Refresh Token Rotation**: mỗi lần refresh phải cấp refresh token mới và hủy token cũ; nếu phát hiện token cũ bị dùng lại (**Reuse Detection**) thì lập tức thu hồi toàn bộ chuỗi phiên đăng nhập của user đó.
  - **Token Revocation**: Dùng Redis lưu danh sách `jti` bị thu hồi hoặc tăng `token_version` khi user logout, đổi mật khẩu, thay đổi quyền hoặc bị khóa tài khoản.
  - **Cookie vs `localStorage`**: Lưu token nhạy cảm trong cookie **`HttpOnly; Secure; SameSite=Strict`** để chặn XSS đánh cắp token qua JavaScript; bảo vệ Session Fixation bằng cách **tạo mới Session ID (tối thiểu 128-bit) sau khi login**; lưu ý quy định idle timeout khắt khe cho hệ thống tài chính/ngân hàng (ví dụ 180 giây theo chuẩn hệ thống ngân hàng).

### 8.2 Authorization (Chống IDOR/BOLA) & Input Hygiene

- **Chống IDOR / BOLA**:
  - Dùng **UUID** thay cho ID số tự tăng (tránh bị quét tuần tự `/orders/1001`, `1002`), ưu tiên endpoint ngữ cảnh `/me/orders`.
  - **Bắt buộc xác thực quyền sở hữu ở tầng Service/DB trên server** (`@PreAuthorize` + điều kiện `WHERE id = ? AND owner_id = ?`), không bao giờ phó mặc hoàn toàn cho API Gateway.
- **Vệ sinh Input & Security Headers**:
  - 100% Parameterized Queries chống SQL Injection; CSP chặt chẽ (tránh `unsafe-inline`) + output encoding chống XSS; nghiêm cấm truyền token/password/PII qua query string (vì sẽ lọt vào access log của proxy/CDN).
  - Bắt buộc trả các header bảo mật (`Strict-Transport-Security`, `Content-Security-Policy`, `X-Frame-Options`, `X-Content-Type-Options: nosniff`, `Referrer-Policy`) và **gỡ bỏ `Server`, `X-Powered-By`**.

### 8.3 Cryptography, Data Masking & 6 Lớp Phòng Thủ Chống REA

- **Mã hóa**: **TLS 1.2/1.3** trên đường truyền ngoài, **mTLS** giữa các microservice bên trong Mesh; mã hóa dữ liệu tầng ứng dụng bằng **AES-256-GCM** và **Envelope Encryption** qua KMS/HSM; băm mật khẩu bằng **Argon2id** hoặc **bcrypt**.
- **Data Masking bắt buộc trước khi ghi log hoặc đẩy sang Kafka/ELK**: Che toàn phần `password`/`otp`/`cvv` (`***MASKED***`), chỉ giữ 4 số đầu + 4 số cuối cho số thẻ PAN, giữ tối đa 8 ký tự đầu của token, che email/SĐT/CCCD bằng utility tập trung.
- **Mô hình 6 Layer Defense-in-Depth chống Reverse Engineering & Automation (REA)**:
  1. *API Hardening*: Rate limit đa chiều (IP + User), Request Signing (HMAC + Nonce + Timestamp chống replay).
  2. *Client-Side Protection*: Gỡ source maps trên production, tách bundle, obfuscation logic phụ (vẫn giữ nguyên tắc: **không bao giờ đặt ranh giới bảo mật ở Frontend**).
  3. *Anti-Bot*: Behavioral analysis, fingerprinting, kích hoạt CAPTCHA server-side sau N lần thất bại (ví dụ 5 lần).
  4. *Runtime Hardening*: Chống hook/debug trên mobile (SSL Pinning, phát hiện Root/Jailbreak).
  5. *Crypto Defense*: Mã hóa payload nhạy cảm và xoay vòng khóa định kỳ.
  6. *Monitoring & Incident Response*: Cảnh báo tức thì khi bùng nổ scraping, credential stuffing hoặc khóa tài khoản hàng loạt.

---

## 9. ☁️ Cloud-Native, Kubernetes, CI/CD, Observability & SRE

### 9.1 Kubernetes Internals & Production Traps

- **Phân biệt 3 loại Probe và bẫy tự sát dây chuyền**:
  - `startupProbe`: Bảo vệ ứng dụng khởi động chậm (như Spring Boot) khỏi bị kubelet kill quá sớm.
  - `readinessProbe`: Quyết định Pod **có được nhận traffic** từ Kubernetes Service hay không — đây mới là nơi kiểm tra kết nối DB/Redis/Broker.
  - `livenessProbe`: Quyết định Pod **có bị kill và khởi động lại** hay không. **Bẫy chết người**: Gắn kiểm tra DB/Redis vào `livenessProbe` khiến khi DB chậm 5 giây, toàn bộ Pod bị restart đồng loạt, mất sạch L1 Cache và tạo bão reconnect đánh sập DB hoàn toàn.
- **CPU Limit & Throttling**: Đặt `memory limit = request` (Guaranteed QoS) cho service lõi để tránh bị OOMKill bất ngờ, nhưng tránh đặt `cpu limit` quá bó hẹp gây **Linux CFS CPU throttling**, làm P99 latency nhảy vọt dù CPU trung bình thấp. Kết hợp `PodDisruptionBudget` (PDB) và Anti-Affinity phân tán pod qua nhiều node/AZ.

### 9.2 Chiến Lược Release Zero-Downtime

| Chiến lược            | Cơ chế triển khai                                                             | Ưu điểm                                        | Điều kiện & Đánh đổi                                                   |
| ------------------------ | -------------------------------------------------------------------------------- | ------------------------------------------------- | ----------------------------------------------------------------------------- |
| **Rolling Update** | Thay cuốn chiếu từng nhóm pod                                                | Tiết kiệm compute, mặc định K8s              | Hai phiên bản chạy song song → DB & API bắt buộc tương thích ngược |
| **Blue-Green**     | Dựng môi trường mới song song, chuyển LB một lượt                       | Rollback tức thì bằng đổi route              | Tốn gấp đôi hạ tầng lúc deploy                                         |
| **Canary Release** | Điều hướng dần 1% → 5% → 25% → 100% qua Istio                            | Giới hạn bán kính ảnh hưởng (blast radius) | Đòi hỏi metrics và cảnh báo theo từng version                          |
| **Feature Flags**  | Tách rời **Deploy** (đẩy code) khỏi **Release** (bật cho user) | Tắt tính năng lỗi ngay không cần redeploy   | Cần kỷ luật xóa flag cũ để tránh nợ kỹ thuật                       |

### 9.3 Observability (3 Trụ Cột) & Quản Trị Độ Tin Cậy (SRE)

- **3 Trụ cột Observability**:
  1. **Metrics** (Prometheus + Grafana): Theo dõi **Four Golden Signals** (Latency tách success/error, Traffic, Errors, Saturation), **RED Method** cho services (Rate, Errors, Duration) và **USE Method** cho hạ tầng (Utilization, Saturation, Errors).
  2. **Structured Logging** (JSON qua SLF4J + Logback): Chuẩn hóa `timestamp`, `level`, `traceId`, `spanId`, gắn `userId`/`requestId` qua **MDC** (bắt buộc truyền MDC qua ranh giới `@Async` / `CompletableFuture` bằng `TaskDecorator` và clear sau request). Cấm `System.out.println` và cấm bật `DEBUG` toàn cục trên production.
  3. **Distributed Tracing** (OpenTelemetry → Jaeger/Tempo): Lan truyền `traceparent` xuyên suốt HTTP, gRPC, Kafka và RabbitMQ headers để nhìn toàn cảnh nút thắt cổ chai.
- **SLI / SLO / SLA & Error Budget**:
  - **SLI** là số đo thực tế (ví dụ 99.94% request dưới 300 ms và không lỗi 5xx).
  - **SLO** là cam kết mục tiêu nội bộ (ví dụ 99.9% mỗi tháng → **Error Budget = 0.1% ≈ 43.2 phút**).
  - **SLA** là cam kết hợp đồng với khách hàng (thường thoáng hơn SLO, ví dụ 99.5%, để đội ngũ kịp hành động trước khi vi phạm hợp đồng). Khi hết Error Budget → tạm dừng ra mắt tính năng mới, tập trung hoàn toàn vào độ ổn định.
- **Blameless Postmortem**: Phân tích **5 Whys** tập trung vào lỗ hổng hệ thống và quy trình (thay vì đổ lỗi cá nhân), chốt Action Items có người phụ trách và thời hạn cụ thể.

---

## 10. 🎯 Testing Strategy, Frontend, Realtime & AI/RAG Architecture

> Tổng hợp từ [React Fiber vs Zustand vs TanStack Query](/papers/RESEARCH_react_fiber_zustand_tanstack_query), [WebRTC Deep Dive](/guides/realtime/webrtc_deep_dive), [SDP/ICE/STUN/TURN](/guides/realtime/sdp_ice_stun_turn_architectures), [OT vs CRDT](/guides/realtime/ot_crdt_deep_dive), [AI Agent Frameworks](/guides/ai-research/ai_agent_frameworks_deep_dive), [RAG Implementation](/guides/rag_database_implementation_guide) và [RAG &amp; KAG Evaluation](/guides/rag_kag_evaluation_guide).

### 10.1 Chiến Lược Kiểm Thử Toàn Diện

- **Testing Pyramid thực chiến**:
  1. **Unit Tests (< 100 ms)**: Kiểm thử logic thuần túy, happy path và edge cases; dùng JUnit 5 + AssertJ + `@MockitoBean` (Spring Boot 4.x); kiểm tra **hành vi** chứ không test hàm private.
  2. **Test Slices**: `@WebMvcTest` (controller/validation/security), `@DataJpaTest` (query/repository), `@JsonTest` — nhanh hơn nhiều so với dựng toàn bộ context `@SpringBootTest`.
  3. **Integration Tests với Testcontainers**: Chạy PostgreSQL, Redis, Kafka thật trong Docker qua `@ServiceConnection` — **không dùng H2 giả lập PostgreSQL** vì khác biệt lớn về dialect, JSONB, index và cơ chế khóa.
  4. **ArchUnit**: Tự động kiểm tra quy tắc phụ thuộc giữa các layer (Domain không được chạm Infrastructure, không field injection) ngay trong CI.
  5. **E2E (Playwright)** & **Performance/Chaos Testing (k6)**: Kiểm thử luồng UI thực tế trên trình duyệt kèm console/network checks; chạy Load, Stress, Soak (tìm memory/pool leak dài hạn), Spike và Chaos tests định kỳ.

### 10.2 Modern Frontend Architecture (React 18/19+)

- **Phân tách 3 lớp rõ ràng** ([chi tiết](/papers/RESEARCH_react_fiber_zustand_tanstack_query)):
  - **React Fiber**: Engine điều phối rendering dạng cây linked-list có khả năng tạm dừng/chia nhỏ công việc theo độ ưu tiên (`useTransition`, `useDeferredValue`, `Suspense`) để giữ giao diện phản hồi mượt khi render nặng.
  - **TanStack Query (Server State)**: Quản lý dữ liệu từ API với caching, deduplication, background refetch theo mô hình **Stale-While-Revalidate** và optimistic updates. Tránh sai lầm đưa toàn bộ dữ liệu API vào Zustand/Redux store.
  - **Zustand (Client/UI State)**: Quản lý trạng thái đồng bộ thuần giao diện (modal, bộ lọc tạm, multi-step wizard, theme) với selector tối giản re-render.

### 10.3 Realtime Streaming (WebRTC) & Cộng Tác Phân Tán (OT vs CRDT)

- **WebRTC & NAT Traversal** ([WebRTC](/guides/realtime/webrtc_deep_dive) · [SDP/ICE/STUN/TURN](/guides/realtime/sdp_ice_stun_turn_architectures)):
  - **SDP** trao đổi cấu hình codec, `ice-ufrag`/`ice-pwd`, DTLS SHA-256 fingerprint (chống nghe lén MITM qua Signaling Server) và `BUNDLE` gộp nhiều stream vào 1 transport.
  - **ICE + STUN + TURN**: Tìm kết nối trực tiếp qua Host/Server-Reflexive (**STUN**) và dự phòng chuyển tiếp qua **TURN** khi hai đầu nằm sau Symmetric NAT hoặc tường lửa doanh nghiệp (lưu ý TURN tiêu tốn nhiều băng thông server).
  - **Topology**: *Mesh* (dưới 4 người), **SFU (`mediasoup`/LiveKit — chuẩn Production cho họp nhóm đông người vì server chỉ chuyển tiếp RTP packet, không giải mã/trộn video)**, *MCU* (server trộn video tốn CPU rất lớn).
- **OT vs CRDT** ([chi tiết](/guides/realtime/ot_crdt_deep_dive)):
  - **OT (Operational Transformation — Google Docs)**: Biến đổi thao tác khi đụng độ; cần máy chủ trung tâm đóng vai trò trọng tài sắp thứ tự (chỉ cần tính chất `TP1`), tiết kiệm bộ nhớ hơn.
  - **CRDT (Yjs, Automerge — Figma/Local-first)**: Cấu trúc dữ liệu toán học tự hội tụ (*Commutative, Associative, Idempotent*) không cần máy chủ trung tâm, hỗ trợ làm việc offline và P2P rất mạnh nhưng tốn RAM hơn cho metadata và tombstone.

### 10.4 AI Agent, RAG & KAG Architecture

- **Phân tầng hệ sinh thái AI Agent** ([chi tiết](/guides/ai-research/ai_agent_frameworks_deep_dive)): *LangChain* (bộ công cụ & LCEL), *LangGraph* (stateful graph runtime, checkpointing, human-in-the-loop), *LlamaIndex* (data ingestion & indexing), *CrewAI* (điều phối đa agent theo vai trò).
- **Pipeline RAG Production** ([chi tiết](/guides/rag_database_implementation_guide)): Chunking có ngữ cảnh → **Hybrid Search** (Dense vector trên HNSW của pgvector/Qdrant/Milvus + Sparse lexical BM25) → Trộn điểm (**RRF/WRRF**) → **Cross-Encoder Reranking** → Guardrails trước khi sinh câu trả lời.
- **RAG vs KAG (Knowledge-Augmented Generation)** ([chi tiết](/guides/rag_kag_evaluation_guide)): Khi câu hỏi đòi hỏi **suy luận đa bước (multi-hop)** qua nhiều thực thể liên kết (luật, y tế, tài chính, social fraud), **KAG / GraphRAG** kết hợp Knowledge Graph (Neo4j/OpenSPG) vượt trội so với tìm kiếm vector phẳng.
- **Đánh giá tách tầng (RAGAS)**: Tách bạch *Retrieval* (**Context Precision**, **Context Recall**, `MRR`, `NDCG@K`) và *Generation* (**Faithfulness** — chống hallucination, **Answer Relevance**, **Answer Correctness**).

---

## 11. 👔 Technical Leadership, System Design Process & Decision-Making

> Senior Engineer giỏi xây hệ thống chạy tốt; **Technical Lead** giúp cả tập thể đưa ra quyết định đúng, kiểm soát bán kính rủi ro và gắn kết kỹ thuật với mục tiêu kinh doanh.

### 11.1 Quy Trình 4 Bước Giải Bài Toán System Design (45 Phút)

1. **Làm rõ bài toán & Ràng buộc (5 phút)**: Chốt 3–4 luồng chức năng cốt lõi; hỏi rõ DAU/MAU, Peak RPS (hệ số đỉnh 2–3x), tỉ lệ Đọc:Ghi, mục tiêu độ trễ P95/P99, yêu cầu Consistency vs Availability và tuân thủ dữ liệu (PII/PCI-DSS).
2. **Ước lượng quy mô — Back-of-the-Envelope (5 phút)**: Quy đổi nhanh `1 ngày ≈ 86,400 giây ≈ 10^5 giây` (nên 1 triệu request/ngày chỉ khoảng 12 RPS trung bình); `1 KB × 1 triệu bản ghi = 1 GB`. Tính sơ bộ băng thông, dung lượng lưu trữ 3–5 năm, lượng RAM cache nóng và số lượng DB/App node.
3. **High-Level Design (10–15 phút)**: Phác thảo luồng từ Client → CDN/WAF → API Gateway → Domain Services → Event Backbone → Data Tier; chốt API contract chính và lựa chọn SQL/NoSQL có lý do.
4. **Deep Dive điểm nghẽn & Trade-offs (15–20 phút)**: Chủ động phân tích trước các nút thắt: Shard Key & Hot Key, Cache Stampede, Dual-Write & Transactional Outbox, Idempotency, Timeout/Circuit Breaker, Graceful Shutdown và Observability.

### 11.2 Văn Hóa Tài Liệu: RFC & ADR

- **RFC (Request for Comments)**: Viết trước khi triển khai thay đổi kiến trúc lớn để thu thập phản biện đa chiều, giảm chi phí sửa sai thiết kế từ 10x xuống 1x.
- **ADR (Architecture Decision Record)**: Ghi chép ngắn gọn (1–2 trang) trong repo theo cấu trúc **Context → Options Considered → Decision → Trade-offs & Consequences → Reversibility (Exit Cost)**. Tham khảo cách phản biện đa góc nhìn trong [Drizzle vs Prisma Verdict](/guides/orm_drizzle_vs_prisma_verdict) và [ZooKeeper 1B TPS Multi-Agent Analysis](/papers/ANALYSIS_zookeeper_spring_ecosystem_1B_TPS).

### 11.3 Quản Trị Technical Debt, Build vs Buy & Code Review

- **Quản trị Tech Debt (Martin Fowler Quadrant)**: Chấp nhận có kiểm soát (*Deliberate & Prudent*) khi cần kịp mốc kinh doanh quan trọng nhưng bắt buộc có ticket và lịch trả nợ cụ thể; kiên quyết chặn nợ cẩu thả (*Inadvertent & Reckless*) qua chuẩn hóa và Code Review.
- **Build vs Buy**: Chỉ **Build** những gì tạo ra **lợi thế cạnh tranh cốt lõi**; ưu tiên **Buy hoặc dùng giải pháp mã nguồn mở trưởng thành** cho hạ tầng phổ thông (IAM/Keycloak, Payment Gateway, Workflow Temporal, Observability) sau khi tính đủ **Tổng Chi Phí Sở Hữu (TCO)** gồm công bảo trì và trực sự cố.
- **Thứ tự ưu tiên khi Code Review của Tech Lead**:

  1. Đúng nghiệp vụ và xử lý đủ edge cases.
  2. An toàn dữ liệu (Race condition, Transaction boundary, Idempotency).
  3. Bảo mật (IDOR/BOLA, Injection, Deserialization, Masking log).
  4. Hiệu năng (N+1 query, thiếu Index, query không giới hạn).
  5. Kiến trúc và khả năng bảo trì (SOLID, ranh giới layer).
  6. Formatting/Style (giao hoàn toàn cho linter tự động!).

  - Luôn giải thích lý do đằng sau góp ý và phân biệt rạch ròi giữa `Blocking` (bắt buộc sửa) và `Nit` (góp ý nhẹ).

### 11.4 Căn Chỉnh Với Business & Chỉ Huy Sự Cố (Incident Command)

- **Giao tiếp bằng Business Impact**: Quy đổi vấn đề kỹ thuật sang thời gian xử lý thủ công, tỷ lệ đơn lỗi, rủi ro SLA hoặc chi phí cloud thay vì dùng thuần thuật ngữ kỹ thuật.
- **Nguyên tắc War Room**: **Mitigate (Khôi phục dịch vụ) trước, Root Cause (Tìm gốc rễ) sau** — rollback bản deploy gần nhất, kích hoạt feature flag tắt phần lỗi, cô lập tenant gây bão. Thông báo định kỳ cho các bên liên quan theo đúng 3 ý: *Ảnh hưởng hiện tại là gì? Đang làm gì để giảm thiểu? Mốc cập nhật tiếp theo là lúc nào?*

---

## 12. 🎤 Ngân Hàng 25 Câu Hỏi Phỏng Vấn Senior / Technical Lead & Cheat Sheet

### 12.1 Nhóm A — Database, Caching & High Concurrency

1. **Q1. Xử lý bài toán Flash Sale trừ tồn kho 10,000 request/giây vào cùng 1 SKU mà không âm kho (`oversell`) và không sập DB?**
   - *Bẫy*: Nói "bọc `@Transactional` ở tầng Service rồi đọc số lượng ra kiểm tra" (ở mức `READ_COMMITTED` mặc định vẫn âm kho hàng loạt).
   - *Hướng trả lời Tech Lead*: Chặn spike ngoài biên bằng Rate Limit / Waiting Room; xử lý trừ kho atomic bằng **Redis Lua script** (hoặc chia kho thành nhiều bucket `sku:1:bucket_0..9` giảm hotspot) rồi đẩy lệnh tạo đơn qua Kafka/Outbox xuống DB; hoặc ở PostgreSQL thực hiện 1 câu lệnh atomic `UPDATE inventory SET qty = qty - :n WHERE sku_id = :id AND qty >= :n RETURNING qty`.
2. **Q2. Tại sao truy vấn `ORDER BY created_at DESC LIMIT 20 OFFSET 1000000` chậm dần đều và tối ưu thế nào?**
   - *Hướng trả lời*: `OFFSET` bắt DB quét và bỏ qua hơn 1 triệu dòng đầu (`O(N)`). Chuyển sang **Cursor/Keyset Pagination** dùng điều kiện `(created_at, id) < (:ts, :id)` kết hợp composite index `(created_at DESC, id DESC)` để giữ độ phức tạp `O(log N)` ổn định. Đánh đổi là UI dùng Load More / Next-Prev thay vì nhảy trang tùy ý.
3. **Q3. Cache-Aside khi sửa DB xong nên Update Cache hay Delete Cache? Có còn Race Condition không?**
   - *Hướng trả lời*: Ưu tiên **Update DB trước rồi `DEL` Cache** để tránh hai luồng cập nhật đè nhau tạo stale data lâu dài. Trong trường hợp cực hiếm (luồng đọc miss DB trước khi luồng ghi sửa xong, rồi ghi đè giá trị cũ lại vào cache), có thể đặt TTL hợp lý, áp dụng Delayed Double Delete hoặc đồng bộ cache qua **CDC Debezium** đọc WAL.
4. **Q4. Phân biệt nhanh Cache Stampede, Cache Penetration và Cache Avalanche?**
   - *Hướng trả lời*: *Stampede* là 1 hot key hết hạn khiến hàng nghìn request đánh vào DB (chặn bằng Singleflight/Mutex Lock hoặc làm mới sớm theo xác suất); *Penetration* là truy vấn key không tồn tại xuyên thủng cache (chặn bằng Bloom Filter và cache null ngắn); *Avalanche* là hàng loạt key hết hạn cùng lúc hoặc cụm cache sập (chặn bằng Random TTL Jitter, L1 cache và Circuit Breaker).
5. **Q5. Dùng PostgreSQL (`SELECT ... FOR UPDATE SKIP LOCKED` / `pg-boss`) làm hàng đợi công việc sẽ gãy ở đâu khi scale?**
   - *Hướng trả lời*: Tốt cho MVP và quy mô vừa nhờ tận dụng ACID transaction sẵn có và không cần thêm hạ tầng; nhưng khi tải lớn sẽ gãy ở 4 điểm: tranh chấp DB connection pool/IOPS với luồng OLTP chính, **Table Bloat và quá tải Autovacuum** do insert/update/delete liên tục, tốn CPU polling, và thiếu tính năng replay/fan-out như Kafka.

### 12.2 Nhóm B — Messaging, Kafka, RabbitMQ & Distributed Systems

6. **Q6. Giải quyết bài toán Dual-Write (lưu DB và phát event sang Kafka/RabbitMQ) như thế nào?**
   - *Bẫy*: Gửi message bên trong DB transaction rồi catch exception rollback (vẫn sai lệch nếu gửi message thành công nhưng bước `COMMIT` DB bị crash/timeout).
   - *Hướng trả lời*: Dùng **Transactional Outbox Pattern** (ghi nghiệp vụ và `outbox_events` trong cùng 1 ACID transaction) kết hợp Outbox Relay (`SKIP LOCKED` hoặc **CDC Debezium**) và **Idempotent Consumer** ở đầu nhận.
7. **Q7. Consumer xử lý xong nghiệp vụ nhưng mất mạng trước khi gửi ACK hoặc commit Offset. Làm sao chống chạy trùng?**
   - *Hướng trả lời*: Phân biệt giao vận *At-Least-Once* và xử lý *Idempotent*. Gắn `event_id` duy nhất cho sự kiện; tại Consumer thực hiện ghi nghiệp vụ và `INSERT INTO processed_events(event_id)` (có `UNIQUE` constraint) trong **cùng 1 DB transaction**. Nếu gặp lỗi trùng khóa (`23505`), rollback và gửi ACK ngay.
8. **Q8. Làm sao chạy song song nhiều Kafka Consumer mà vẫn giữ đúng thứ tự sự kiện theo từng `orderId` / `studentId`?**
   - *Hướng trả lời*: Đặt `orderId` hoặc `studentId` làm **Partition Key** để mọi sự kiện của cùng thực thể rơi vào đúng 1 Partition, nơi chỉ có tối đa 1 Consumer trong Consumer Group đọc tuần tự. Lưu ý chọn trước số Partition hợp lý và đề phòng **Hot Partition / Data Skew**.
9. **Q9. Cơ chế xử lý Poison Message giữa RabbitMQ và Kafka khác nhau ra sao?**
   - *Hướng trả lời*: RabbitMQ hỗ trợ ACK/NACK từng message độc lập → chỉ cần `NACK(requeue=false)` (Spring: `default-requeue-rejected=false`) đưa sang DLQ. Kafka đọc tuần tự theo offset nên dừng lại sẽ gây **Head-of-Line Blocking** toàn Partition → dùng chuỗi **Non-blocking Retry Topics** (`retry-5s` → `retry-1m` → `dlt`) hoặc `pause()` partition kèm alert nếu bắt buộc thứ tự tuyệt đối.
10. **Q10. Tại sao đã cấu hình `DefaultErrorHandler` + DLQ trong Spring Kafka mà gặp JSON hỏng vẫn crash loop vô tận?**
    - *Hướng trả lời*: Do `JsonDeserializer` chạy ở bước `poll()` trước khi bản ghi vào tới listener container. Phải bọc deserializer bằng **`ErrorHandlingDeserializer`** để gắn ngoại lệ vào header cho `DefaultErrorHandler` chuyển tới `DeadLetterPublishingRecoverer`.
11. **Q11. Vì sao Spring Boot RabbitMQ bị mất message âm thầm khi gửi hoặc treo toàn bộ Consumer dù queue báo Ready = 0?**
    - *Hướng trả lời*: Mất ở Publisher do thiếu `publisher-confirm-type: correlated` kết hợp `publisher-returns: true` và `mandatory: true`. Treo Consumer do dùng `AcknowledgeMode.MANUAL` nhưng quên ACK/NACK trong nhánh `catch` (làm đầy `prefetch` toàn bộ ở trạng thái `Unacked`), hoặc dùng chung 1 TCP Connection cho cả Publisher và Consumer khiến memory alarm làm khóa cả hai → phải tách 2 `ConnectionFactory`.
12. **Q12. Rolling deploy service Spring Boot Kafka trên K8s tải cao làm sao tránh bão Rebalance và treo HTTP thread?**
    - *Hướng trả lời*: Bật **`CooperativeStickyAssignor`** và **Static Group Membership** (`group.instance.id` theo pod StatefulSet) kết hợp Graceful Shutdown; ở Producer hạ `max.block.ms`, bật nén `lz4`/`zstd` + `linger.ms` hoặc dùng Outbox; ở Consumer dùng Batch Listener + `JdbcTemplate.batchUpdate`.
13. **Q13. Khi nào chọn Temporal Saga thay cho Choreography qua Kafka hay 2PC?**
    - *Hướng trả lời*: Tránh 2PC vì blocking và không hỗ trợ API ngoài. Dùng Choreography cho flow ngắn 2–4 bước; dùng **Temporal Orchestration** khi flow dài, nhiều nhánh rẽ/compensation, có timer hoặc human-in-the-loop, với kỷ luật viết Workflow code deterministic và đẩy I/O vào Activity.
14. **Q14. Trong mô hình CQRS (Write PostgreSQL, Read Elasticsearch), user vừa tạo đơn xong bấm xem danh sách không thấy đơn đâu. Xử lý thế nào?**
    - *Hướng trả lời*: Đây là bài toán **Read-Your-Writes Consistency**. Áp dụng 1 trong 3 cách: đọc tạm từ Write DB nếu vừa tạo trong khoảng thời gian ngắn (< 10 giây); dùng Causal Version Token kiểm tra Read Model đã xử lý tới version mới chưa; hoặc Optimistic UI hiển thị ngay từ phản hồi của lệnh tạo.

### 12.3 Nhóm C — Architecture, Cloud-Native, Security, Frontend/AI & Leadership

15. **Q15. Bẫy dùng ZooKeeper cho hệ thống high-write và bẫy cấu hình chồng chéo Spring Cloud + K8s + Istio là gì?**
    - *Hướng trả lời*: ZooKeeper là hệ CP single-leader (~5K–10K writes/s) không scale được chiều ngang cho tác vụ ghi nhiều. Khi chạy trên K8s + Istio, bỏ Eureka/Nacos discovery và bỏ Spring Cloud LoadBalancer để tránh double routing; giao DNS/mTLS/LB cho K8s + Istio, giữ Redis cho cache/lock và Temporal cho Saga.
16. **Q16. Tại sao đưa kiểm tra DB/Redis vào `livenessProbe` trên Kubernetes là sai lầm nghiêm trọng?**
    - *Hướng trả lời*: Khi DB chập chờn ngắn, `livenessProbe` fail làm K8s kill và restart hàng loạt Pod, xóa sạch L1 cache và dội bão reconnect đánh sập DB. Kiểm tra dependency thuộc về **`readinessProbe`**.
17. **Q17. Hệ thống đột ngột tăng P99 latency lên vài giây dù CPU chỉ 30%. Quy trình điều tra của bạn?**
    - *Hướng trả lời*: Kiểm tra theo lớp từ OpenTelemetry trace và RED/USE metrics: (1) Cạn kiệt Connection Pool/Thread Pool hoặc CPU throttling do K8s limit thấp, (2) GC Stop-The-World hoặc Event Loop bị block bởi tác vụ đồng bộ, (3) DB lock contention hoặc slow query (`EXPLAIN ANALYZE`), (4) Downstream chậm kết hợp thiếu timeout/circuit breaker.
18. **Q18. Bảo mật lưu JWT ở `localStorage` vs `HttpOnly Cookie`, và cách thu hồi JWT tức thì khi cần?**
    - *Hướng trả lời*: `localStorage` dễ bị XSS đọc trực tiếp; `HttpOnly; Secure; SameSite=Strict` cookie bảo vệ tốt hơn trước XSS (kèm cơ chế chống CSRF nếu cross-site). Thu hồi tức thì bằng cách đặt Access TTL ngắn (5–15 phút), dùng Refresh Token Rotation + Reuse Detection, và lưu danh sách `jti` hoặc `token_version` trong Redis.
19. **Q19. Hai lỗ hổng RCE phổ biến nhất trong Spring Messaging và cách khắc phục?**
    - *Hướng trả lời*: `SimpleMessageConverter` của Spring RabbitMQ cho phép Java native deserialization (`ObjectInputStream`), và Spring Kafka đặt `spring.json.trusted.packages: "*"` cùng `use.type.headers=true`. Khắc phục bằng JSON converter với `use.type.headers=false` + `default.type` cố định (hoặc Schema Registry Avro/Protobuf) và `@Valid`.
20. **Q20. Làm sao phòng chống triệt để lỗ hổng IDOR / BOLA trên API?**
    - *Hướng trả lời*: Dùng UUID thay số tự tăng, ưu tiên endpoint `/me/*`, và bắt buộc xác thực quyền sở hữu ở tầng Service/DB (`@PreAuthorize` + `WHERE id = ? AND owner_id = ?`) thay vì chỉ kiểm tra token ở API Gateway.
21. **Q21. Vì sao React hiện đại tách 3 lớp Fiber / Zustand / TanStack Query?**
    - *Hướng trả lời*: Server state (cần cache, stale, background refetch, deduplication) có vòng đời khác hẳn Client UI state. TanStack Query lo Server state (Stale-While-Revalidate), Zustand lo Client state cục bộ, còn React Fiber lo điều phối ưu tiên render giữ UI mượt.
22. **Q22. Trong WebRTC, khi nào bắt buộc cần TURN server, và vì sao họp nhóm đông chọn SFU thay Mesh/MCU?**
    - *Hướng trả lời*: Cần **TURN** relay khi hai peer nằm sau Symmetric NAT hoặc firewall doanh nghiệp chặn UDP P2P. Chọn **SFU** (`mediasoup`/LiveKit) vì Mesh quá tải uplink tại client ngay từ 5–6 người, MCU tốn CPU giải mã/trộn video quá lớn trên server, còn SFU chỉ forward RTP packet với chi phí CPU thấp.
23. **Q23. Phân biệt OT và CRDT khi thiết kế tính năng cộng tác realtime?**
    - *Hướng trả lời*: OT biến đổi operation tại server trung tâm (nhẹ RAM lịch sử nhưng khó mở rộng P2P do phức tạp `TP2`); CRDT tự hội tụ toán học ở mọi node hỗ trợ offline-first và P2P mạnh mẽ nhưng tốn bộ nhớ metadata/tombstone.
24. **Q24. Cách chẩn đoán và cải thiện hệ thống RAG bị hallucination hoặc sai câu hỏi đa bước?**
    - *Hướng trả lời*: Tách đánh giá bằng RAGAS: nếu *Context Recall/Precision* thấp thì tối ưu Chunking, Hybrid Search (Dense + BM25) và Cross-Encoder Reranker; nếu *Faithfulness* thấp dù retrieval tốt thì siết Prompt grounding và guardrails; nếu câu hỏi cần suy luận đa bước thì chuyển sang **KAG / GraphRAG**.
25. **Q25 (Leadership). Product Manager yêu cầu ra mắt gấp trong 1 tuần một tính năng mà thiết kế chuẩn cần 3 tuần. Tech Lead xử lý thế nào?**
    - *Hướng trả lời*: Không từ chối cứng nhắc và cũng không âm thầm bỏ qua an toàn dữ liệu/bảo mật. Chia phạm vi ra **MVP 1 tuần an toàn** (giữ vững transaction integrity, phân quyền và monitoring cơ bản; dùng Feature Flag hoặc hoãn phần tối ưu nâng cao), ghi nhận phần còn lại thành **Deliberate Tech Debt** có lịch trả nợ ở Sprint kế tiếp, và trình bày rõ trade-off cho PM cùng quyết định.

---

### 12.4 Cheat Sheet Ghi Nhớ Trong 60 Giây — Đầy Đủ 12 Trụ Cột

| # | Trụ cột | Câu chốt ghi nhớ nhanh |
|---|---|---|
| **1** | **CS, Concurrency & Runtime** | Phá Deadlock bằng khóa đúng thứ tự; Event Loop và Virtual Thread cấm block I/O; JVM chừa RAM cho Page Cache/Off-heap; Rust an toàn RAM nhờ Ownership, `Send` và `Sync`. |
| **2** | **OOP, SOLID & 23 GoF** | *Composition > Inheritance*; vi phạm **SRP** là gốc rễ kéo sập I-L-O-D; áp dụng **Rule of Three** tránh over-engineering; nắm chắc bộ tứ Wrapper và cặp State vs Strategy. |
| **3** | **Database, SQL & ORM** | Index theo **Leftmost Prefix**, cấm `SELECT *`; Cursor Pagination `O(1)`; hiểu MVCC và Write Skew; tiền tệ dùng **integer cents / `BigDecimal`**, thời gian luôn **UTC**; chọn ORM theo độ phức tạp SQL. |
| **4** | **Redis & Caching** | Single-threaded execution → cấm `KEYS` và lệnh `O(N)` trên prod; Stampede = Lock/Early-Expire, Penetration = Bloom/Null-cache, Avalanche = TTL Jitter; Redlock cần **Fencing Token**. |
| **5** | **Messaging (Kafka / RabbitMQ)** | Queue ≠ Broker; Kafka không dùng AMQP; **Dual-Write = Transactional Outbox**; **At-Least-Once + Idempotency (`UNIQUE`) = Effectively-Once**; đặt `default-requeue-rejected=false`. |
| **6** | **Distributed Systems/Consensus & High Scale** | Tránh 2PC → **Saga** (Temporal phải deterministic); đo **P95/P99** thay Average; Timeout + Jitter + Circuit Breaker + Bulkhead + `preStop` Graceful Shutdown trên K8s. |
| **7** | **Networking & API** | HTTP/3 (QUIC) bỏ TCP Head-of-Line; L4 nhanh + L7 định tuyến thông minh; gRPC nội bộ, REST public; lỗi chuẩn **RFC 7807 `ProblemDetail`**; đổi schema/API theo **Expand-and-Contract**. |
| **8** | **Security Defense-in-Depth** | JWT ngắn + Refresh Rotation + Redis `jti` revoke; `HttpOnly; Secure; SameSite=Strict`; chặn **IDOR** ở **Service/DB** (UUID + check owner), không chỉ Gateway; luôn mask log và bọc AES-256-GCM. |
| **9** | **Cloud-Native, K8s & SRE, Observability** | K8s `livenessProbe` **cấm** check DB/Redis; tránh CPU throttling; **Golden Signals / RED / USE** + OpenTelemetry `traceId` + MDC; cạn **Error Budget** → dừng feature; Blameless RCA. |
| **10** | **Testing, FE, Realtime & AI/RAG** | Testcontainers thật thay H2 + ArchUnit + Playwright; React tách **Fiber / Zustand / TanStack Query**; WebRTC dùng **TURN** vượt Symmetric NAT và **SFU** họp nhóm; RAG Hybrid + Rerank + RAGAS (KAG cho multi-hop). |
| **11** | **Technical Leadership** | System Design 4 bước; viết **ADR** (**Context → Decision → Trade-offs**); Build core / Buy phụ trợ; Tech Debt có hạn trả; **Mitigate trước, RCA sau**; nói chuyện với Business bằng **Impact, Risk & ROI**. |
| **12** | **Thực Chiến Phỏng Vấn (25 Q&A)** | Luyện phản xạ các bẫy production: Flash Sale oversell, Poison Pill, Hot Partition, Read-Your-Writes, Rebalance Storm, Spring RCE và điều tra P99 tăng vọt. |

> [!TIP]
> **Công thức nhớ siêu tốc trong 10 giây**:  
> **Code sạch (1–2) → Dữ liệu chuẩn & Cache thông minh (3–4) → Async không mất/trùng & Phân tán chịu tải (5–6) → Giao thức & Bảo mật nhiều lớp (7–8) → Vận hành tự động & Đo lường (9–10) → Quyết định đúng & Giao tiếp giá trị (11–12).**

---

## 🔗 Tài Liệu Chuyên Sâu Liên Quan Trên Research Docs

- **Nền tảng & Patterns**: [OOP Principles](/oop-principles/) · [SOLID Principles](/solid-principles/) · [23 GoF Design Patterns](/design-patterns/)
- **System Engineering & Scaling**: [System Scaling &amp; Performance Guide](/guides/system-scaling-performance-guide) · [Redis Deep Dive](/guides/redis_deep_dive) · [Redis Streams](/guides/redis_streams_deep_dive) · [Rust Zero to Hero](/guides/rust_zero_to_hero_guide)
- **Messaging & Distributed Systems**: [Message Queue, Broker &amp; Spring Boot](/guides/message-queue-broker-architecture-guide) · [Apache Kafka Zero to Advanced](/papers/RESEARCH_kafka_zero_to_advanced) · [Microservices 1M TPS](/papers/ARCHITECTURE_microservice_1M_TPS_multi_domain) · [Spring Cloud, K8s, Istio &amp; Temporal](/papers/ANALYSIS_spring_cloud_k8s_istio_temporal_ecosystem) · [Temporal Saga vs Spring](/papers/RESEARCH_temporal_saga_vs_spring_ecosystem) · [Apache ZooKeeper](/papers/RESEARCH_apache_zookeeper) · [Alibaba Nacos](/papers/RESEARCH_nacos_deep_dive)
- **Database & ORM**: [ORM Comparison Analysis (6 ORMs)](/guides/orm_comparison_analysis) · [Drizzle vs Prisma Verdict](/guides/orm_drizzle_vs_prisma_verdict)
- **Frontend, Realtime, AI & Security**: [React Fiber vs Zustand vs TanStack Query](/papers/RESEARCH_react_fiber_zustand_tanstack_query) · [WebRTC Deep Dive](/guides/realtime/webrtc_deep_dive) · [SDP/ICE/STUN/TURN](/guides/realtime/sdp_ice_stun_turn_architectures) · [OT vs CRDT](/guides/realtime/ot_crdt_deep_dive) · [AI Agent Frameworks](/guides/ai-research/ai_agent_frameworks_deep_dive) · [RAG Implementation](/guides/rag_database_implementation_guide) · [RAG &amp; KAG Evaluation](/guides/rag_kag_evaluation_guide) · [Phòng Thủ Chống REA — 6 Layer Defense](/guides/rea-research/anti-rea-defense-guide)
