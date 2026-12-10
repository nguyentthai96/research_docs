# 📨 Kiến Trúc Messaging: Message Queue, Message Broker, AMQP, RabbitMQ, Kafka & Cơ Chế ACK/NACK

> **Tài liệu nghiên cứu & tham chiếu kiến trúc hệ thống** tổng hợp từ quá trình phân tích thiết kế hệ thống truyền nhận thông điệp bất đồng bộ, so sánh các mô hình phổ biến và lộ trình tự xây dựng một Message Broker từ đầu.

---

## Mục Lục

1. [Message Queue vs Message Broker](#1-message-queue-vs-message-broker)
2. [AMQP, RabbitMQ và Apache Kafka](#2-amqp-rabbitmq-và-apache-kafka)
3. [Cơ Chế ACK / NACK và Các Phương Pháp Thay Thế](#3-cơ-chế-ack--nack-và-các-phương-pháp-thay-thế)
4. [Lộ Trình 6 Bước Tự Xây Dựng Message Broker Từ Đầu](#4-lộ-trình-6-bước-tự-xây-dựng-message-broker-từ-đầu)
5. [Liên Hệ Thực Tế & Tài Liệu Liên Quan Trong Dự Án](#5-liên-hệ-thực-tế--tài-liệu-liên-quan-trong-dự-án)
6. [Spring Boot với Kafka & RabbitMQ: Cấu Hình Hay Sai, An Toàn Dữ Liệu, Bảo Mật & Hiệu Năng (Tech Lead Guide)](#6-spring-boot-với-kafka--rabbitmq-cấu-hình-hay-sai-an-toàn-dữ-liệu-bảo-mật--hiệu-năng-tech-lead-guide)
7. [Summary Ghi Nhớ Nhanh, Điểm Dễ Nhầm Lẫn & Câu Hỏi Phỏng Vấn Senior / Tech Lead](#7-summary-ghi-nhớ-nhanh-điểm-dễ-nhầm-lẫn--câu-hỏi-phỏng-vấn-senior--tech-lead)

---

## 1. Message Queue vs Message Broker

### 1.1 Khái niệm cốt lõi

- **Message Queue**: Là **mô hình/cấu trúc hàng đợi** (thường theo nguyên lý FIFO) hoặc dịch vụ hàng đợi đơn thuần theo kiểu **Point-to-Point** — 1 message được đưa vào queue sẽ chỉ được **1 consumer** lấy ra xử lý.
- **Message Broker**: Là **phần mềm/dịch vụ trung gian (middleware)** hoàn chỉnh đứng giữa Producer và Consumer. Một Message Broker thường quản lý **nhiều Message Queue (hoặc Topic/Exchange)** đồng thời bổ sung các lớp điều phối thông minh như routing, Pub/Sub (fan-out), lọc dữ liệu, chuyển đổi protocol và xử lý lỗi (DLQ).

> Nói ngắn gọn: **Message Queue là một thành phần/mô hình hẹp hơn**, còn **Message Broker là hệ thống trung gian tổng thể** chứa và điều phối các queue/topic đó.

### 1.2 Bảng so sánh nhanh

| Tiêu chí | Message Queue | Message Broker |
|---|---|---|
| **Bản chất** | Hàng đợi / mô hình truyền tin Point-to-Point | Middleware / dịch vụ điều phối thông điệp hoàn chỉnh |
| **Mô hình giao tiếp** | **1-to-1 (Competing Consumers)**: 1 message chỉ do 1 consumer xử lý | Đa mô hình: **Point-to-Point (Queue)**, **Pub/Sub (Topic/Fan-out)**, **Request/Reply** |
| **Định tuyến (Routing)** | Không có hoặc tối giản (đẩy thẳng vào đúng tên queue) | Mạnh mẽ: định tuyến qua Exchange, Routing Key, Pattern, Header, Filter |
| **Tính năng mở rộng** | Xếp hàng, ACK/NACK, retry, visibility timeout, Dead-Letter Queue | Đầy đủ tính năng của queue + Pub/Sub, chuyển đổi protocol (AMQP, MQTT, STOMP), partition, replay log |
| **Độ phức tạp vận hành** | Nhẹ, dễ triển khai (phù hợp background job) | Cao hơn, cần thiết kế topology (exchange/topic/consumer group) |
| **Ví dụ phổ biến** | Amazon SQS (Standard/FIFO), BullMQ (Redis), `pg-boss` (PostgreSQL) | RabbitMQ, Apache Kafka, ActiveMQ, NATS, Azure Service Bus |

### 1.3 Context → Decision → Trade-offs

- **Chọn Message Queue / Job Queue** khi bài toán chỉ cần **xếp hàng xử lý tác vụ nền bất đồng bộ** (gửi email, xuất PDF, retry webhook) — mỗi job chỉ cần đúng 1 worker xử lý.
  - *Trade-off*: Ít hạ tầng phụ thuộc, dễ bảo trì, nhưng thiếu routing đa nhánh hoặc khả năng nhiều service độc lập cùng nghe 1 sự kiện.
- **Chọn Message Broker** khi nhiều microservice/module cần **cùng nhận một sự kiện (Pub/Sub)**, cần định tuyến theo rule phức tạp, hoặc cần truyền/lưu luồng sự kiện với throughput rất lớn.
  - *Trade-off*: Hệ thống linh hoạt và chịu tải cao hơn, đổi lại tăng chi phí vận hành, giám sát và xử lý bài toán phân tán.

---

## 2. AMQP, RabbitMQ và Apache Kafka

Ba khái niệm này nằm ở các tầng khác nhau: **AMQP là giao thức (protocol)**, còn **RabbitMQ và Kafka là các hệ thống Broker** (được xây dựng theo 2 triết lý khác nhau).

### 2.1 AMQP là gì?

**AMQP (Advanced Message Queuing Protocol)** là **giao thức chuẩn mở** ở tầng ứng dụng chạy trên TCP (tương tự HTTP cho Web), quy định cách Producer, Broker và Consumer nói chuyện với nhau:

- Chuẩn hóa các khái niệm cốt lõi: **Producer → Exchange → Binding → Queue → Consumer**.
- Chuẩn hóa cơ chế tin cậy: **ACK/NACK**, **prefetch / QoS** (giới hạn số message chưa ACK gửi xuống 1 consumer), độ bền hàng đợi và thông điệp (`durable` / `persistent`).
- Có 2 phiên bản phổ biến nhưng khác biệt khá lớn về kiến trúc:
  - **AMQP 0-9-1**: Rất phổ biến nhờ RabbitMQ (có Exchange & Binding).
  - **AMQP 1.0**: Chuẩn hóa ở cấp độ giao thức vận chuyển ngang hàng (Azure Service Bus, ActiveMQ Artemis, Apache Qpid, RabbitMQ 4.0+ hỗ trợ native).

### 2.2 RabbitMQ vs Apache Kafka

```mermaid
flowchart LR
    subgraph RMQ["RabbitMQ (Queue-Based / AMQP)"]
        direction LR
        P1["Producer"] --> EX["Exchange"]
        EX -->|"Routing Key A"| Q1["Queue 1"]
        EX -->|"Routing Key B"| Q2["Queue 2"]
        Q1 -->|"Push + ACK (xóa sau xử lý)"| C1["Consumer 1"]
        Q2 -->|"Push + ACK"| C2["Consumer 2"]
    end

    subgraph KFK["Apache Kafka (Log-Based / Custom TCP)"]
        direction LR
        P2["Producer"] --> T1["Topic: Partition 0 (Append Log)"]
        P2 --> T2["Topic: Partition 1 (Append Log)"]
        T1 -->|"Pull theo Offset (giữ log)"| CG1["Consumer Group A"]
        T1 -->|"Replay lại từ Offset 0"| CG2["Consumer Group B"]
    end
```

| Tiêu chí | RabbitMQ | Apache Kafka |
|---|---|---|
| **Bản chất** | **Message Broker truyền thống** (hàng đợi thông minh) | **Distributed Event Streaming Platform** (nhật ký sự kiện phân tán) |
| **Giao thức** | Chủ yếu **AMQP 0-9-1** (hỗ trợ thêm AMQP 1.0, MQTT, STOMP) | **Giao thức nhị phân riêng** trên TCP (**không dùng AMQP**) |
| **Mô hình nhận tin** | **Push**: Broker chủ động đẩy message tới Consumer | **Pull**: Consumer tự kéo từng batch message theo **Offset** |
| **Vòng đời message** | Consumer **ACK** xong → **xóa khỏi queue** (không đọc lại được) | Lưu dạng **append-only log** theo retention (thời gian/dung lượng) → **replay** nhiều lần được |
| **Định tuyến (Routing)** | Rất mạnh qua **Exchange** (`direct`, `topic`, `fanout`, `headers`) | Đơn giản hơn: ghi vào **Topic → Partition** (theo key hash hoặc round-robin) |
| **Thứ tự (Ordering)** | Bảo đảm trong 1 queue với 1 consumer (dễ mất thứ tự nếu nhiều consumer đọc song song) | Bảo đảm tuyệt đối **trong phạm vi 1 Partition** (kể cả khi scale theo Consumer Group) |
| **Hiệu năng / Throughput** | Tốt (hàng chục nghìn msg/s), tối ưu độ trễ thấp & routing phức tạp | Cực cao (hàng trăm nghìn – hàng triệu msg/s), tối ưu I/O tuần tự & zero-copy |

### 2.3 Khi nào chọn RabbitMQ vs Kafka?

- **Chọn RabbitMQ (AMQP)** khi:
  - Cần **background job / task queue** phức tạp: retry từng message, delay queue, ưu tiên theo độ khẩn (priority queue), Dead-Letter Queue (DLQ), RPC/request-reply.
  - Cần **routing linh hoạt** theo pattern phức tạp (theo chi nhánh, kênh thông báo, loại sự kiện).
  - Message xử lý xong là hoàn tất, không cần lưu lịch sử để service mới vào đọc lại từ đầu.
- **Chọn Apache Kafka** khi:
  - Cần **event streaming / throughput cực lớn**: thu thập log, telemetry, clickstream, Change Data Capture (CDC / Debezium).
  - Nhiều hệ thống độc lập cần đọc cùng luồng sự kiện ở tốc độ khác nhau, hoặc cần **replay lại dữ liệu quá khứ**.
  - Cần đảm bảo **thứ tự nghiêm ngặt theo thực thể** (ví dụ mọi sự kiện của cùng một `studentId` luôn đi qua cùng một Partition).

---

## 3. Cơ Chế ACK / NACK và Các Phương Pháp Thay Thế

### 3.1 ACK / NACK là gì?

- **ACK (Acknowledgement)**: Tín hiệu Consumer gửi ngược về Broker xác nhận *"Tôi đã nhận và xử lý xong message này an toàn"* → Broker có thể xóa message khỏi hàng đợi hoặc chốt trạng thái hoàn tất.
- **NACK (Negative Acknowledgement)**: Tín hiệu Consumer gửi về báo *"Tôi xử lý thất bại hoặc từ chối message này"*. Thường đi kèm hành động:
  - **Requeue (`requeue=true`)**: Trả message lại vào queue để retry hoặc giao cho consumer khác.
  - **Reject / No-requeue (`requeue=false`)**: Loại bỏ hoặc định tuyến sang **Dead-Letter Queue (DLQ)** để tránh lặp vô hạn (*poison pill*).
  - *(Trong AMQP/RabbitMQ, `basic.reject` áp dụng cho 1 message còn `basic.nack` hỗ trợ từ chối nhiều message cùng lúc qua cờ `multiple`).*

### 3.2 Ý nghĩa cốt lõi trong hệ thống phân tán

1. **Đảm bảo At-Least-Once Delivery (không mất dữ liệu)**: Nếu Consumer sập nguồn, crash hoặc lỗi kết nối DB giữa chừng trước khi gửi ACK, Broker biết message chưa xong để giao lại cho worker khác.
2. **Kiểm soát luồng (Backpressure / Flow Control)**: Kết hợp cùng `prefetch` (QoS), Broker đếm số message chưa ACK đang nằm ở Consumer để không đẩy quá tải gây tràn RAM.
3. **Ràng buộc thiết kế bắt buộc — Idempotency**: Vì luôn tồn tại trường hợp *"Consumer đã ghi DB thành công nhưng rớt mạng trước khi kịp gửi ACK → Broker gửi lại message"*, Consumer bắt buộc phải xử lý **Idempotent** (chống trùng lặp theo `idempotency_key` / `jobId` / `singletonKey`).

### 3.3 Bốn phương pháp thay thế ACK/NACK truyền thống

Tùy vào kiến trúc lưu trữ, các hệ thống hiện đại thường thay thế cơ chế ACK/NACK từng message rời rạc bằng 4 hướng sau:

| Phương pháp | Cơ chế hoạt động | Thay ACK bằng | Thay NACK bằng | Đại diện tiêu biểu |
|---|---|---|---|---|
| **1. Offset Commit** | Lưu message thành log đánh số thứ tự (`offset`); Consumer đọc tuần tự và lưu con trỏ đã xử lý | Cập nhật `committed_offset` | Không có NACK; lỗi thì đẩy sang **Retry Topic / DLQ Topic** hoặc dừng đọc partition | Apache Kafka, Redpanda |
| **2. Visibility Timeout + Lease / Heartbeat** | Broker ẩn (khóa) message trong `T` giây khi worker lấy ra thay vì xóa ngay | Lệnh `complete` / `delete` | **Không cần NACK khi crash**: hết thời gian khóa mà không gia hạn heartbeat → message tự nổi lại | Amazon SQS, BullMQ, `pg-boss` |
| **3. Transactional State Machine (DB)** | Lưu hàng đợi trong bảng SQL (`PENDING`, `PROCESSING`, `DONE`, `FAILED`) kèm `locked_until`, `retry_count` | `UPDATE status = 'DONE'` | `UPDATE status = 'FAILED'`, tăng `retry_count`, đặt `next_retry_at` | Outbox Pattern, `pg-boss` (`SKIP LOCKED`) |
| **4. Auto-ACK / Fire-and-Forget** | Broker coi như hoàn tất ngay thời điểm gửi qua socket | Tự động ngay lúc gửi | Không hỗ trợ retry (At-Most-Once) | UDP logs, Redis Pub/Sub thuần, MQTT QoS 0 |

---

## 4. Lộ Trình 6 Bước Tự Xây Dựng Message Broker Từ Đầu

Nếu tự tay triển khai một hệ thống thay thế RabbitMQ hoặc Kafka từ con số 0, kiến trúc chuẩn đi qua **6 tầng từ lõi ra ngoài** — trong đó **ACK/NACK (hoặc Offset Commit) nằm ở Bước 5**.

```mermaid
flowchart TB
    S1["Bước 1: Transport & Wire Protocol (TCP / gRPC, Framing, Codec)"]
    S2["Bước 2: Storage Engine (Queue + WAL hoặc Append-Only Segmented Log)"]
    S3["Bước 3: Routing & Partitioning (Exchange/Binding hoặc Topic/Partition)"]
    S4["Bước 4: Dispatch / Delivery Loop (Push + Prefetch hoặc Pull Batch)"]
    S5["Bước 5: Reliability & State Tracking (ACK/NACK, In-Flight, DLQ hoặc Offset Commit)"]
    S6["Bước 6: Clustering & Replication (Raft / ISR / Failover)"]

    S1 --> S2 --> S3 --> S4 --> S5 --> S6
```

### Chi tiết từng bước

1. **Bước 1 — Transport & Wire Protocol (Mạng & Giao thức)**
   - Xây dựng TCP server (hoặc gRPC/HTTP2), xử lý framing (tách ranh giới từng frame trên luồng byte TCP), mã hóa/giải mã các lệnh như `PUBLISH`, `CONSUME`, `FETCH`, `ACK`, `NACK`, `HEARTBEAT`.
2. **Bước 2 — Storage Engine (Lưu trữ bền vững)**
   - *Theo hướng RabbitMQ*: Cấu trúc Queue + Index trong RAM kết hợp **Write-Ahead Log (WAL)** / snapshot trên đĩa để khởi động lại không mất message chưa xử lý.
   - *Theo hướng Kafka*: **Append-Only Segmented Log** trên đĩa (chia file theo segment, mỗi bản ghi gắn `offset` tăng dần để tận dụng I/O tuần tự và `sendfile`/zero-copy).
3. **Bước 3 — Routing & Partitioning (Định tuyến & Phân mảnh)**
   - *Theo hướng RabbitMQ*: Bộ khớp Exchange (`direct`, `topic`, `fanout`) tới danh sách Queue qua Binding.
   - *Theo hướng Kafka*: Hàm băm `hash(key) % num_partitions` (hoặc round-robin) để phân bổ vào đúng Partition.
4. **Bước 4 — Dispatch / Delivery Loop (Giao nhận & Backpressure)**
   - *Push (RabbitMQ)*: Vòng lặp chọn consumer rảnh (số tin đang giữ `< prefetch`) để đẩy message qua socket.
   - *Pull (Kafka)*: Endpoint phục vụ `Fetch(topic, partition, offset, maxBytes)` theo nhu cầu và tốc độ của Consumer.
5. **Bước 5 — Reliability & State Tracking *(👉 Vị trí của ACK / NACK)***
   Đây là tầng cài đặt cam kết **At-Least-Once Delivery** và xử lý lỗi:
   - **Nếu xây theo hướng RabbitMQ (In-Flight Tracker)**:
     - Broker duy trì bảng `in_flight` ánh xạ `delivery_tag -> { msgId, consumerId, deliveredAt, attempts }`.
     - Khi nhận **`ACK(delivery_tag)`**: xóa khỏi `in_flight`, đánh dấu xóa/hoàn tất ở Storage (Bước 2), giải phóng slot `prefetch` để đẩy message kế tiếp.
     - Khi nhận **`NACK(delivery_tag, requeue)`** hoặc phát hiện **socket consumer bị đứt / quá timeout**: rút bản ghi khỏi `in_flight`, tăng `attempts`; nếu `< max_retries` thì đưa lại vào hàng đợi (hoặc Delay Queue với exponential backoff), nếu `>= max_retries` thì chuyển sang **DLQ**.
   - **Nếu xây theo hướng Kafka (Consumer Group Coordinator & Offset Store)**:
     - Không quản lý `in_flight` hay `ACK/NACK` từng message; thay vào đó xây dựng **Offset Store** (lưu `committed_offset` theo khóa `(group_id, topic, partition)`) và **Group Coordinator** để theo dõi heartbeat và thực hiện **Rebalance Partition** khi có consumer rời nhóm/sập.
6. **Bước 6 — Clustering & Replication (Phân tán & Chịu lỗi node)**
   - Nhân bản log hoặc trạng thái hàng đợi giữa nhiều node Broker (qua Raft, Leader-Follower, In-Sync Replicas) để khi 1 node Broker sập thì trạng thái `ACK`, `DLQ` hoặc `committed_offset` không bị mất.

### Đối chiếu nhanh Bước 5 giữa 2 trường phái

| Khía cạnh thiết kế Bước 5 | Trường phái RabbitMQ (Queue-Based) | Trường phái Kafka (Log-Based) |
|---|---|---|
| **Đơn vị theo dõi** | Từng message đang giao (`delivery_tag` trong `in_flight`) | Con trỏ số nguyên `committed_offset` của mỗi `(group, topic, partition)` |
| **Xử lý khi worker chết** | Dựa vào TCP disconnect / Visibility Timeout để requeue ngay message kẹt | Heartbeat timeout → Group Coordinator kích hoạt Rebalance; worker mới đọc lại từ offset đã commit |
| **Retry & DLQ** | Broker xử lý trực tiếp qua NACK + Delay Queue + DLQ Exchange | Ứng dụng/SDK tự đẩy message lỗi sang Retry Topic / DLQ Topic |
| **Độ phức tạp trạng thái** | Phức tạp ở việc quản lý vòng đời từng message rời rạc | Đơn giản ở Broker (chỉ lưu 1 con số offset), đẩy trách nhiệm xử lý lỗi từng tin về Consumer |

---

## 5. Liên Hệ Thực Tế & Tài Liệu Liên Quan

### Tham chiếu thực tế trong dự án EduMathMind
Hệ thống sử dụng kiến trúc **Abstract Pluggable Queue** thay vì dựng Message Broker nặng ngay từ đầu:

- Tài liệu kiến trúc chi tiết: `docs/queue_cache_architecture.md`
- Giao diện trừu tượng (`IQueueService`, `JobOptions` với `retryLimit`, `retryDelay`, `expireIn`, `singletonKey`): `apps/api/src/core/queue/queue.interface.ts`
- Module DI toàn cục: `apps/api/src/core/queue/queue.module.ts`
- Provider mặc định chạy trên PostgreSQL (`PgBossProvider`, hoạt động theo cơ chế Visibility Timeout + DB state machine): `apps/api/src/core/queue/providers/pgboss.provider.ts`

### Tài liệu chuyên sâu liên quan trên Research Docs
- [Apache Kafka Zero to Advanced](/papers/RESEARCH_kafka_zero_to_advanced)
- [Redis Streams Deep Dive (So sánh Redis Streams vs Kafka/RabbitMQ)](/guides/redis_streams_deep_dive)
- [Spring Cloud, K8s, Istio & Temporal Ecosystem](/papers/ANALYSIS_spring_cloud_k8s_istio_temporal_ecosystem)
- [Temporal Saga vs Spring Ecosystem](/papers/RESEARCH_temporal_saga_vs_spring_ecosystem)

---

## 6. Spring Boot với Kafka & RabbitMQ: Cấu Hình Hay Sai, An Toàn Dữ Liệu, Bảo Mật & Hiệu Năng (Tech Lead Guide)

Phần này tổng hợp các lỗi cấu hình **chết người** khi triển khai Spring Boot (`spring-kafka` và `spring-boot-starter-amqp`) lên Production mà ngay cả dev lâu năm cũng hay mắc phải, kèm bộ chuẩn về **an toàn dữ liệu**, **bảo mật** và **tối ưu hiệu năng** cho vai trò Senior / Technical Lead.

---

### 6.1 Các lỗi cấu hình hay sai gây Mất Dữ Liệu (Data Loss) & Kẹt Luồng

#### A. Spring Boot + Apache Kafka

| # | Cấu hình hay sai / Lỗi code | Hậu quả thực tế | Cách cấu hình đúng (Production) |
|---|---|---|---|
| **1** | Gọi `kafkaTemplate.send(...)` theo kiểu Fire-and-Forget, không xử lý `CompletableFuture`, hoặc đặt `acks=1` / `acks=0` | Producer báo gửi xong nhưng Leader vừa nhận chưa kịp replicate xuống Follower đã sập → **mất message vĩnh viễn** | Đặt `acks: all` (`-1`), `enable.idempotence: true`, kết hợp trên Broker/Topic `min.insync.replicas=2` (`replication.factor=3`), luôn xử lý lỗi callback hoặc dùng Outbox Pattern |
| **2** | Chạy async bên trong `@KafkaListener` (vd `CompletableFuture.runAsync(...)` / `@Async`) rồi return ngay | Container thấy method return không lỗi nên **commit offset luôn** dù tác vụ async sau đó fail → **mất dữ liệu âm thầm** | Xử lý đồng bộ trong listener hoặc dùng `AckMode.MANUAL_IMMEDIATE` và chỉ gọi `ack.acknowledge()` bên trong callback hoàn tất của luồng xử lý |
| **3** | Tự bật `spring.kafka.consumer.enable-auto-commit: true` | Offset được commit theo timer (`auto.commit.interval.ms`), không khớp với tiến độ xử lý thực tế → crash giữa chừng = **mất dữ liệu** | Giữ `enable-auto-commit: false` (mặc định Spring Boot tắt), dùng `AckMode.BATCH` / `RECORD` hoặc `MANUAL_IMMEDIATE` |
| **4** | Dùng thẳng `JsonDeserializer` mà **không bọc trong `ErrorHandlingDeserializer`** | Chỉ cần 1 message sai JSON hoặc lệch schema, `poll()` văng `SerializationException` trước khi vào listener → `DefaultErrorHandler` không chặn được → **Consumer kẹt cứng và crash lặp vô tận** tại 1 offset | Bọc `value-deserializer: org.springframework.kafka.support.serializer.ErrorHandlingDeserializer` + `spring.deserializer.value.delegate.class` là `JsonDeserializer`, kết hợp `DeadLetterPublishingRecoverer` |
| **5** | Đặt `auto-offset-reset: latest` cho microservice mới deploy lần đầu | Nếu Producer đã bắn event trước lúc Consumer kịp đăng ký Group lần đầu → Consumer bỏ qua toàn bộ dữ liệu cũ → **mất dữ liệu khởi tạo** | Dùng `auto-offset-reset: earliest` cho luồng nghiệp vụ quan trọng (kết hợp Idempotency); chỉ dùng `latest` cho metrics/telemetry thời gian thực |
| **6** | `max.poll.records` quá lớn (mặc định `500`) nhưng mỗi record xử lý nặng (gọi API/DB 1s) | Tổng thời gian xử lý 1 batch = 500s > `max.poll.interval.ms` (mặc định 300s) → Broker kick Consumer → **Rebalance Storm** & xử lý lặp vô tận | Hạ `max.poll.records` (vd `20`–`50`) hoặc tăng `max.poll.interval.ms`, đồng thời tối ưu xử lý batch |
| **7** | Nghĩ `@Transactional` (JPA) tự rollback được `kafkaTemplate.send()` (hoặc ngược lại) | DB rollback nhưng message Kafka đã gửi (ghost event), hoặc DB commit mà Kafka lỗi (missing event) | Dùng **Transactional Outbox Pattern** làm chuẩn mặc định; chỉ dùng `KafkaTransactionManager` khi thật sự chạy pipeline thuần Kafka-to-Kafka (`read_committed`) |
| **8** | Đặt `DefaultErrorHandler` retry blocking quá lâu (vd 5 lần × 2 phút) hoặc quên cấu hình `DeadLetterPublishingRecoverer` | Vượt `max.poll.interval.ms` gây rebalance liên tục, hoặc nuốt lỗi sau khi hết retry làm **mất bản ghi lỗi** | Giới hạn blocking retry ngắn (vd 2–3 lần × vài giây) rồi đẩy vào **DLT**, hoặc dùng **Non-blocking Retry** (`@RetryableTopic`) |

#### B. Spring Boot + RabbitMQ (`spring-boot-starter-amqp`)

| # | Cấu hình hay sai / Lỗi code | Hậu quả thực tế | Cách cấu hình đúng (Production) |
|---|---|---|---|
| **1** | Gửi qua `RabbitTemplate` mà không bật `publisher-confirm-type` và `publisher-returns` | Broker sập giữa lúc nhận hoặc **Routing Key không khớp Queue nào** → Broker âm thầm vứt bỏ message mà Producer không hề hay biết! | Bắt buộc bật `publisher-confirm-type: correlated`, `publisher-returns: true`, `template.mandatory: true` + cài `ConfirmCallback` và `ReturnsCallback` |
| **2** | Để nguyên `default-requeue-rejected: true` (mặc định của Spring AMQP!) | Chỉ cần 1 Poison Message (lỗi JSON/NullPointerException), Spring AMQP gửi `basic.nack(requeue=true)` → RabbitMQ đẩy ngay lại vào queue → **vòng lặp vô hạn đốt 100% CPU & tràn ổ đĩa log** | Đặt **`default-requeue-rejected: false`**, gắn **DLX (`x-dead-letter-exchange`)** trên queue hoặc bật listener retry + `RepublishMessageRecoverer` sang DLQ |
| **3** | Hiểu nhầm `AcknowledgeMode.AUTO` nên chuyển sang `MANUAL` rồi quên `basicAck`/`basicNack` ở nhánh `catch` | `AUTO` của Spring AMQP thực chất là framework tự ACK sau khi listener chạy xong không lỗi (rất an toàn!). Khi chuyển sang `MANUAL` mà thiếu `basicNack` ở nhánh lỗi → message kẹt trạng thái **Unacked** mãi mãi, chiếm hết `prefetch` và **treo đứng toàn bộ Consumer** | Dùng `acknowledge-mode: auto` (mặc định) cho đa số trường hợp; chỉ dùng `manual` khi xử lý batch tùy biến và luôn bọc `try / finally` cẩn thận |
| **4** | Không giới hạn `prefetch` (hoặc để mặc định quá cao với tác vụ nặng) | `SimpleRabbitListenerContainerFactory` mặc định `prefetch = 250`. Nếu có 1 pod xử lý job xuất PDF nặng, nó ôm trước 250 job trong RAM → **OOMKilled** hoặc các pod khác ngồi không | Job nặng/chậm: đặt `prefetch: 1` – `10`; job nhẹ: `50` – `100` |
| **5** | Dùng **Classic Queue** / Classic Mirrored Queue cũ cho dữ liệu quan trọng | Classic Mirrored Queue đã bị deprecated và dễ **mất dữ liệu khi đồng bộ/failover**; Classic Queue đơn lẻ mất sạch khi node chết | Dùng **Quorum Queue** (`x-queue-type: quorum`) cho dữ liệu nghiệp vụ quan trọng và set `deliveryMode=PERSISTENT` (mặc định Spring AMQP là persistent, tránh ghi đè thành `NON_PERSISTENT`) |
| **6** | Bỏ quên Graceful Shutdown khi deploy trên Kubernetes / Docker | Khi nhận `SIGTERM`, Spring Boot tắt đột ngột làm đứt DB transaction hoặc gửi duplicate/mất trạng thái ở consumer đang chạy | Bật `server.shutdown: graceful` và cấu hình `spring.lifecycle.timeout-per-shutdown-phase` lớn hơn thời gian tối đa xử lý 1 batch/message |

---

### 6.2 Cấu hình Chuẩn Mẫu (Production Baseline YAML)

#### Spring Kafka Production Baseline

```yaml
spring:
  kafka:
    bootstrap-servers: ${KAFKA_BOOTSTRAP_SERVERS}
    producer:
      acks: all
      retries: 2147483647 # Kết hợp delivery.timeout.ms để giới hạn thời gian retry thực tế
      compression-type: lz4 # Hoặc zstd nếu ưu tiên băng thông hơn CPU
      batch-size: 65536 # 64KB
      buffer-memory: 67108864 # 64MB
      properties:
        enable.idempotence: true
        linger.ms: 10
        delivery.timeout.ms: 120000
        request.timeout.ms: 30000
        max.in.flight.requests.per.connection: 5 # An toàn với idempotence=true
    consumer:
      group-id: ${spring.application.name}
      enable-auto-commit: false
      auto-offset-reset: earliest
      max-poll-records: 50
      key-deserializer: org.springframework.kafka.support.serializer.ErrorHandlingDeserializer
      value-deserializer: org.springframework.kafka.support.serializer.ErrorHandlingDeserializer
      properties:
        spring.deserializer.key.delegate.class: org.apache.kafka.common.serialization.StringDeserializer
        spring.deserializer.value.delegate.class: org.springframework.kafka.support.serializer.JsonDeserializer
        spring.json.use.type.headers: false # Bảo mật: không tin class name từ header ngoài
        spring.json.value.default.type: com.company.app.events.OrderEvent
        spring.json.trusted.packages: com.company.app.events
        max.poll.interval.ms: 300000
        partition.assignment.strategy: org.apache.kafka.clients.consumer.CooperativeStickyAssignor
    listener:
      ack-mode: BATCH
      concurrency: 3 # Đảm bảo concurrency * số pod <= số Partition
```

#### Spring RabbitMQ Production Baseline

```yaml
spring:
  rabbitmq:
    addresses: ${RABBITMQ_ADDRESSES}
    username: ${RABBITMQ_USERNAME}
    password: ${RABBITMQ_PASSWORD}
    virtual-host: ${RABBITMQ_VHOST}
    ssl:
      enabled: true
      verify-hostname: true
    publisher-confirm-type: correlated
    publisher-returns: true
    template:
      mandatory: true
      retry:
        enabled: true
        initial-interval: 500ms
        max-attempts: 3
        multiplier: 2.0
    cache:
      channel:
        size: 50
    listener:
      simple:
        acknowledge-mode: auto
        default-requeue-rejected: false # Bắt buộc để tránh infinite Poison Pill loop
        prefetch: 10
        concurrency: 2
        max-concurrency: 8
        retry:
          enabled: true
          initial-interval: 1s
          max-attempts: 3
          multiplier: 2.0
          max-interval: 10s
```

---

### 6.3 Bảo mật (Security) — Những Điểm Cực Kỳ Nhạy Cảm

1. **Lỗ hổng Deserialization / RCE từ Payload & Header (`__TypeId__`)**:
   - **Rủi ro**: Nếu giữ `spring.json.trusted.packages: "*"` (Spring Kafka) hoặc dùng `SimpleMessageConverter` (Java `ObjectInputStream` Serialization mặc định của Spring AMQP!) trên dữ liệu từ nguồn không tin cậy, kẻ tấn công có thể chèn payload kích hoạt **Remote Code Execution (RCE)** hoặc **Class Injection**.
   - **Bắt buộc**:
     - Kafka: Đặt `spring.json.use.type.headers=false` + chỉ định cứng `value.default.type` cho từng listener, hoặc giới hạn `trusted.packages` vào đúng 1 package DTO cụ thể. Dùng **Schema Registry** (Avro/Protobuf/JSON Schema) cho môi trường nhiều team.
     - RabbitMQ: Bắt buộc thay `SimpleMessageConverter` bằng **JSON MessageConverter** (`Jackson2JsonMessageConverter` ở Spring Boot 3.x / JSON converter tương ứng ở 4.x) và cấu hình `trustedPackages` chặt chẽ (hoặc dùng `DefaultClassMapper` map tường minh type ID → DTO).
     - Luôn chạy **Bean Validation (`@Valid`)** ở tầng nhận payload trước khi đưa vào domain service.

2. **Mã hóa đường truyền (TLS/mTLS) & Xác thực / Phân quyền tối thiểu (Least Privilege)**:
   - **Kafka**: Không chạy `PLAINTEXT` trên production. Dùng `SASL_SSL` (`SCRAM-SHA-512` hoặc `OAUTHBEARER`) hoặc **mTLS** (`SSL` với keystore/truststore). Bật **Kafka ACLs**: mỗi service chỉ được cấp quyền `WRITE` đúng topic mình phát và `READ` đúng topic + `ConsumerGroup` của mình.
   - **RabbitMQ**: Bắt buộc dùng TLS (`amqps://`, `ssl.enabled: true`, `verify-hostname: true`). Cấm dùng tài khoản `guest`; tách **User + Virtual Host (vhost)** riêng cho từng hệ thống/môi trường kèm quyền regex `configure / write / read` tối thiểu.

3. **Bảo vệ PII & Secret trong Broker Log / DLQ**:
   - Kafka lưu message nhiều ngày trên đĩa, còn DLQ giữ các bản ghi lỗi rất lâu — đây là điểm rò rỉ PII (CCCD, số điện thoại, token) phổ biến nhất.
   - **Nguyên tắc**:
     - Không đưa secret, mật khẩu, hoặc toàn bộ PII thô vào event; ưu tiên **Claim-Check Pattern** (chỉ gửi `eventId` / `entityId`, Consumer tự truy vấn API/DB có phân quyền nếu cần) hoặc mã hóa field nhạy cảm trước khi publish.
     - Không log toàn văn raw payload ở cấp `ERROR`/`WARN` khi lỗi parse; chỉ log `topic/queue`, `partition/offset`, `messageId`, `correlationId`.
     - Tuyệt đối không hardcode `sasl.jaas.config` hay password trong `application.yml`; inject qua Secret Manager / Vault / biến môi trường.

4. **Chống DoS qua Payload Bomb & Poison Loop**:
   - Giới hạn kích thước message (`max.request.size`, `max.partition.fetch.bytes` ở Kafka; `frame_max` / max body size ở RabbitMQ) để chặn request hàng chục MB làm OOM Consumer.
   - Giới hạn số lần retry + kiểm tra header `x-death` (RabbitMQ) trước khi đẩy vào DLQ.

---

### 6.4 Cấu hình Nâng cao & Tối ưu Hiệu năng (Performance Tuning)

#### A. Tối ưu Spring Kafka ở Throughput cao

1. **Batching & Nén dữ liệu ở Producer**:
   - Tăng `linger.ms` (`5`–`20ms`) và `batch-size` (`64KB`–`128KB`) để Kafka gộp nhiều message nhỏ thành 1 request TCP duy nhất.
   - Bật `compression-type: lz4` (cực nhanh, nhẹ CPU) hoặc `zstd` (tỷ lệ nén cao nhất) → thường giảm **60–80%** băng thông mạng và disk I/O trên Broker.
   - Chú ý `max.block.ms` (mặc định `60000ms`): nếu Broker chết hoặc buffer đầy, `kafkaTemplate.send()` có thể **block luồng HTTP request** tới 60 giây gây nghẽn toàn bộ Tomcat/Web thread pool! Cần hạ `max.block.ms` (vd `3000`–`5000ms`) nếu gửi trực tiếp từ luồng đồng bộ, hoặc tốt nhất là đẩy qua **Outbox**.
2. **Tối ưu Consumer & Giảm Rebalance**:
   - **Batch Listener** (`factory.setBatchListener(true)`) + `fetch.min.bytes` + `fetch.max.wait.ms`: nhận 1 list 50–100 record rồi gọi `JdbcTemplate.batchUpdate` / bulk upsert để giảm 99% số round-trip tới Database.
   - **Cooperative Rebalancing**: Đặt `partition.assignment.strategy=org.apache.kafka.clients.consumer.CooperativeStickyAssignor` để tránh "stop-the-world" toàn Consumer Group khi rolling deploy trên Kubernetes.
   - **Static Group Membership (`group.instance.id`)**: Gắn ID cố định theo pod name (StatefulSet) kết hợp `session.timeout.ms` hợp lý → pod restart nhanh trong vài chục giây sẽ **không kích hoạt rebalance**.
3. **Virtual Threads (Java 21+ / Spring Boot 3.2+ & 4.x)**:
   - Khi bật `spring.threads.virtual.enabled=true`, listener I/O-bound (gọi HTTP/DB nhiều) tiết kiệm rất nhiều RAM. Tuy nhiên cần kiểm tra **DB connection pool (HikariCP)** không bị quá tải bởi concurrency quá cao, và tránh giữ lock `synchronized` lâu ở thư viện cũ gây pin carrier thread.
4. **Non-blocking Retry (`@RetryableTopic`) & Spring Boot 4.x**:
   - Dùng `@RetryableTopic` để tách các message lỗi sang retry topic có delay tăng dần mà **không chặn Partition chính**.
   - *Lưu ý nâng cấp Spring Boot 4.x*: property `spring.kafka.retry.topic.backoff.random` ở bản 3.x đã chuyển sang **`spring.kafka.retry.topic.backoff.jitter`**.

#### B. Tối ưu Spring RabbitMQ (AMQP)

1. **Tách riêng Connection cho Publisher và Consumer**:
   - RabbitMQ áp dụng cơ chế **TCP Backpressure (Credit Flow)** ở mức Connection khi Broker quá tải bộ nhớ/đĩa. Nếu Publisher và Consumer dùng chung 1 `CachingConnectionFactory`, khi Publisher bị Broker siết flow control thì **Consumer trên cùng connection đó cũng bị nghẽn ACK/nhận tin theo (Deadlock luồng xả queue!)**.
   - **Giải pháp Tech Lead**: Tạo 2 `ConnectionFactory` riêng (hoặc dùng `spring.rabbitmq.publisher-returns` với connection riêng qua `RabbitTemplate` và `SimpleRabbitListenerContainerFactory` dùng connection riêng) để Consumer luôn xả được queue khi Broker căng tải.
2. **Tối ưu Channel Cache & Prefetch**:
   - Dùng **1 TCP Connection chia sẻ nhiều Channel** thay vì mở nhiều Connection; tăng `spring.rabbitmq.cache.channel.size` (`25`–`100`) phù hợp với số thread gửi song song.
   - Cân chỉnh `prefetch` theo độ nặng tác vụ (`1`–`10` cho job nặng, `50`–`200` cho job nhẹ) kết hợp `concurrency` / `max-concurrency` để autoscale số consumer thread theo tải.
3. **Consumer Batching & Quorum Queue**:
   - Với throughput cao trên các bản tin nhỏ, bật `BatchingRabbitTemplate` ở Publisher và `batch-listener` (`consumer-batch-enabled: true`, `batch-size`) ở Consumer.
   - Dùng **Quorum Queue** (`x-queue-type: quorum`) kết hợp đặt **`delivery-limit` (`x-delivery-limit`)** ngay ở tầng queue để tự động đẩy poison message sang DLQ mà không cần đếm thủ công ở ứng dụng.
   - *Lưu ý nâng cấp Spring Boot 4.x*: `RabbitRetryTemplateCustomizer` được tách thành **`RabbitTemplateRetrySettingsCustomizer`** và **`RabbitListenerRetrySettingsCustomizer`**; Kafka Streams dùng **`StreamsBuilderFactoryBeanConfigurer`** thay cho `StreamBuilderFactoryBeanCustomizer`.

---

### 6.5 Checklist Go-Live / Review PR cho Technical Lead

- [ ] **Zero Data Loss (Producer)**: Đã xử lý bất đồng bộ + có Outbox hoặc `acks=all` + `enable.idempotence=true` (Kafka) / `publisher-confirm-type=correlated` + `publisher-returns=true` + `mandatory=true` (RabbitMQ) chưa?
- [ ] **Zero Silent Drop / Infinite Loop (Consumer)**: `enable-auto-commit=false` + `ErrorHandlingDeserializer` (Kafka) hoặc `default-requeue-rejected=false` + DLQ/Quorum `x-delivery-limit` (RabbitMQ) đã cấu hình chưa?
- [ ] **Idempotency**: Consumer có an toàn khi nhận lặp cùng 1 `eventId` 2–3 lần (unique key DB / optimistic lock) không?
- [ ] **Deserialization Security**: Đã cấm `trusted.packages="*"` và cấm Java `SimpleMessageConverter` chưa? Có `@Valid` kiểm tra payload đầu vào chưa?
- [ ] **Transport & Auth Security**: Đã bật TLS (`SASL_SSL`/`mTLS` hoặc `amqps://`), ACL/vhost theo Least Privilege, và ẩn PII/secret khỏi log & DLQ chưa?
- [ ] **Backpressure & Scaling**: Đã tinh chỉnh `prefetch` / `max.poll.records` / `max.poll.interval.ms` / `concurrency` khớp với số Partition và DB connection pool chưa?
- [ ] **Observability & Graceful Shutdown**: Đã có Correlation ID (`traceId` qua Micrometer/OpenTelemetry header propagation), metric **Consumer Lag** / **Queue Depth + DLQ alert**, và `server.shutdown=graceful` chưa?

---

## 7. Summary Ghi Nhớ Nhanh, Điểm Dễ Nhầm Lẫn & Câu Hỏi Phỏng Vấn Senior / Tech Lead

### 7.1 Cheat Sheet — Ghi nhớ trong 30 giây

| Chủ đề | Câu chốt để nhớ ngay |
|---|---|
| **Queue vs Broker** | **Queue** là hàng đợi 1-to-1; **Broker** là middleware đứng giữa điều phối nhiều Queue/Topic + Routing + Pub/Sub. |
| **AMQP** | Là **giao thức** (như HTTP), không phải phần mềm. RabbitMQ cài đặt chủ yếu AMQP 0-9-1; **Kafka không dùng AMQP**. |
| **RabbitMQ vs Kafka** | **RabbitMQ**: Push, xóa sau khi ACK, mạnh về Routing & Job Retry. **Kafka**: Pull theo Offset, giữ Log để Replay, mạnh về Streaming & Ordering theo Partition. |
| **ACK / NACK** | Chống mất tin nhắn (**At-Least-Once**), không chống trùng tin nhắn — bắt buộc đi kèm **Idempotency** ở Consumer. |
| **Thay thế ACK/NACK** | **Offset Commit** (Kafka), **Visibility Timeout + Lease** (SQS/`pg-boss`), **DB State Machine** (`SKIP LOCKED`), **Auto-ACK** (Fire-and-Forget). |
| **Tự build từ đầu** | **ACK/NACK / Offset Store** nằm ở **Bước 5 (Reliability & State Tracking)** — sau Transport (1), Storage (2), Routing (3), Dispatch (4), và trước Clustering (6). |
| **Spring Kafka bẫy lớn** | Bọc `ErrorHandlingDeserializer`, tắt `use.type.headers` (hoặc khóa `trusted.packages`), `acks=all` + Outbox, không chạy async không kiểm soát trong `@KafkaListener`. |
| **Spring RabbitMQ bẫy lớn** | Bật `publisher-confirm-type=correlated` + `publisher-returns=true` + `mandatory=true`, đặt **`default-requeue-rejected=false`** + DLQ, tách Connection Publisher/Consumer. |

---

### 7.2 Những vấn đề cực kỳ dễ nhầm lẫn (Common Pitfalls)

1. **Nhầm 1: "Kafka dùng giao thức AMQP giống RabbitMQ"**
   - **Thực tế**: Kafka dùng **giao thức nhị phân riêng trên TCP** tối ưu cho batching và zero-copy (`sendfile`), hoàn toàn không hỗ trợ AMQP.
2. **Nhầm 2: "Có ACK/NACK là đạt Exactly-Once Delivery (không bao giờ xử lý trùng)"**
   - **Thực tế**: ACK/NACK chỉ đảm bảo **At-Least-Once**. Nếu Consumer đã ghi DB thành công nhưng sập/rớt mạng ngay trước khi gửi ACK, Broker sẽ gửi lại message → Consumer chạy lại lần 2. Để tránh sai lệch nghiệp vụ, bắt buộc phải thiết kế **Idempotent Consumer**.
3. **Nhầm 3: "RabbitMQ có thể đọc lại lịch sử message sau khi ACK như Kafka"**
   - **Thực tế**: Trong RabbitMQ (queue truyền thống), message sau khi ACK sẽ bị xóa khỏi queue. Muốn replay sự kiện cũ cho service mới, bạn phải dùng kiến trúc log-based như Kafka (hoặc RabbitMQ Streams — một tính năng riêng biệt với classic queue).
4. **Nhầm 4: "Tăng thật nhiều Consumer trong Kafka Consumer Group là tăng tốc vô hạn"**
   - **Thực tế**: Trong 1 Consumer Group, mỗi Partition tại một thời điểm chỉ được gán cho **tối đa 1 Consumer**. Nếu Topic có 4 Partition mà bạn bật 10 Consumer trong cùng Group, sẽ có 6 Consumer ngồi rảnh hoàn toàn.
5. **Nhầm 5: "Gặp lỗi cứ NACK với `requeue=true` về queue cho an toàn" (hoặc quên cấu hình Spring AMQP)**
   - **Thực tế**: Nếu message bị lỗi dữ liệu vĩnh viễn (*poison pill* — sai schema, JSON hỏng, vi phạm logic), `requeue=true` lập tức đẩy nó vào vòng lặp vô tận, đốt 100% CPU và làm nghẽn toàn bộ queue. Đặc biệt trong Spring Boot RabbitMQ, **`default-requeue-rejected` mặc định là `true`** — Tech Lead phải luôn kiểm tra đặt về `false` kèm DLQ.
6. **Nhầm 6: "Lưu DB xong rồi mới gọi `broker.publish()` trong cùng API handler là an toàn"**
   - **Thực tế (Dual-Write Problem)**: Nếu DB commit xong mà mạng tới Broker đứt (hoặc ngược lại), dữ liệu 2 nơi sẽ lệch nhau vĩnh viễn. Giải pháp chuẩn là **Transactional Outbox Pattern**.
7. **Nhầm 7: "AMQP 0-9-1 và AMQP 1.0 giống nhau, chỉ là bản nâng cấp nhỏ"**
   - **Thực tế**: AMQP 0-9-1 định nghĩa chặt mô hình `Exchange → Binding → Queue` bên trong Broker; còn AMQP 1.0 bỏ hẳn các khái niệm đó khỏi chuẩn, chỉ chuẩn hóa tầng giao thức vận chuyển ngang hàng (node/link/frame).
8. **Nhầm 8 (Spring Boot): "`AcknowledgeMode.AUTO` của Spring RabbitMQ là tự động mất message không cần ACK"**
   - **Thực tế**: `AUTO` trong Spring AMQP là **container tự gửi `basic.ack` sau khi `@RabbitListener` chạy thành công** (và `basic.nack` khi có exception) — đây mới là chế độ an toàn mặc định. `NONE` mới là tắt ACK (tương đương At-Most-Once).

---

### 7.3 Câu hỏi phỏng vấn Senior / Technical Lead (kèm hướng trả lời chuẩn)

#### Q1. Làm sao xử lý bài toán Dual-Write: đảm bảo DB đã commit thì event chắc chắn tới Broker (RabbitMQ/Kafka)?
- **Bẫy thường gặp**: Nói *"dùng try/catch hoặc wrap `publish()` vào trong DB transaction rồi rollback DB nếu publish lỗi"* (vẫn sai khi `publish()` thành công nhưng lúc DB `COMMIT` bị crash/timeout).
- **Hướng trả lời Senior**:
  - Dùng **Transactional Outbox Pattern**: trong cùng một ACID transaction với bảng nghiệp vụ, ghi thêm 1 dòng vào bảng `outbox_events`.
  - Dùng một **Outbox Relay** (polling `SKIP LOCKED` hoặc **CDC** như Debezium đọc WAL/binlog) để đẩy event sang Broker và đánh dấu đã gửi.
  - Vì relay có thể gửi lặp khi crash giữa lúc publish và mark-sent, kết hợp thêm **Idempotent Consumer** ở đầu nhận để đạt *Effectively-Once*.

#### Q2. Consumer xử lý xong nghiệp vụ (vd: cộng tiền / trừ kho) nhưng mất mạng trước khi gửi ACK hoặc commit Offset. Làm sao chống xử lý trùng?
- **Hướng trả lời Senior**:
  - Phân biệt rõ **tầng giao vận** (*At-Least-Once*) và **tầng nghiệp vụ** (*Idempotent Processing*).
  - Gắn `event_id` / `idempotency_key` duy nhất cho mỗi message.
  - Ở Consumer, dùng **cùng 1 DB Transaction** để vừa ghi nghiệp vụ vừa `INSERT INTO processed_events(event_id)` (có `UNIQUE` constraint). Nếu gặp lỗi duplicate key (`23505` trong PostgreSQL), rollback transaction và gửi **ACK** ngay để kết thúc message.
  - Có thể đặt Redis `SET NX` làm lớp lọc nhanh phía trước, nhưng `UNIQUE` constraint ở DB mới là chốt chặn cuối cùng chống race condition.

#### Q3. Làm sao scale nhiều Consumer song song mà vẫn giữ đúng thứ tự xử lý theo từng thực thể (`studentId`, `orderId`)?
- **Hướng trả lời Senior**:
  - **Với Kafka**: Đặt Partition Key = `studentId` (hoặc `orderId`). Kafka hash key để toàn bộ event của cùng 1 entity luôn rơi vào đúng 1 Partition, và mỗi Partition chỉ có 1 Consumer trong Group đọc tuần tự. Cần nhắc đến rủi ro **Hot Key / Data Skew** (1 key quá nhiều traffic làm 1 Partition quá tải) và chọn trước số Partition hợp lý vì tăng Partition về sau làm đổi hàm băm key.
  - **Với RabbitMQ**: Queue thường có nhiều Consumer sẽ mất thứ tự ngay khi tốc độ xử lý khác nhau hoặc có message bị retry. Giải pháp là shard thành nhiều Queue bằng **Consistent Hashing Exchange** kết hợp **Single Active Consumer (`x-single-active-consumer`)** trên từng shard queue.

#### Q4. Khi gặp Poison Message (message lỗi vĩnh viễn làm crash Consumer), cơ chế xử lý ở RabbitMQ và Kafka khác nhau thế nào?
- **Hướng trả lời Senior**:
  - **RabbitMQ**: Nhờ ACK/NACK độc lập từng message, Consumer chỉ cần `NACK(requeue=false)` (hoặc check header `x-death` quá `N` lần) để đẩy riêng message đó sang **DLQ**, các message khác vẫn chạy bình thường. Muốn retry có độ trễ thì dùng **TTL + Dead-Letter Exchange (DLX)** hoặc plugin delayed exchange.
  - **Kafka**: Không có NACK cho 1 message đơn lẻ; nếu dừng ở offset lỗi thì toàn bộ Partition phía sau bị tắc (**Head-of-Line Blocking**). Hướng xử lý:
    - Nếu *không bắt buộc strict ordering*: dùng chuỗi **Non-blocking Retry Topics** (`topic-retry-5s` → `topic-retry-1m` → `topic-dlt`) rồi vẫn commit offset trên topic chính.
    - Nếu *bắt buộc strict ordering*: tạm dừng (`pause`) partition đó và retry tại chỗ với backoff + alert, hoặc đánh dấu thực thể ở trạng thái blocked rồi đẩy lỗi ra DLT.

#### Q5. Trong Kafka, bật `enable.auto.commit=true` hoặc xử lý 1 batch quá lâu vượt `max.poll.interval.ms` gây ra hậu quả gì?
- **Hướng trả lời Senior**:
  - **Auto-commit**: Mặc định commit theo chu kỳ thời gian (`auto.commit.interval.ms`), độc lập với việc code bạn xử lý xong chưa → nếu commit xong trước khi xử lý xong và Consumer crash → **mất dữ liệu** (At-Most-Once ngầm).
  - **Vượt `max.poll.interval.ms`**: Group Coordinator coi Consumer đã treo → kích hoạt **Rebalance**, thu hồi Partition giao cho Consumer khác → **xử lý trùng** và nếu Consumer mới cũng xử lý chậm tương tự sẽ tạo ra **Rebalance Storm** (cụm kẹt cứng).
  - **Cách khắc phục**: Tắt `enable.auto.commit`, xử lý xong mới `commitSync`/`commitAsync` thủ công; giảm `max.poll.records`, tăng `max.poll.interval.ms` hoặc đẩy việc nặng sang worker thread pool kèm `pause()`/`resume()` đúng cách.

#### Q6. So sánh Backpressure & rủi ro sập Broker khi Consumer chậm hơn Producer rất nhiều ở RabbitMQ vs Kafka?
- **Hướng trả lời Senior**:
  - **RabbitMQ**: Queue giữ metadata/message trong RAM; khi Consumer chậm mà thiếu giới hạn `prefetch` (`basic.qos`) hoặc queue không giới hạn `x-max-length` / TTL, RAM Broker tăng vọt → chạm *Memory High Watermark* → RabbitMQ kích hoạt flow control **block toàn bộ Publisher**.
  - **Kafka**: Ghi tuần tự ra đĩa với retention cố định nên Consumer chậm không làm Broker sập RAM; tuy nhiên nếu Consumer lag tụt quá lâu vượt `retention.ms` / `retention.bytes`, dữ liệu chưa kịp đọc sẽ bị xóa mất.

#### Q7. Khi nào nên dùng Job Queue trên PostgreSQL (`pg-boss` như dự án hiện tại) thay vì dựng RabbitMQ/Kafka, và điểm gãy (bottleneck) nằm ở đâu?
- **Hướng trả lời Senior**:
  - **Nên dùng PostgreSQL Queue** khi quy mô MVP/trung bình (vài trăm – vài nghìn job/phút), muốn **zero extra infra**, và muốn ghi job nguyên tử trong cùng transaction DB.
  - **Điểm gãy khi scale**:
    1. Tranh chấp **DB connection pool** và IOPS với nghiệp vụ chính.
    2. **Table bloat / Autovacuum nặng** do bảng queue `INSERT` và `UPDATE/DELETE` liên tục (gây phình dead tuples).
    3. Overhead của **polling** (`SELECT ... FOR UPDATE SKIP LOCKED`) làm tăng độ trễ và tải CPU DB.
    4. Thiếu khả năng **event replay** và **multi-consumer fan-out** tốc độ cao như Kafka.

#### Q8. Nếu tự xây một Broker kiểu RabbitMQ từ đầu, làm sao kiểm tra timeout của hàng triệu message `in_flight` chưa ACK mà không phải quét toàn bảng `O(N)` mỗi giây?
- **Hướng trả lời Senior**:
  - Dùng kết hợp **HashMap** (`delivery_tag → node_metadata`) để `ACK` / `NACK` đạt **`O(1)`**, và cấu trúc **Hashed Timing Wheel** (hoặc **Min-Heap** sắp theo `expires_at`) để chỉ kiểm tra đúng các bucket/phần tử tới hạn trong `O(1)` amortize (hoặc `O(log N)`) thay vì full-scan toàn bộ `in_flight`.
  - Đồng thời gắn mỗi socket/connection của Consumer một danh sách `delivery_tags` đang giữ để khi TCP disconnect đột ngột có thể thu hồi và requeue ngay lập tức mà không cần đợi hết timeout.

#### Q9 (Spring Boot + Kafka). Tại sao đã cấu hình `DefaultErrorHandler` + DLQ nhưng Consumer vẫn crash lặp vô tận khi nhận phải 1 message sai định dạng JSON?
- **Hướng trả lời Tech Lead**:
  - Do `JsonDeserializer` chạy ở tầng `poll()` **trước khi** record đi vào listener container, nên `SerializationException` không tự lọt vào luồng xử lý thông thường của listener trừ khi được bọc đúng cách.
  - Phải bọc key/value deserializer bằng **`ErrorHandlingDeserializer`** (nhờ đó exception được gắn vào header record để `DefaultErrorHandler` bắt được và chuyển sang `DeadLetterPublishingRecoverer` hoặc bỏ qua, rồi commit offset đi tiếp).

#### Q10 (Spring Boot + RabbitMQ). Vì sao hệ thống bị mất message âm thầm khi gửi bằng `RabbitTemplate`, hoặc Consumer bỗng nhiên treo toàn bộ dù RabbitMQ báo Ready = 0?
- **Hướng trả lời Tech Lead**:
  - **Mất âm thầm ở Publisher**: Thiếu `publisher-confirm-type: correlated` (chỉ xác nhận tới Exchange) và `publisher-returns: true` + `template.mandatory: true` (phát hiện message không route được tới Queue nào).
  - **Treo toàn bộ Consumer / OOM**: Hoặc dùng `AcknowledgeMode.MANUAL` nhưng quên `basicAck`/`basicNack` trong nhánh `catch` làm toàn bộ message chuyển sang `Unacked` chạm trần `prefetch`; hoặc Publisher và Consumer dùng **chung 1 TCP Connection** nên khi RabbitMQ kích hoạt memory/disk alarm block connection Publisher thì Consumer cũng bị khóa lây (cách giải: tách 2 `ConnectionFactory` riêng).

#### Q11 (Bảo mật Spring Messaging). Nêu 2 lỗ hổng bảo mật nghiêm trọng nhất khi cấu hình Deserializer / Converter trong Spring Kafka & Spring RabbitMQ và cách phòng tránh?
- **Hướng trả lời Tech Lead**:
  - **Rủi ro RCE / Class Injection**:
    1. Spring RabbitMQ dùng `SimpleMessageConverter` mặc định cho phép **Java Deserialization (`ObjectInputStream`)** → dễ bị RCE gadget chain nếu queue nhận dữ liệu không tin cậy.
    2. Spring Kafka để `spring.json.trusted.packages: "*"` kèm `use.type.headers: true` → attacker giả mạo header `__TypeId__` để ép instantiate class ngoài ý muốn.
  - **Cách phòng tránh**: Thay bằng JSON converter (`Jackson2JsonMessageConverter` / JSON serializer tương ứng), đặt `use.type.headers: false` + chỉ định cứng `value.default.type` (hoặc whitelist đúng 1 package DTO), kết hợp Schema Registry, `@Valid`, và bật `SASL_SSL`/`mTLS` + ACLs/vhost.

#### Q12 (Hiệu năng Spring Boot). Khi rolling deploy service Spring Boot Kafka trên Kubernetes có hàng trăm nghìn event/phút, làm sao không bị lag tăng vọt do Rebalance và HTTP thread bị treo?
- **Hướng trả lời Tech Lead**:
  - Dùng **`CooperativeStickyAssignor`** thay cho Eager Assignor để chỉ di chuyển các partition cần thiết (không stop-the-world toàn Consumer Group).
  - Bật **Static Group Membership** (`group.instance.id` theo tên StatefulSet pod) để pod restart nhanh không kích hoạt rebalance.
  - Ở Producer, hạ `max.block.ms` (tránh treo HTTP thread 60s khi Kafka sự cố), bật `lz4`/`zstd` + `linger.ms`, hoặc đẩy sang Outbox; ở Consumer dùng **Batch Listener** + `JdbcTemplate.batchUpdate` để giảm số lần chạm DB.
