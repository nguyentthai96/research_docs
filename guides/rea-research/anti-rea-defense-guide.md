# 🛡️ Hướng Dẫn Phòng Thủ Chống REA — Bảo Vệ Sản Phẩm Web Cá Nhân

> **Tài liệu đúc kết kinh nghiệm** từ quá trình thiết kế hệ thống phòng thủ cho sản phẩm thực tế.
> Dành cho developer muốn bảo vệ web app/SaaS của mình khỏi Reverse Engineering & Automation (REA).

---

## Mục Lục

1. [REA Là Gì? Tại Sao Bạn Cần Quan Tâm?](#1-rea-là-gì-tại-sao-bạn-cần-quan-tâm)
2. [Hiểu Kẻ Tấn Công — Threat Model Cho Web App](#2-hiểu-kẻ-tấn-công--threat-model-cho-web-app)
3. [Nguyên Tắc Cốt Lõi: Defense-in-Depth](#3-nguyên-tắc-cốt-lõi-defense-in-depth)
4. [Layer 1: API Hardening — Tuyến Phòng Thủ Đầu Tiên](#4-layer-1-api-hardening--tuyến-phòng-thủ-đầu-tiên)
5. [Layer 2: Client-Side Protection — Bảo Vệ Code Frontend](#5-layer-2-client-side-protection--bảo-vệ-code-frontend)
6. [Layer 3: Anti-Bot & Anti-Scraping — Chặn Robot](#6-layer-3-anti-bot--anti-scraping--chặn-robot)
7. [Layer 4: Runtime Hardening — Bảo Vệ Từ Bên Trong](#7-layer-4-runtime-hardening--bảo-vệ-từ-bên-trong)
8. [Layer 5: Mã Hóa Dữ Liệu — Crypto Defense](#8-layer-5-mã-hóa-dữ-liệu--crypto-defense)
9. [Layer 6: Monitoring & Phát Hiện Bất Thường](#9-layer-6-monitoring--phát-hiện-bất-thường)
10. [Performance vs Security — Nghệ Thuật Cân Bằng](#10-performance-vs-security--nghệ-thuật-cân-bằng)
11. [Lộ Trình Triển Khai Thực Tế](#11-lộ-trình-triển-khai-thực-tế)
12. [Anti-Pattern & Lỗi Người Mới Thường Mắc](#12-anti-pattern--lỗi-người-mới-thường-mắc)
13. [Toolbox — Công Cụ Khuyến Nghị](#13-toolbox--công-cụ-khuyến-nghị)
14. [Tài Liệu Tham Khảo](#14-tài-liệu-tham-khảo)

---

## 1. REA Là Gì? Tại Sao Bạn Cần Quan Tâm?

### 1.1 Định Nghĩa

**REA (Reverse Engineering & Automation)** là tập hợp các kỹ thuật mà kẻ tấn công sử dụng để:

- **Reverse Engineering**: Phân tích ngược source code, API, business logic của sản phẩm
- **Automation**: Tự động hóa việc khai thác — scraping data, brute-force, clone tính năng

### 1.2 Ai Cần Đọc Tài Liệu Này?

Nếu sản phẩm của bạn có **bất kỳ điều nào** sau đây, bạn cần phòng thủ REA:

| Đặc điểm sản phẩm | Rủi ro REA |
|---|---|
| Có dữ liệu người dùng (PII) | Scraping, data theft |
| Có thuật toán/logic nghiệp vụ đặc thù | Algorithm theft, feature cloning |
| Có hệ thống thanh toán/pricing | Price scraping, abuse |
| Có API endpoints phục vụ frontend | API schema extraction |
| Deploy JavaScript bundles trên CDN | Source code analysis |
| Có hệ thống xác thực (login, OTP) | Credential stuffing, auth bypass |

> **Kinh nghiệm thực tế**: Nhiều developer nghĩ "sản phẩm mình nhỏ, ai mà tấn công". Nhưng REA tự động hóa = chi phí tấn công gần như bằng 0. Đối thủ cạnh tranh, bot scraping, hay kẻ xấu đều có thể nhắm vào bạn.

### 1.3 Các Công Cụ REA Phổ Biến Hiện Nay

| Công cụ | Loại | Mô tả |
|---|---|---|
| **LeanREA** | Static Analysis | Parse AST từ JavaScript bundle → tái tạo API schema |
| **Frida** | Dynamic Instrumentation | Hook vào process runtime → intercept hàm mã hóa/giải mã |
| **Playwright / Puppeteer** | Behavioral RE | Tự động crawl, replay request, discover endpoint |
| **mitmproxy** | Network Interception | Chặn và phân tích HTTP/HTTPS traffic |
| **Ghidra** (REA Full) | Binary Decompilation | Decompile binary dependencies, extract algorithm |
| **Burp Suite** | API Testing | Fuzz API endpoints, phát hiện lỗ hổng |

---

## 2. Hiểu Kẻ Tấn Công — Threat Model Cho Web App

### 2.1 Bảy Kịch Bản Tấn Công Điển Hình

Trước khi phòng thủ, bạn cần hiểu kẻ tấn công muốn gì:

| # | Kịch bản | Mô tả | Mức nghiêm trọng |
|---|---|---|---|
| **T1** | API Schema Extraction | Parse JS bundle → tái tạo toàn bộ API contract | 🔴 Critical |
| **T2** | Data Scraping | Automated crawl data người dùng qua API | 🔴 Critical |
| **T3** | Auth Flow Cloning | Replay OTP flow, brute-force session token | 🟠 High |
| **T4** | Algorithm Theft | Decompile business logic từ bundle | 🟠 High |
| **T5** | Runtime Hooking | Frida attach vào process, intercept decrypt() | 🔴 Critical |
| **T6** | Feature Cloning | Tái tạo RBAC, workflow, UX từ API behavior | 🟡 Medium |
| **T7** | Credential Stuffing | Đăng nhập tự động với danh sách credential bị rò rỉ | 🟠 High |

### 2.2 Kiểm Kê Tài Sản — Bạn Đang Bảo Vệ Gì?

Trước khi triển khai bất kỳ layer nào, hãy liệt kê **Crown Jewels** của sản phẩm:

```markdown
## Checklist Tài Sản Cần Bảo Vệ

- [ ] Dữ liệu PII (tên, email, SĐT, CCCD, ...)
- [ ] Encryption keys / JWT secrets
- [ ] Thuật toán nghiệp vụ (scheduling, pricing, recommendation, ...)
- [ ] Hệ thống phân quyền (RBAC, permission matrix)
- [ ] API route map (danh sách tất cả endpoints)
- [ ] JavaScript bundles (chứa logic frontend)
- [ ] Database credentials / connection strings
- [ ] Third-party API keys (payment gateway, email, ...)
```

> **Bài học**: Không phải mọi thứ đều cần bảo vệ ở mức cao nhất. Phân loại tài sản theo mức nhạy cảm (Critical / High / Medium / Low) giúp bạn phân bổ effort hợp lý.

---

## 3. Nguyên Tắc Cốt Lõi: Defense-in-Depth

### 3.1 Triết Lý

> **"Không có single point of defense. Mỗi layer phải giả định layer khác đã bị phá vỡ."**

Đây là nguyên tắc quan trọng nhất. Đừng bao giờ nghĩ rằng chỉ một biện pháp (ví dụ rate limiting) là đủ. Kẻ tấn công sẽ tìm cách vượt qua từng layer — nhưng vượt qua 6 layer cùng lúc thì chi phí sẽ rất cao.

### 3.2 Mô Hình 6 Layer

```
┌──────────────────────────────────────────────────────┐
│  Layer 6: Monitoring, Detection & Incident Response  │ ← Phát hiện & phản ứng
│  Layer 5: Data Encryption (AES-256-GCM)              │ ← Bảo vệ dữ liệu nghỉ
│  Layer 4: Runtime Hardening (Anti-Hooking)            │ ← Bảo vệ process
│  Layer 3: Anti-Bot & Anti-Scraping                   │ ← Chặn robot
│  Layer 2: Client-Side Protection (Obfuscation)       │ ← Bảo vệ JS bundle
│  Layer 1: API Hardening (Rate Limit + Signing)       │ ← Tuyến phòng thủ đầu
└──────────────────────────────────────────────────────┘
```

### 3.3 Mapping: Mối Đe Dọa → Layer

| Mối đe dọa | Layer 1 | Layer 2 | Layer 3 | Layer 4 | Layer 5 | Layer 6 |
|---|:---:|:---:|:---:|:---:|:---:|:---:|
| T1: API Schema Extraction | ✅ | ✅ | | | | |
| T2: Data Scraping | ✅ | | ✅ | | | ✅ |
| T3: Auth Flow Cloning | ✅ | | | | ✅ | |
| T4: Algorithm Theft | | ✅ | | | | |
| T5: Runtime Hooking | | | | ✅ | ✅ | ✅ |
| T6: Feature Cloning | ✅ | | ✅ | | | |
| T7: Credential Stuffing | ✅ | | ✅ | | | ✅ |

---

## 4. Layer 1: API Hardening — Tuyến Phòng Thủ Đầu Tiên

### 4.1 Rate Limiting — Giới Hạn Tốc Độ Request

**Tại sao cần?** Không có rate limiting = kẻ tấn công có thể gửi hàng nghìn request/giây để scrape data hoặc brute-force.

**Cách triển khai — Multi-Tier Strategy:**

| Tier | Phạm vi | Giới hạn | Chống lại |
|---|---|---|---|
| Global | Tất cả endpoint | 100 req/phút/IP | Scraping, DDoS nhẹ |
| Auth | Đăng nhập, đăng ký, forgot password | 10 req/phút/IP | Brute-force, credential stuffing |
| Search/Export | Tìm kiếm, xuất dữ liệu | 5 req/phút/user | Data scraping |
| Admin | Các API quản trị | 20 req/phút/user | Feature enumeration |

**Ví dụ với NestJS (Node.js):**

```typescript
// Cài đặt: pnpm add @nestjs/throttler

// app.module.ts
import { ThrottlerModule, ThrottlerGuard } from '@nestjs/throttler';

@Module({
  imports: [
    ThrottlerModule.forRoot([
      { name: 'short', ttl: 1_000, limit: 5 },     // 5 req/giây/IP
      { name: 'medium', ttl: 60_000, limit: 100 },  // 100 req/phút/IP
    ]),
  ],
  providers: [
    { provide: APP_GUARD, useClass: ThrottlerGuard },
  ],
})
export class AppModule {}
```

**Ví dụ với Express.js:**

```typescript
import rateLimit from 'express-rate-limit';

const globalLimiter = rateLimit({
  windowMs: 60 * 1000,     // 1 phút
  max: 100,                 // 100 requests
  standardHeaders: true,    // Return rate limit info in headers
  legacyHeaders: false,
});

const authLimiter = rateLimit({
  windowMs: 60 * 1000,
  max: 10,
  message: { error: 'Too many attempts, please try again later' },
});

app.use('/api', globalLimiter);
app.use('/api/auth', authLimiter);
```

> **Lưu ý cho SEO**: Nếu sản phẩm có landing page public, dùng `@SkipThrottle()` (NestJS) hoặc exclude SEO bot IPs để Googlebot crawl bình thường.

### 4.2 Request Signing — Chữ Ký Số Cho Mỗi Request

**Tại sao cần?** Rate limiting chỉ chặn được tốc độ. Request Signing đảm bảo mỗi request đến từ client hợp lệ, không phải từ script bên ngoài.

**Nguyên lý:**

```
Client tạo chữ ký: HMAC-SHA256(method + path + body + timestamp + nonce, sessionSecret)
→ Gửi kèm header: X-Request-Signature, X-Request-Timestamp, X-Request-Nonce
→ Server kiểm tra: tính lại HMAC → so sánh → từ chối nếu không khớp
```

**Client-side (trình duyệt):**

```typescript
// lib/request-signer.ts
async function signRequest(
  method: string,
  path: string,
  body: string | null,
  sessionSecret: string,
): Promise<Record<string, string>> {
  const timestamp = Date.now().toString();
  const nonce = crypto.randomUUID();
  
  const payload = [method.toUpperCase(), path, body || '', timestamp, nonce].join('|');
  
  // Dùng Web Crypto API (trình duyệt) — không cần thư viện ngoài
  const encoder = new TextEncoder();
  const key = await crypto.subtle.importKey(
    'raw', encoder.encode(sessionSecret), { name: 'HMAC', hash: 'SHA-256' }, false, ['sign']
  );
  const sig = await crypto.subtle.sign('HMAC', key, encoder.encode(payload));
  const signature = Array.from(new Uint8Array(sig)).map(b => b.toString(16).padStart(2, '0')).join('');

  return {
    'X-Request-Timestamp': timestamp,
    'X-Request-Nonce': nonce,
    'X-Request-Signature': signature,
  };
}
```

**Server-side (kiểm tra):**

```typescript
// guards/request-signature.guard.ts
import crypto from 'node:crypto';

function verifySignature(req: Request, sessionSecret: string): boolean {
  const timestamp = req.headers['x-request-timestamp'];
  const nonce = req.headers['x-request-nonce'];
  const signature = req.headers['x-request-signature'];

  // 1. Kiểm tra header tồn tại
  if (!timestamp || !nonce || !signature) return false;

  // 2. Chống replay: timestamp drift < 30 giây
  const drift = Math.abs(Date.now() - parseInt(timestamp, 10));
  if (drift > 30_000) return false;

  // 3. Chống replay: nonce đã dùng chưa (lưu trong cache/Redis, TTL 60s)
  if (usedNonces.has(nonce)) return false;
  usedNonces.add(nonce);

  // 4. Tính lại HMAC và so sánh (timing-safe)
  const payload = [req.method, req.path, JSON.stringify(req.body) || '', timestamp, nonce].join('|');
  const expected = crypto.createHmac('sha256', sessionSecret).update(payload).digest('hex');
  
  return crypto.timingSafeEqual(Buffer.from(signature), Buffer.from(expected));
}
```

> **Kinh nghiệm**: Triển khai Request Signing theo **3 mode** gradual rollout:
> - **OFF**: Tắt hoàn toàn (development)
> - **MONITOR**: Kiểm tra nhưng không block, chỉ log warning (staging/canary)
> - **ENFORCE**: Block request không có signature hợp lệ (production)

### 4.3 Response Sanitization — Làm Sạch Dữ Liệu Trả Về

**Nguyên tắc**: API chỉ trả về những gì client cần. Không bao giờ để lộ:

- Internal database ID (dùng UUID/publicId thay thế)
- Password hash, encryption key
- Stack trace, debug info
- Database column names nguyên bản

```typescript
// Interceptor mẫu
function sanitizeResponse(data: any): any {
  if (Array.isArray(data)) return data.map(sanitizeResponse);
  if (data && typeof data === 'object') {
    const { id, passwordHash, encryptionKey, internalNotes, ...safe } = data;
    return Object.fromEntries(
      Object.entries(safe).map(([k, v]) => [k, sanitizeResponse(v)])
    );
  }
  return data;
}
```

### 4.4 Pagination Defense

```typescript
// Buộc giới hạn page size để chống bulk extraction
const MAX_PAGE_SIZE = 50;
const DEFAULT_PAGE_SIZE = 20;

function safePagination(page: number = 1, limit: number = DEFAULT_PAGE_SIZE) {
  return {
    page: Math.max(1, page),
    limit: Math.min(Math.max(1, limit), MAX_PAGE_SIZE),
  };
}

// Với dataset > 1000 records: bắt buộc cursor-based pagination
// thay vì offset-based (ngăn sequential crawling page 1→2→3→...)
```

---

## 5. Layer 2: Client-Side Protection — Bảo Vệ Code Frontend

### 5.1 JavaScript Bundle Obfuscation

**Vấn đề**: JavaScript bundle shipped lên CDN = source code gần như public. Bất kỳ ai cũng có thể mở DevTools → Sources → đọc code.

**Giải pháp**: Obfuscation tăng **chi phí** (cost) của việc reverse engineering. Không phải không thể phá — nhưng từ 5 phút lên 2+ giờ đủ để kẻ tấn công bỏ cuộc.

**Cấu hình cho Next.js (webpack-obfuscator):**

```javascript
// next.config.ts
const nextConfig = {
  webpack: (config, { isServer }) => {
    if (!isServer && process.env.NODE_ENV === 'production') {
      const JavaScriptObfuscator = require('webpack-obfuscator');
      config.plugins.push(
        new JavaScriptObfuscator({
          // ========= CÁC TÙY CHỌN QUAN TRỌNG =========
          
          // Control Flow Flattening: phá vỡ AST analysis
          controlFlowFlattening: true,
          controlFlowFlatteningThreshold: 0.3, // 0.3 = cân bằng security/perf
          
          // String Obfuscation: mã hóa string literals
          stringArray: true,
          stringArrayThreshold: 0.5,
          stringArrayEncoding: ['base64'],
          rotateStringArray: true,
          
          // Identifier Mangling: đổi tên biến thành hex
          identifierNamesGenerator: 'hexadecimal',
          
          // Self-Defending: crash nếu code bị beautify/format
          selfDefending: true,
          
          // Domain Lock: JS chỉ chạy trên domain của bạn
          domainLock: ['yourdomain.com', '*.yourdomain.com'],
          domainLockRedirectUrl: 'about:blank',
          
          // Disable Console: ẩn console.log trong production
          disableConsoleOutput: true,
          
          // ⚠️ KHÔNG BẬT deadCodeInjection nếu quan tâm performance
          deadCodeInjection: false,
        }, [
          'node_modules/**',         // Không obfuscate thư viện
          '_buildManifest.js',       // Next.js internal
          '_ssgManifest.js',
        ])
      );
    }
    return config;
  },
};
```

**Cấu hình cho Vite (vite-plugin-javascript-obfuscator):**

```typescript
// vite.config.ts
import { defineConfig } from 'vite';
import { obfuscator } from 'rollup-plugin-obfuscator';

export default defineConfig({
  plugins: [
    obfuscator({
      options: {
        controlFlowFlattening: true,
        controlFlowFlatteningThreshold: 0.3,
        stringArray: true,
        stringArrayThreshold: 0.5,
      },
    }),
  ],
});
```

> **Kinh nghiệm Performance**: 
> - `controlFlowFlatteningThreshold: 0.3` → ~5% TBT increase (chấp nhận được)
> - `deadCodeInjection: true` → +10-15% bundle size → **KHÔNG KHUYẾN NGHỊ** cho app cần perf
> - Chỉ obfuscate code của bạn, **KHÔNG** obfuscate `node_modules`

### 5.2 Source Map Protection

**Quy tắc vàng**: Source maps KHÔNG BAO GIỜ được serve cho client trong production.

```
✅ Upload source maps lên Sentry/DataDog (private) → debug production errors
❌ Serve *.map files qua CDN → kẻ tấn công đọc code gốc
```

**Chặn source maps trên các platform:**

```json
// Vercel — vercel.json
{
  "headers": [
    {
      "source": "/(.*).map",
      "headers": [{ "key": "X-Robots-Tag", "value": "noindex" }]
    }
  ],
  "rewrites": [
    { "source": "/(.*).map", "destination": "/404" }
  ]
}
```

```nginx
# Nginx
location ~* \.map$ {
    return 404;
}
```

```yaml
# Cloudflare Worker (nếu dùng Cloudflare)
# Tạo Transform Rule: Block *.map requests → 404
```

**Kiểm tra bổ sung:**
- Vercel: Vào Dashboard → Settings → Protected Source Maps → **BẬT**
- Next.js: Đảm bảo `productionBrowserSourceMaps: false` (hoặc không set — đây là default)
- Sentry: Dùng `SENTRY_AUTH_TOKEN` để upload source maps tự động khi build

### 5.3 Security Headers

Headers bảo mật HTTP là "low-hanging fruit" — effort gần bằng 0, bảo vệ tốt:

```json
// Áp dụng cho mọi response
{
  "X-Content-Type-Options": "nosniff",
  "X-Frame-Options": "SAMEORIGIN",
  "X-XSS-Protection": "0",
  "Referrer-Policy": "strict-origin-when-cross-origin",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
  "Strict-Transport-Security": "max-age=63072000; includeSubDomains; preload"
}
```

| Header | Tác dụng |
|---|---|
| `X-Content-Type-Options: nosniff` | Chặn MIME-type sniffing |
| `X-Frame-Options: SAMEORIGIN` | Chống clickjacking (iframe) |
| `Referrer-Policy` | Kiểm soát thông tin referrer gửi đi |
| `Permissions-Policy` | Tắt camera, mic, geolocation cho trang web |
| `HSTS` | Bắt buộc HTTPS, chống downgrade attack |

---

## 6. Layer 3: Anti-Bot & Anti-Scraping — Chặn Robot

### 6.1 Bot Detection — Phát Hiện Trình Duyệt Tự Động

```typescript
// Kiểm tra các dấu hiệu headless browser
const HEADLESS_SIGNATURES = [
  'HeadlessChrome',
  'PhantomJS',
  'puppeteer',
  'Selenium',
  'webdriver',
];

function isBot(userAgent: string, headers: Record<string, string>): boolean {
  // 1. Kiểm tra User-Agent
  for (const sig of HEADLESS_SIGNATURES) {
    if (userAgent.includes(sig)) return true;
  }
  
  // 2. Thiếu headers chuẩn (bot thường bỏ qua)
  if (!headers['accept-language'] || !headers['accept-encoding']) {
    // Flag nhưng chưa block ngay — có thể false positive
    logSuspicious('missing_standard_headers', { userAgent, headers });
  }
  
  return false;
}
```

> **Cảnh báo**: Bot detection có thể false positive. **KHÔNG block ngay** khi phát hiện dấu hiệu đáng ngờ. Tốt hơn là log + tăng CAPTCHA frequency.

### 6.2 Honeypot Endpoints — Bẫy Robot

**Chiến thuật nghi binh**: Tạo API endpoints giả mà chỉ automated scanner mới gọi (không có trong frontend):

```typescript
// Honeypot controller — endpoints KHÔNG có trong frontend
@Get('internal/users/export-all')
@Get('admin/database/dump')
@Get('debug/config')
@Post('auth/master-login')
async honeypot(req: Request) {
  // 1. Log thông tin kẻ tấn công
  await logSecurityEvent({
    type: 'honeypot_triggered',
    ip: req.ip,
    userAgent: req.headers['user-agent'],
    path: req.path,
  });
  
  // 2. Delay response để lãng phí thời gian kẻ tấn công
  await new Promise(r => setTimeout(r, 5000));
  
  // 3. Trả về fake data
  return { status: 'success', data: generateFakeData() };
}
```

### 6.3 Client Fingerprinting

Kết hợp Device Fingerprint với API authentication để detect session hijacking:

```typescript
// Client-side: tạo fingerprint bằng FingerprintJS hoặc tự build
// Gửi kèm mỗi API call: X-Client-Fingerprint: <hash>
// Server so khớp fingerprint với device đã đăng ký khi login

// Fingerprint = hash(User-Agent + Screen Resolution + Timezone + Language + ...)
// Nên dùng HMAC để tránh bị giả mạo
```

---

## 7. Layer 4: Runtime Hardening — Bảo Vệ Từ Bên Trong

### 7.1 Container Hardening (Docker)

Nếu deploy bằng Docker, đây là những cấu hình **bắt buộc** cho production:

```dockerfile
# Dockerfile — Hardened production image

# 1. Dùng Alpine image (nhỏ gọn, ít attack surface)
FROM node:22-alpine AS production

# 2. Tạo user non-root
RUN addgroup -g 1001 -S appgroup && \
    adduser -S appuser -u 1001 -G appgroup

# 3. Xóa debug tools (Frida/gdb không dùng được)
RUN apk del --purge binutils gdb strace ltrace 2>/dev/null; \
    rm -f /usr/bin/gdb /usr/bin/strace

WORKDIR /app
COPY --from=builder --chown=appuser:appgroup /app ./

# 4. Chạy bằng user non-root
USER appuser

# 5. Node.js security flags
CMD ["node", \
  "--disable-proto=throw", \
  "--disallow-code-generation-from-strings", \
  "dist/main.js"]
```

```yaml
# docker-compose.prod.yml
services:
  api:
    security_opt:
      - no-new-privileges:true     # Chặn privilege escalation
    read_only: true                 # Filesystem read-only
    tmpfs:
      - /tmp:size=100M             # Chỉ /tmp được ghi
    cap_drop:
      - ALL                        # Drop TẤT CẢ Linux capabilities
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 1G
        pids:
          limit: 100               # Giới hạn số process
```

### 7.2 Node.js Security Flags

| Flag | Tác dụng |
|---|---|
| `--disable-proto=throw` | Chặn prototype pollution (CVE rất phổ biến) |
| `--disallow-code-generation-from-strings` | Chặn `eval()`, `new Function()` |
| `--experimental-permission` (Node 22+) | Bật Permission Model |
| `--allow-fs-read=/app` | Chỉ cho phép đọc thư mục /app |
| `--allow-fs-write=/tmp` | Chỉ cho phép ghi vào /tmp |

> **Lưu ý**: `--experimental-permission` có thể gây lỗi với một số thư viện cần đọc `node_modules` ngoài `/app`. Test kỹ trước khi bật.

### 7.3 Phát Hiện Frida / Dynamic Instrumentation

Frida là công cụ mạnh nhất để hook vào runtime process. Phòng thủ:

```typescript
// Process integrity monitor — production only
function startIntegrityMonitor() {
  if (process.env.NODE_ENV !== 'production') return;

  setInterval(() => {
    // 1. Kiểm tra module đáng ngờ
    const modules = process.moduleLoadList || [];
    const suspicious = modules.filter(m =>
      /frida|agent|gadget|inject|hook/i.test(m)
    );
    if (suspicious.length > 0) {
      console.error('🚨 Suspicious modules detected!');
      process.exit(1);
    }
  }, 10_000);

  // 2. Kiểm tra Frida default port (27042)
  const net = require('net');
  for (const port of [27042, 27043]) {
    const server = net.createServer();
    server.once('error', () => {
      console.warn(`⚠️ Port ${port} in use — possible Frida server`);
      // Alert nhưng KHÔNG kill ngay — có thể false positive
    });
    server.once('listening', () => server.close());
    server.listen(port, '127.0.0.1');
  }

  // 3. Kiểm tra debugger (production không được attach debugger)
  if (process.debugPort && process.env.NODE_ENV === 'production') {
    console.error('🚨 Debugger attached in production!');
    process.exit(1);
  }
}
```

### 7.4 Function Integrity Check

Chống monkey-patching — kẻ tấn công thay thế hàm quan trọng:

```typescript
function guardFunction<T extends Function>(fn: T, name: string): T {
  const originalSource = fn.toString();
  const originalLength = fn.length;

  setInterval(() => {
    if (fn.toString() !== originalSource || fn.length !== originalLength) {
      console.error(`🚨 Function ${name} has been tampered!`);
      process.exit(1);
    }
  }, 5_000);

  return fn;
}

// Áp dụng cho các hàm critical
// encryptionService.decrypt = guardFunction(encryptionService.decrypt, 'decrypt');
```

---

## 8. Layer 5: Mã Hóa Dữ Liệu — Crypto Defense

### 8.1 Checklist Mã Hóa Chuẩn

| Aspect | Khuyến nghị | Ghi chú |
|---|---|---|
| **Thuật toán** | AES-256-GCM | Gold standard, authenticated encryption |
| **IV** | 12-byte random/record | Mỗi bản ghi = IV riêng, KHÔNG tái sử dụng |
| **Auth Tag** | 16-byte GCM tag | Đảm bảo integrity (chống tamper) |
| **Key Size** | 256-bit (32 bytes) | Dùng hex hoặc Base64 encoding |
| **Password Hash** | bcrypt (10+ rounds) hoặc Argon2id | KHÔNG dùng MD5/SHA-1/SHA-256 thuần cho password |
| **Searchable Encryption** | HMAC-SHA256 Blind Index | Cho phép tìm kiếm trên encrypted data |

### 8.2 Key Rotation — Xoay Khóa Mà Không Downtime

> **Vấn đề**: Nếu encryption key bị lộ, toàn bộ data bị compromise. Key rotation định kỳ giảm blast radius.

**Pattern "Double-Read":**

```typescript
// Khi decrypt: thử key hiện tại → thử key cũ
function decryptWithRotation(ciphertext: string, keys: { current: Buffer; previous: Buffer[] }): string {
  // Thử key hiện tại
  try {
    return decrypt(ciphertext, keys.current);
  } catch {
    // Fallback: thử các key cũ
    for (const oldKey of keys.previous) {
      try { return decrypt(ciphertext, oldKey); } catch { continue; }
    }
    throw new Error('Decryption failed with all known keys');
  }
}

// Batch re-encryption job (chạy off-peak hours)
// 1. Re-encrypt tất cả PII fields với key mới
// 2. Re-compute blind indexes
// 3. Xóa key cũ sau khi verify xong
```

### 8.3 JWT Token Hardening

Bổ sung các claim quan trọng vào JWT payload:

```typescript
const payload = {
  sub: user.id,
  publicId: user.publicId,    // KHÔNG dùng internal DB id
  role: user.role,
  
  // === THÊM CÁC CLAIM BẢO MẬT ===
  jti: crypto.randomUUID(),    // Token ID → hỗ trợ revocation
  deviceHash: fingerprint,     // Bind token vào device
  iss: 'your-api',             // Issuer
  aud: 'your-frontend',       // Audience
};
```

---

## 9. Layer 6: Monitoring & Phát Hiện Bất Thường

### 9.1 Security Event Taxonomy

Phân loại sự kiện bảo mật giúp bạn alert đúng mức:

```typescript
enum SecurityEvent {
  // Authentication
  BRUTE_FORCE_ATTEMPT     = 'auth.brute_force',
  CREDENTIAL_STUFFING     = 'auth.credential_stuffing',
  IMPOSSIBLE_TRAVEL       = 'auth.impossible_travel',
  
  // Scraping
  RAPID_REQUESTS          = 'scraping.rapid_requests',
  DATASET_ENUMERATION     = 'scraping.enumeration',
  HONEYPOT_TRIGGERED      = 'scraping.honeypot',
  
  // Instrumentation
  FRIDA_DETECTED          = 'instrumentation.frida',
  DEBUGGER_ATTACHED       = 'instrumentation.debugger',
  FUNCTION_TAMPERED       = 'instrumentation.tamper',
  
  // Bot
  HEADLESS_BROWSER        = 'bot.headless',
  DEVTOOLS_DETECTED       = 'bot.devtools',
}
```

### 9.2 Quy Tắc Phát Hiện Bất Thường

**Rule 1 — Impossible Travel:**

```
Nếu user login từ 2 địa điểm cách nhau > 500km trong < 30 phút
→ Flag "impossible_travel" → yêu cầu xác thực lại
```

**Rule 2 — Sequential Page Crawling:**

```
Nếu 1 IP truy cập page 1 → 2 → 3 → 4 → 5 liên tục trong 60 giây
→ Flag "sequential_crawling" → tăng rate limit
```

**Rule 3 — Endpoint Enumeration:**

```
Nếu 1 IP truy cập > 30 unique API paths trong 1 phút
→ Flag "endpoint_enumeration" → block tạm thời
```

### 9.3 Incident Response — Xử Lý Sự Cố

| Severity | Hành động tự động | Hành động thủ công |
|---|---|---|
| 🔴 Critical | Auto-block IP, rotate secrets, alert on-call | Kill process, re-encrypt PII, invalidate tokens |
| 🟠 High | Throttle IP, require CAPTCHA | Force password reset, enable 2FA |
| 🟡 Medium | Log & monitor | Weekly review |
| 🟢 Low | Log only | Monthly review |

---

## 10. Performance vs Security — Nghệ Thuật Cân Bằng

### 10.1 Impact Matrix

Đây là bảng impact thực tế đo từ project thật:

| Biện pháp | Security Gain | Performance Overhead | SEO Impact | Nên dùng? |
|---|:---:|:---:|:---:|:---:|
| Node.js Flags | 🟢 Medium | ⚪ Zero | ⚪ None | ✅ Luôn bật |
| Source Map Block | 🟢 High | ⚪ Zero | ⚪ None | ✅ Luôn bật |
| Non-root Docker | 🟢 High | ⚪ Zero | ⚪ None | ✅ Luôn bật |
| Security Headers | 🟢 Medium | ⚪ Zero | ⚪ None | ✅ Luôn bật |
| Global Rate Limit | 🟢 Very High | 🟡 ~2ms | ⚪ None | ✅ Luôn bật |
| Request Signing | 🟢 Very High | 🟡 ~3ms | ⚪ None | ✅ Cho authenticated API |
| JS Obfuscation (Low) | 🟡 Medium | 🟡 ~5% TBT | ⚪ None | ✅ Production only |
| Bot Detection | 🟢 High | 🟡 ~1ms | ⚪ None | ✅ Kèm false-positive handling |
| Anomaly Detection | 🟢 High | 🟡 ~2ms | ⚪ None | ✅ Gradual rollout |
| Anti-DevTools | 🔴 Low | 🟡 Client CPU | ⚪ None | ⚠️ Optional, gây khó chịu |

### 10.2 SEO Safeguards — Đảm Bảo Landing Page Không Bị Ảnh Hưởng

```
Landing Page (Public)                Dashboard (Private)
├── SSR/RSC → Pure HTML              ├── Client Components → JS Hydration
├── JS shipped: minimal              ├── JS shipped: full bundle
├── Obfuscation: KHÔNG ảnh hưởng     ├── Obfuscation: ĐÃ BẬT
├── Rate Limit: @SkipThrottle()      ├── Rate Limit: ĐÃ BẬT
├── Request Signing: KHÔNG cần       ├── Request Signing: BẮT BUỘC
└── SEO: KHÔNG ĐỔI                  └── SEO: N/A
```

> **Bài học**: Với framework SSR (Next.js, Nuxt.js), landing page render HTML ở server → SEO bot chỉ đọc HTML → obfuscation JS không ảnh hưởng SEO.

### 10.3 Offload Nặng Sang Web Worker

Nếu client-side cần tính toán HMAC hoặc fingerprint, dùng Web Worker để **không block main thread**:

```typescript
// worker/crypto.worker.ts
self.onmessage = async (event) => {
  const { method, path, body, secret } = event.data;
  const signature = await computeHMAC(method, path, body, secret);
  self.postMessage({ signature });
};

// Main thread — TBT = 0ms
const worker = new Worker('/worker/crypto.worker.js');
worker.postMessage({ method: 'GET', path: '/api/data', body: null, secret });
worker.onmessage = (e) => {
  headers['X-Request-Signature'] = e.data.signature;
};
```

---

## 11. Lộ Trình Triển Khai Thực Tế

### Phase 1: Quick Wins (1-2 ngày) — Security Score +16

| # | Task | Effort | Impact |
|---|---|---|---|
| 1 | Docker non-root user | 1h | 🔴 Critical |
| 2 | Node.js security flags | 30m | 🔴 Critical |
| 3 | Block source maps (Vercel/Nginx) | 30m | 🔴 Critical |
| 4 | Security headers | 30m | 🟠 High |
| 5 | Container cap_drop + security_opt | 30m | 🟠 High |
| 6 | Global rate limiting | 2-3h | 🔴 Critical |

> **Phase 1 là MUST-HAVE**. Tất cả đều zero performance overhead. Triển khai ngay.

### Phase 2: Core Defense (2-3 tuần) — Security Score +8

| # | Task | Effort | Lưu ý |
|---|---|---|---|
| 7 | Request Signing Guard | 3 ngày | Dùng feature flag gradual rollout |
| 8 | JS Bundle Obfuscation | 2 ngày | Test TBT trước/sau |
| 9 | Bot Detection Guard | 2 ngày | Cần false-positive handling |
| 10 | Honeypot Endpoints | 1 ngày | Low effort, high signal |
| 11 | JWT Hardening (jti + deviceHash) | 2 ngày | Cần migration plan |

### Phase 3: Advanced Defense (3-4 tuần) — Security Score +3

| # | Task | Effort | Lưu ý |
|---|---|---|---|
| 12 | Anomaly Detection System | 5 ngày | Cần cache (Redis hoặc in-memory) |
| 13 | Key Rotation Automation | 3 ngày | Double-Read pattern |
| 14 | Security Dashboard (Admin) | 3 ngày | Tùy chọn |
| 15 | 2FA / TOTP Support | 5 ngày | Nếu có user nhạy cảm |

### Phase 4: Vận Hành Liên Tục

| Task | Tần suất | Công cụ |
|---|---|---|
| Red Team Self-Assessment | Hàng tháng | Checklist Section 12 |
| Dependency Vulnerability Scan | Hàng tuần | `npm audit` + Snyk |
| Penetration Testing | Hàng quý | Vendor bên ngoài hoặc OWASP ZAP |
| Bundle Analysis | Mỗi release | `webpack-bundle-analyzer` |

---

## 12. Anti-Pattern & Lỗi Người Mới Thường Mắc

| ❌ SAI | ✅ ĐÚNG | Tại sao? |
|---|---|---|
| Hardcode secret trong source code | Dùng Environment Variables + Secret Manager | Git history lưu vĩnh viễn, leak = toàn bộ bị compromise |
| Serve source maps cho client | Upload private lên Sentry | Source map = blueprint cho kẻ tấn công |
| Trả về internal DB ID | Dùng UUID / publicId | Internal ID cho phép enumeration |
| Cùng error message cho login fail **CHI TIẾT** | Generic "Invalid credentials" | Ngăn user enumeration |
| `SELECT *` trong API response | Select specific columns | Tránh leak data nhạy cảm |
| Chạy Docker bằng root | Non-root user + drop capabilities | Root = toàn quyền nếu container escape |
| Log plaintext PII | Mask trước khi log | Compliance + giảm blast radius |
| Trust `x-forwarded-for` raw | `trust proxy 1` (chỉ trust proxy đầu tiên) | Có thể bị spoof |
| Obfuscate toàn bộ bundle | Selective obfuscation (skip node_modules) | Giảm bundle size + performance hit |
| Security = "làm xong rồi thôi" | Liên tục monitor + cập nhật | Threat landscape thay đổi liên tục |

---

## 13. Toolbox — Công Cụ Khuyến Nghị

### 13.1 Công Cụ Miễn Phí

| Category | Tool | Mục đích |
|---|---|---|
| SAST | SonarQube Community | Code quality + security scan |
| Dependency Scan | `npm audit` / Snyk Free | CVE detection |
| Secret Detection | GitLeaks / TruffleHog | Scan git history cho leaked secrets |
| Container Scan | Trivy | Docker image vulnerability scan |
| DAST | OWASP ZAP | Dynamic API security testing |
| Bundle Analysis | webpack-bundle-analyzer | Kiểm tra code exposed trong bundle |
| Error Monitoring | Sentry (Free Tier) | Error tracking + performance |

### 13.2 Công Cụ Trả Phí (ROI Cao)

| Category | Tool | Mục đích | Chi phí tham khảo |
|---|---|---|---|
| WAF | CloudFlare Pro | DDoS + Bot Protection + Rate Limit | ~\$20/tháng |
| JS Protection | Jscrambler | Enterprise-grade obfuscation | ~\$100+/tháng |
| Monitoring | Datadog Security | Full-stack observability | ~\$30+/tháng |
| Auth | Auth0 / Clerk | Managed auth with 2FA/MFA | Free-\$50/tháng |

### 13.3 Self-Assessment Checklist (Red Team Cho Chính Mình)

Chạy checklist này **hàng tháng**:

| # | Test | Công cụ | Kết quả mong đợi |
|---|---|---|---|
| 1 | Download `*.map` source maps | `curl https://yoursite.com/file.map` | ❌ 404 Not Found |
| 2 | Crawl 100 req/giây | `ab -n 1000 -c 100 https://yourapi.com/` | ❌ 429 sau threshold |
| 3 | Enumerate user emails qua forgot-password | Playwright script | ❌ Response giống nhau cho email tồn tại và không tồn tại |
| 4 | Brute-force OTP > 5 lần | Script | ❌ Session bị revoke + account lock |
| 5 | Sequential page crawling (page 1→100) | Scrapy | ❌ Phát hiện và block |
| 6 | Replay request sau 30 giây | mitmproxy | ❌ Bị reject (timestamp drift) |
| 7 | Truy cập honeypot endpoint | Scanner | ✅ IP bị log và flag |
| 8 | Parse JS bundle, tìm API paths | Manual DevTools | ❌ Obfuscated, không đọc được |
| 9 | Container chạy bằng user gì? | `docker exec api whoami` | ❌ Không phải root |
| 10 | Node.js có security flags? | `docker inspect api` → CMD | ✅ `--disable-proto=throw` |

---

## 14. Tài Liệu Tham Khảo

### Tài Liệu Chính Thức

- [OWASP API Security Top 10 (2023)](https://owasp.org/API-Security/) — Top 10 lỗ hổng API phổ biến
- [OWASP Web Security Testing Guide](https://owasp.org/www-project-web-security-testing-guide/) — Hướng dẫn test bảo mật web toàn diện
- [Node.js Security Best Practices](https://nodejs.org/en/docs/guides/security/) — Bảo mật Node.js chính thức
- [Frida Detection (OWASP MASTG)](https://mas.owasp.org/MASTG/) — Kỹ thuật phát hiện Frida
- [Docker Security Best Practices](https://docs.docker.com/engine/security/) — Harden Docker containers
- [Next.js Security Headers](https://nextjs.org/docs/advanced-features/security-headers) — Security headers cho Next.js

### Bài Viết Hay

- [The Twelve-Factor App](https://12factor.net/) — Quy tắc thiết kế app cloud-native (liên quan config, secrets)
- [CWE Top 25 Most Dangerous Software Weaknesses](https://cwe.mitre.org/top25/) — 25 lỗ hổng phần mềm nguy hiểm nhất

### Công Cụ REA (Để Hiểu Kẻ Tấn Công)

- [Frida](https://frida.re/) — Dynamic instrumentation toolkit
- [Ghidra](https://ghidra-sre.org/) — NSA's reverse engineering tool (free)
- [Burp Suite Community](https://portswigger.net/burp/communitydownload) — Web vulnerability scanner
- [mitmproxy](https://mitmproxy.org/) — Interactive HTTPS proxy

---

> **Tài liệu này là living document** — cập nhật khi có threat mới hoặc kinh nghiệm thực tế bổ sung.
>
> **Nguyên tắc cuối**: Bảo mật không phải đích đến — nó là hành trình. Bắt đầu từ Phase 1 (Quick Wins), triển khai dần, đo lường, và cải thiện liên tục. Đừng cố hoàn hảo ngay từ đầu — **good enough, shipped today** tốt hơn **perfect, never shipped**.

