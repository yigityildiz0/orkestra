# Kaynak künyeleri

Diğer belgelerdeki kısa atıfların (`Yazar Yıl`) karşılığı. Düzey: **A** bağımsız/akademik ölçüm, **A-** tek çalışma ya da ön baskı, **B** satıcı iç testi ya da mühendislik yazısı, **C** yalnız tavsiye, **T** türetilmiş.

Durum sütunu:
- **ID (doğrulanmadı):** tanımlayıcı bellekten ya da önceki araştırma notundan geldi; `orkestra güncelle tam` sırasında bağlantı açılarak doğrulanmalıdır.
- **künye eksik:** atıf metinde var, tam künye kayıtlı değil. Uydurma tanımlayıcı yazılmadı; bulunana kadar bu satıra dayanan kural "denenebilir" sayılır.

Model puanları ve fiyatlar burada değil, kaynak bağlantısı ve okuma tarihiyle `data/modeller.json` içindedir.

## Bölme, çok ajan, planlama

| Kısa atıf | Konu | Düzey | Tanımlayıcı | Durum |
|---|---|---|---|---|
| Kim 2025 | Ajan sistemlerinde ölçekleme; paralel ve sıralı işte bölmenin etkisi, merkezi doğrulama | A | - | künye eksik |
| Anthropic 2025 | Çok ajanlı araştırma sistemi mühendislik yazısı (token çarpanları, kapsam satırı) | B | anthropic.com/engineering/multi-agent-research-system | ID (doğrulanmadı) |
| Cognition 2025 | Çok ajan karşıtı mühendislik yazısı (örtük kararların paylaşımı) | B | cognition.ai/blog/dont-build-multi-agents | ID (doğrulanmadı) |
| Cursor 2026 | Paralel ajanlarda sahiplik ve ayrı çalışma ağacı | B | - | künye eksik |
| Smékal 2026 | Ayrıntılı brief ve toplam token | A | - | künye eksik |
| COPE 2025-26 | Zayıf yürütücüye hedef düzeyinde plan | A- | arXiv 2506.11578 | ID (doğrulanmadı) |
| CUDA 2026 | Güçlü planı zayıf işçiye enjekte etme | A- | arXiv 2605.26720 | ID (doğrulanmadı) |
| Meta-Prompting 2024 | Lider-uzman ayrımı (Suzgun ve Kalai) | A | arXiv 2401.12954 | ID (doğrulanmadı) |
| ReWOO 2023 | Planlayıcı-yürütücü ayrımı ve token verimi | A | arXiv 2305.18323 | ID (doğrulanmadı) |
| BATS 2025 | Bütçe farkındalıklı araç kullanımı | A | - | künye eksik |
| Gema 2025 | Test anı hesabında ters ölçekleme, dikkat dağıtıcı bağlam | A | arXiv 2507.14417 | ID (doğrulanmadı) |

## Doğrulama, kaskad, oy

| Kısa atıf | Konu | Düzey | Tanımlayıcı | Durum |
|---|---|---|---|---|
| Huang 2023 | Dış geri bildirimsiz öz-düzeltmenin sınırı | A | arXiv 2310.01798 | ID (doğrulanmadı) |
| Han 2026 | Doğrulayıcı sırası | A | - | künye eksik |
| Panickssery 2024 | Hakemin kendi üretimini kayırması | A | arXiv 2404.13076 | ID (doğrulanmadı) |
| AutoMix | Doğrulamalı kaskad (Madaan ve ark. 2023) | A | arXiv 2310.12963 | ID (doğrulanmadı) |
| Brown 2024 | Tekrarlı örnekleme ve best-of-N | A | arXiv 2407.21787 | ID (doğrulanmadı) |
| Rajput 2026 | Ucuz doğrulayıcının ucuz model hatalarını kabul etmesi | A | - | künye eksik |
| Dekoninck 2024 | Yönlendirme ve kaskadın ortak çerçevesi | A/T | arXiv 2410.10347 | ID (doğrulanmadı) |
| Chen 2024 | Bileşik çıkarımda çağrı sayısı ve oy | A | arXiv 2403.02419 | ID (doğrulanmadı) |
| Smit 2024 | Çok ajanlı tartışma stratejileri | A | arXiv 2311.17371 | ID (doğrulanmadı) |
| Self-MoA 2025 | Farklı modelleri karıştırmanın getirisi | A | arXiv 2502.00674 | ID (doğrulanmadı) |

## Prompt biçimi

| Kısa atıf | Konu | Düzey | Tanımlayıcı | Durum |
|---|---|---|---|---|
| Sclar 2024 | Biçim duyarlılığı | A | arXiv 2310.11324 | ID (doğrulanmadı) |
| He 2024 | Prompt biçiminin başarıma etkisi | A | arXiv 2411.10541 | ID (doğrulanmadı) |
| Liu 2023 | Uzun bağlamda ortadaki bilginin kaybı | A | arXiv 2307.03172 | ID (doğrulanmadı) |
| Meincke 2025 | Düşünen modelde "adım adım" yönergesinin değeri | A | - | künye eksik |
| DeepSeek-R1 | Düşünen modelde zero-shot | A/B | arXiv 2501.12948 | ID (doğrulanmadı) |
| Tam 2024 | Biçim kısıtının akıl yürütmeye etkisi | A | arXiv 2408.02442 | ID (doğrulanmadı) |
| Basil 2025 | Uzman personasının olgusal doğruluğa etkisi | A | - | künye eksik |
| Leviathan 2025 | Düşünmesiz modelde istemi tekrarlamak | A | - | künye eksik |
| Systima 2026 | Ayraç türünün etkisi | A- | - | künye eksik |
| CulturALL, NAACL 2025 | Çok dilli ve kültür yüklü değerlendirme | A | - | künye eksik |

## Kota ve platform sınırları (v7.1, okuma 2026-11-15)

| Konu | Kaynak türü | Düzey | Nerede |
|---|---|---|---|
| Abonelik limitleri, sıfırlama, kredi | satıcı yardım/plan sayfaları + yerel okuma | R / Y | `platformlar.json` havuz `kaynak` alanları |
| Liste fiyatları (girdi/önbellek/çıktı) | satıcı fiyat sayfaları | R | `modeller.json` `fiyat` |
| Model zekâsı, görev maliyeti | bağımsız toplu ölçüm (AA), alan ölçümleri (Vals vb.) | B | `modeller.json` `varyantlar`, `alanlar` |
| Çağrı sabit yükü, kova eşlemesi, K_p | yerel ölçüm (sıfır ya da tek çağrı) | Y | kişisel `platformlar.json` |
| Otomatik çağrı şartları | satıcı ek şartları + resmî forum yanıtları | R / C | kişisel `kullanici-kurallari.json` `agy_otomatik.karar` |

Değerler bu belgeye kopyalanmaz; kaynak bağlantısı ve okuma tarihi kaydın yanındadır.

## Model davranışı (okuma 2026-12-22)

R üretici, B bağımsız ölçüm, S ürün satan üçüncü taraf, K kullanıcı yorumu.

| Model | Tür | Adres |
|---|---|---|
| Opus 5.6, Sonnet 5.6 | R | anthropic.com/claude-opus-5-6-and-sonnet-5-6 (21.12.2026) · platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-opus-5-6 ve .../prompting-claude-sonnet-5-6 · code.claude.com/docs/en/best-practices, /model-config, /sub-agents, /prompt-caching |
| Opus 5.6, Sonnet 5.6 | B | artificialanalysis.ai/articles/claude-opus-5-6-and-sonnet-5-6 · vals.ai/benchmarks/terminal-bench-4-1 ve /terminal-bench-science (21.12.2026) |
| Opus 5.6, Sonnet 5.6 | S | coderabbit.ai/blog/claude-opus-sonnet-5-6-code-review (22.12.2026) · llm-stats.com/blog/research/claude-opus-5-6-sonnet-5-6-launch (üretici sayılarının ikincil aktarımı) |
| Opus 5.6, Sonnet 5.6 | K | news.ycombinator.com/item?id=50997690 ve bağlı yorumlar · lennysnewsletter.com/p/how-i-ai-opus-56-and-sonnet-56-review (21.12.2026) |
| Haiku 5.5 | R | platform.claude.com/docs/en/build-with-claude/prompt-engineering/prompting-claude-haiku-5-5 · .../about-claude/models/optimizing-for-cost-and-intelligence |
| Haiku 5.5, Luna 6 | B / K | artificialanalysis.ai/models/releases/claude-haiku-5-5 · artificialanalysis.ai/articles/gpt-6-sol-and-luna-push-the-cost-efficiency-frontier (22.09.2026) · news.ycombinator.com/item?id=50721767 |
| Astra 6.3 | R | developers.openai.com/api/docs/guides/prompt-engineering · developers.openai.com/api/docs/guides/latest-model (tarihsiz) |
| Astra 6.3 | B / K | artificialanalysis.ai/models/releases/gpt-6-3-astra · flaviocopes.com/gpt-6-3-astra (14.12.2026) · thezvi.substack.com/p/almost-everybody-likes-astra-63 (15.12.2026) · news.ycombinator.com/item?id=50857431 |
| Sol 6.2 | R / B / S / K | developers.openai.com/api/docs/guides/latest-model/gpt-6.2-astra.md (Sol'a özel istem bölümü yok) · artificialanalysis.ai/models/releases/gpt-6-2-sol · eesel.ai/blog/gpt-6-2-sol-review · news.ycombinator.com/item?id=50691356 |
| Neon 4 | R / B / S | aistudio.google.com/docs/whats-new-gemini-4-neon · aistudio.google.com/docs/prompting-strategies · artificialanalysis.ai/models/gemini-4-neon (v5.1) · qcode.cc/en/gemini-4-neon-developer-review (02.12.2026, kullanıcı yorumu aktarır) |
| Açık modeller | R / B | huggingface.co/zai-org/GLM-5.3 · api-docs.deepseek.com/guides/thinking_mode.md · huggingface.co/Qwen/Qwen3.8-Flash-Next · artificialanalysis.ai/models/glm-5-3 · arxiv.org/html/2609.15467v1 |

22.12'de açılamadı: 5.6 sistem kartları (27.12'de okundu), Reddit, YouTube. Bu kaynaklara dayanan satır yazılmadı.

2026-12-27 eki:

| Konu | Tür | Adres |
|---|---|---|
| Opus 5.6, Sonnet 5.6 davranış | R | anthropic.com/document/claude-opus-5-6-sonnet-5-6-system-card (s. 102, 119, 138-139) |
| İzinsiz eylem deneyi (n=5) | B | gloss.run/post/sonnet-5-6-sent-the-invoices-sonnet-5-5-asked-first |
| Yaratıcı yazım (high) | B | github.com/lechmazur/writing |
| Ses/video analizi | B / K | arxiv.org/html/2612.37240 · arxiv.org/html/2612.24019 · github.com/VukanCekic/ear-test-astra-vs-neon |
| Sound (ses üretme) | R | help.openai.com/en/articles/20001764-generating-sound-in-chatgpt-and-codex · community.openai.com/t/sound-generation-in-chatgpt-and-codex/1447015 |
| Astra video/ses girdisi | R | help.openai.com/en/articles/20001708-analyze-uploaded-videos-with-video-understanding |
| Ses lisansları | R | freesound.org/help/faq · mixkit.co/license · sonniss.com/gdc-bundle-license · kenney.nl/support · stability.ai/license |

## Satıcı belgeleri

Satıcı prompt rehberleri ve CLI belgeleri (B ya da C) sürüme bağlıdır; atıf yerine `platform-notlari.md` içinde davranış olarak yazılır ve `guncelle` sırasında yeniden okunur. Kurulu istemcide doğrulanan davranış (ör. Agent aracının `effort` alanı) R sayılır.
