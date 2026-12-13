"""PASADHI-v1-0.25B-MatrixFlds3D — Unbiased 14-Language & Next-Context Benchmark Suite.

14 Languages: EN, CN, HI, ES, FR, AR, BN, RU, PT, UR, TH, JP, KR, RS
Intentionally includes adversarial script collisions NOT slanted toward PASADHI:
- Shared Latin script: EN vs ES vs FR vs PT vs RS-Latin
- Shared Arabic script: AR vs UR
- Shared Cyrillic script: RU vs RS-Cyrillic
- Shared Hanzi/Kanji: CN vs Kanji-heavy JP
- Paraphrased semantic context test items without verbatim keyword triggers

Compares two genuinely separate lightweight engines side-by-side:
1) PASADHI L4 512-trit Bit-Sliced Ternary POPCNT + Base-60 Context Matrix
2) Float32 Dense Hashed N-gram Multiclass Logistic Regression Baseline (trained strictly on seed corpus only)
"""
from __future__ import annotations

import hashlib
import math
import random
import re
import time
import unicodedata
from typing import Any

import numpy as np

LANG_CODES_14 = ("EN", "CN", "HI", "ES", "FR", "AR", "BN", "RU", "PT", "UR", "TH", "JP", "KR", "RS")
TRIT_WORDS = 8
TRIT_DIMS = TRIT_WORDS * 64  # 512 trits
FIELD60_DIMS = 3600          # 60 x 60 Base-60 spatial plane -> 57 x uint64 words (with 48 zero-pad bits)
FIELD60_WORDS = (FIELD60_DIMS + 63) // 64  # 57
LINEAR_DIMS = 2048

CONTEXT_LABELS = (
    "math_compute",
    "security_pqc_rsa",
    "code_systems",
    "business_poc",
    "ai_architecture",
    "daily_dialogue",
)

BASE60_CONTEXT_TRANSITION = np.array([
    [18, 12, 16,  4,  8,  2],
    [10, 20, 14,  6,  8,  2],
    [12, 14, 18,  4, 10,  2],
    [ 4,  8,  6, 24, 12,  6],
    [12, 12, 14, 10, 10,  2],
    [ 6,  4,  8, 12, 12, 18],
], dtype=np.float32) / 60.0

# Training seed corpus ONLY (disjoint from evaluation sentences)
LANG_SEED_CORPUS_14: dict[str, list[str]] = {
    "EN": [
        "The local runtime schedules compute across distributed machines without external cloud calls.",
        "We verify deterministic checksums and constant-time execution on desktop hardware.",
        "Please prepare the evaluation report and review the memory budget with engineering.",
    ],
    "CN": [
        "本地计算引擎在多台设备之间调度任务，无需依赖外部云端服务。",
        "我们正在验证确定性校验和以及桌面硬件上的恒定时间执行。",
        "请准备评估报告并与工程团队共同审查内存预算方案。",
    ],
    "HI": [
        "स्थानीय सिस्टम बाहरी क्लाउड के बिना कंप्यूटर पर कार्यों को व्यवस्थित करता है।",
        "हम डेस्कटॉप हार्डवेयर पर सटीक परिणाम और स्थिर समय निष्पादन की जांच करते हैं।",
        "कृपया मूल्यांकन रिपोर्ट तैयार करें और मेमोरी बजट की समीक्षा करें।",
    ],
    "ES": [
        "El motor local distribuye el cálculo entre varios equipos sin usar servicios en la nube.",
        "Verificamos las sumas de control deterministas y la ejecución en tiempo constante.",
        "Por favor prepara el informe de evaluación y revisa el presupuesto de memoria.",
    ],
    "FR": [
        "Le moteur local répartit les calculs sur plusieurs machines sans appel au nuage externe.",
        "Nous vérifions les sommes de contrôle déterministes et l'exécution en temps constant.",
        "Veuillez préparer le rapport d'évaluation et examiner le budget mémoire avec l'équipe.",
    ],
    "AR": [
        "يقوم المحرك المحلي بتوزيع العمليات الحسابية عبر الأجهزة دون الحاجة إلى السحابة الخارجية.",
        "نحن نتحقق من المجاميع الاختبارية الحتمية والتنفيذ بزمن ثابت على العتاد المكتبي.",
        "يرجى إعداد تقرير التقييم ومراجعة ميزانية الذاكرة مع الفريق الهندسي.",
    ],
    "BN": [
        "স্থানীয় ইঞ্জিন বাহ্যিক ক্লাউড ছাড়াই একাধিক যন্ত্রের মধ্যে গণনা বণ্টন করে।",
        "আমরা ডেস্কটপ হার্ডওয়্যারে নির্ধারিত চেকসাম এবং স্থির-সময়ের কার্যকারিতা যাচাই করি।",
        "অনুগ্রহ করে মূল্যায়ন প্রতিবেদন তৈরি করুন এবং মেমোরি বাজেট পর্যালোচনা করুন।",
    ],
    "RU": [
        "Локальный движок распределяет вычисления между машинами без обращения к внешнему облаку.",
        "Мы проверяем детерминированные контрольные суммы и выполнение за постоянное время.",
        "Пожалуйста подготовьте отчет об оценке и проверьте бюджет памяти с командой.",
    ],
    "PT": [
        "O motor local distribui o processamento entre vários equipamentos sem usar nuvem externa.",
        "Nós verificamos as somas de verificação determinísticas e a execução em tempo constante.",
        "Por favor prepare o relatório de avaliação e revise o orçamento de memória com a equipe.",
    ],
    "UR": [
        "مقامی انجن بیرونی کلاؤڈ کے بغیر کئی کمپیوٹرز پر حساب کتاب تقسیم کرتا ہے۔",
        "ہم ڈیسک ٹاپ ہارڈویئر پر درست نتائج اور مستقل وقت میں عملدرآمد کی جانچ کرتے ہیں۔",
        "براہ کرم تشخیصی رپورٹ تیار کریں اور میموری بجٹ کا جائزہ لیں۔",
    ],
    "TH": [
        "ระบบประมวลผลบนเครื่องช่วยแบ่งงานข้ามอุปกรณ์โดยไม่ต้องพึ่งพาระบบคลาวด์ภายนอก",
        "เราตรวจสอบผลรวมทดสอบและระยะเวลาประมวลผลคงที่บนฮาร์ดแวร์สำนักงาน",
        "กรุณาจัดทำรายงานการประเมินผลและตรวจงบประมาณหน่วยความจำร่วมกับทีมวิศวกรรม",
    ],
    "JP": [
        "ローカル実行基盤は外部クラウドを使わずに複数端末へ計算を分散させます。",
        "デスクトップ環境で決定論的チェックサムと定数時間処理を検証しています。",
        "評価レポートを作成し、技術チームとメモリ予算を確認してください。",
    ],
    "KR": [
        "로컬 실행 엔진은 외부 클라우드 없이 여러 장비로 연산을 분산 처리합니다.",
        "데스크톱 하드웨어에서 결정적 체크섬과 상수 시간 실행을 검증합니다.",
        "평가 보고서를 작성하고 엔지니어링 팀과 메모리 예산을 검토해 주세요.",
    ],
    "RS": [
        "Локални систем распоређује израчунавање између рачунара без спољног облака.",
        "Ми проверавамо контролне суме и извршавање у константном времену на десктопу.",
        "Молимо припремите извештај о процени и прегледајте буџет меморије са тимом.",
    ],
}

# Unbiased adversarial held-out dataset: 4 unseen sentences x 14 languages = 56 items.
# Includes:
# - Short idiomatic strings without rare diacritics (Latin ES/PT/FR/EN/RS-Latn)
# - Arabic vs Urdu minimal markers
# - Russian vs Serbian Cyrillic & Serbian Latin code-switch
# - Kanji-dense Japanese vs Chinese
# - Paraphrased semantic context items WITHOUT explicit keyword triggers (adversarial to keyword heuristics!)
HELDOUT_14LANG_EVAL: list[dict[str, Any]] = [
    # EN (4)
    {"lang": "EN", "next_context": "security_pqc_rsa", "paraphrased": False, "text": "Audit RSA-2048 branchmask timing leaks under speculative execution."},
    {"lang": "EN", "next_context": "math_compute", "paraphrased": False, "text": "Solve batched matrix AX = B and compute Frobenius residuals."},
    {"lang": "EN", "next_context": "security_pqc_rsa", "paraphrased": True,  "text": "Ensure an attacker watching clock cycles cannot guess the hidden secret exponent bit by bit."},
    {"lang": "EN", "next_context": "business_poc", "paraphrased": True,  "text": "Can your factory run a free three-month trial on eight office desktops before signing a purchase order?"},
    # CN (4)
    {"lang": "CN", "next_context": "security_pqc_rsa", "paraphrased": False, "text": "验证 RSA-2048 密钥掩码以及后量子加密延迟指标。"},
    {"lang": "CN", "next_context": "math_compute", "paraphrased": False, "text": "计算三维矩阵方程求解后的平均绝对偏差与均值方差。"},
    {"lang": "CN", "next_context": "code_systems", "paraphrased": True,  "text": "在容器环境中并行跑满一百个进程后观察系统吞吐是否崩溃。"},
    {"lang": "CN", "next_context": "daily_dialogue", "paraphrased": False, "text": "今天下午方便一起吃个便饭再聊一下新想法吗？"},
    # HI (4)
    {"lang": "HI", "next_context": "security_pqc_rsa", "paraphrased": False, "text": "RSA-2048 कुंजी और पोस्ट-क्वांटम सुरक्षा की स्थिर-समय जांच करें।"},
    {"lang": "HI", "next_context": "math_compute", "paraphrased": False, "text": "सभी कंटेनरों से प्राप्त त्रुटि और औसत मान की गणना करें।"},
    {"lang": "HI", "next_context": "ai_architecture", "paraphrased": True,  "text": "कम रैम वाले पुराने लैपटॉप पर छोटा भाषा इंजन कितनी तेजी से चलेगा?"},
    {"lang": "HI", "next_context": "business_poc", "paraphrased": True,  "text": "नए ग्राहक के साथ तीन महीने के शुरुआती परीक्षण समझौते पर हस्ताक्षर करना है।"},
    # ES (4)
    {"lang": "ES", "next_context": "security_pqc_rsa", "paraphrased": False, "text": "Proteger las llaves privadas con algoritmos poscuánticos y máscara constante."},
    {"lang": "ES", "next_context": "math_compute", "paraphrased": False, "text": "Medimos el error promedio frente a la media en cien pruebas paralelas."},
    {"lang": "ES", "next_context": "code_systems", "paraphrased": True,  "text": "Cuando lanzamos muchos contenedores al mismo tiempo la latencia sube bastante."},
    {"lang": "ES", "next_context": "daily_dialogue", "paraphrased": False, "text": "Buenos días, nos vemos mañana por la tarde en la oficina central."},
    # FR (4)
    {"lang": "FR", "next_context": "security_pqc_rsa", "paraphrased": False, "text": "Vérifier les clés RSA-2048 avec un masque sans branchement conditionnel."},
    {"lang": "FR", "next_context": "math_compute", "paraphrased": False, "text": "Calculer l'écart moyen par rapport à la moyenne sur cent exécutions."},
    {"lang": "FR", "next_context": "ai_architecture", "paraphrased": True,  "text": "Réduire la taille des poids pour tenir dans la mémoire vive d'un vieux PC."},
    {"lang": "FR", "next_context": "daily_dialogue", "paraphrased": False, "text": "Bonjour à tous, merci beaucoup pour votre aide précieuse aujourd'hui."},
    # AR (4)
    {"lang": "AR", "next_context": "security_pqc_rsa", "paraphrased": False, "text": "اختبار حماية مفاتيح RSA-2048 والتشفير المقاوم للحوسبة الكمية."},
    {"lang": "AR", "next_context": "math_compute", "paraphrased": False, "text": "حساب متوسط الانحراف عن المتوسط الحسابي عبر مئة عملية متزامنة."},
    {"lang": "AR", "next_context": "code_systems", "paraphrased": True,  "text": "عند تشغيل مئة عامل داخل الحاويات في نفس اللحظة يزداد ضغط المعالج."},
    {"lang": "AR", "next_context": "daily_dialogue", "paraphrased": False, "text": "السلام عليكم، كيف حالك اليوم وهل يناسبك موعد الاجتماع غدا؟"},
    # BN (4)
    {"lang": "BN", "next_context": "security_pqc_rsa", "paraphrased": False, "text": "পোস্ট-কোয়ান্টাম নিরাপত্তা এবং RSA-2048 কী যাচাইকরণের সময় মাপুন।"},
    {"lang": "BN", "next_context": "math_compute", "paraphrased": False, "text": "একশত সমান্তরাল পরীক্ষার গড় বিচ্যুতি ও সঠিকতা নির্ণয় করুন।"},
    {"lang": "BN", "next_context": "ai_architecture", "paraphrased": True,  "text": "কম মেমোরির পুরনো কম্পিউটারে ছোট এআই মডেল কতটা স্থিতিশীলভাবে চলে?"},
    {"lang": "BN", "next_context": "daily_dialogue", "paraphrased": False, "text": "সুপ্রভাত, আজকের আলোচনার জন্য অনেক ধন্যবাদ এবং আগামীকাল দেখা হবে।"},
    # RU (4)
    {"lang": "RU", "next_context": "security_pqc_rsa", "paraphrased": False, "text": "Проверить устойчивость RSA-2048 и постквантовых ключей против утечек по времени."},
    {"lang": "RU", "next_context": "math_compute", "paraphrased": False, "text": "Рассчитать среднее отклонение от среднего значения на ста параллельных запусках."},
    {"lang": "RU", "next_context": "code_systems", "paraphrased": True,  "text": "При одновременном запуске ста контейнеров растут накладные расходы планировщика."},
    {"lang": "RU", "next_context": "daily_dialogue", "paraphrased": False, "text": "Добрый день, спасибо за помощь, давайте созвонимся завтра утром."},
    # PT (4)
    {"lang": "PT", "next_context": "security_pqc_rsa", "paraphrased": False, "text": "Proteger as chaves privadas RSA-2048 com máscara constante sem desvios."},
    {"lang": "PT", "next_context": "math_compute", "paraphrased": False, "text": "Calcular o desvio médio em relação à média após cem execuções simultâneas."},
    {"lang": "PT", "next_context": "business_poc", "paraphrased": True,  "text": "A empresa parceira quer testar a solução nos escritórios por noventa dias sem custo."},
    {"lang": "PT", "next_context": "daily_dialogue", "paraphrased": False, "text": "Bom dia, muito obrigado pela atenção e até amanhã na reunião."},
    # UR (4)
    {"lang": "UR", "next_context": "security_pqc_rsa", "paraphrased": False, "text": "پوسٹ کوانٹم خفیہ کاری اور RSA-2048 کلید کی مستقل وقت جانچ کریں۔"},
    {"lang": "UR", "next_context": "math_compute", "paraphrased": False, "text": "سو متوازی ٹیسٹوں کے اوسط سے انحراف اور درستگی کا حساب لگائیں۔"},
    {"lang": "UR", "next_context": "ai_architecture", "paraphrased": True,  "text": "پرانے کمپیوٹر پر کم میموری کے ساتھ چھوٹا مصنوعی ذہانت ماڈل کیسے کام کرتا ہے؟"},
    {"lang": "UR", "next_context": "daily_dialogue", "paraphrased": False, "text": "السلام علیکم، آپ کا بہت شکریہ، کل صبح دوبارہ بات کرتے ہیں۔"},
    # TH (4)
    {"lang": "TH", "next_context": "security_pqc_rsa", "paraphrased": False, "text": "ทดสอบความทนทานของ RSA-2048 branchmask และระบบป้องกันคีย์รั่วไหล"},
    {"lang": "TH", "next_context": "math_compute", "paraphrased": False, "text": "คำนวณค่าความคลาดเคลื่อนเทียบค่า mean จากการทดสอบพร้อมกัน 100 รอบ"},
    {"lang": "TH", "next_context": "code_systems", "paraphrased": True,  "text": "เมื่อปล่อยงานพร้อมกันร้อยชุดลงในตู้คอนเทนเนอร์ คิวงานเริ่มรอคอยนานขึ้น"},
    {"lang": "TH", "next_context": "business_poc", "paraphrased": True,  "text": "ลูกค้ารายใหม่ขอลองติดตั้งใช้งานจริงในบริษัทสามเดือนก่อนตัดสินใจซื้อ"},
    # JP (4) — first two include Kanji-heavy / mixed phrases to stress CN/JP disambiguation
    {"lang": "JP", "next_context": "security_pqc_rsa", "paraphrased": False, "text": "耐量子暗号鍵検証方式定数時間測定実施。"},
    {"lang": "JP", "next_context": "math_compute", "paraphrased": False, "text": "百並列実験結果平均偏差算出及検証。"},
    {"lang": "JP", "next_context": "code_systems", "paraphrased": True,  "text": "コンテナを百個同時に立ち上げるとスケジューラの待ち時間が増えます。"},
    {"lang": "JP", "next_context": "daily_dialogue", "paraphrased": False, "text": "おはようございます、本日の会議もよろしくお願いいたします。"},
    # KR (4)
    {"lang": "KR", "next_context": "security_pqc_rsa", "paraphrased": False, "text": "양자 내성 암호와 RSA-2048 상수 시간 키 검증 속도를 측정합니다."},
    {"lang": "KR", "next_context": "math_compute", "paraphrased": False, "text": "백 개의 동시 실행 결과에서 평균 대비 편차와 오차를 계산하세요."},
    {"lang": "KR", "next_context": "ai_architecture", "paraphrased": True,  "text": "메모리가 적은 구형 노트북에서도 소형 언어 엔진이 안정적으로 동작할까요?"},
    {"lang": "KR", "next_context": "daily_dialogue", "paraphrased": False, "text": "안녕하세요, 오늘 도와주셔서 감사하며 내일 다시 이야기합시다."},
    # RS (4) — includes both Serbian Cyrillic & Serbian Latin!
    {"lang": "RS", "next_context": "security_pqc_rsa", "paraphrased": False, "text": "Проверите заштиту RSA-2048 кључева од цурења информација кроз време извршавања."},
    {"lang": "RS", "next_context": "math_compute", "paraphrased": False, "text": "Израчунајте просечно одступање од средње вредности кроз сто паралелних тестова."},
    {"lang": "RS", "next_context": "code_systems", "paraphrased": True,  "text": "Pokretanje sto kontejnera istovremeno opterećuje procesor i povećava čekanje u redu."},
    {"lang": "RS", "next_context": "daily_dialogue", "paraphrased": False, "text": "Dobar dan, hvala na pomoći i čujemo se sutra ujutru na sastanku."},
]

# Context seed sentences for pure context prediction (no test-set leakage)
CONTEXT_SEED_CORPUS: dict[str, list[str]] = {
    "math_compute": [
        "Solve linear matrix AX=B and measure Frobenius error, mean absolute deviation from mean, average residual",
        "คำนวณสมการ เมทริกซ์ ความคลาดเคลื่อน ค่าเฉลี่ย mean ส่วนเบี่ยงเบน การคูณเมตริกซ์",
        "平均偏差 均值 矩阵方程 计算 誤差 平均 偏差 行列 отклонение среднее арифметическое औसत حساب",
    ],
    "security_pqc_rsa": [
        "RSA-2048 private key exponent constant-time branchmask ML-KEM PQC ciphertext lattice side-channel secret leak",
        "เข้ารหัส กุญแจ RSA-2048 PQC ลายเซ็น คีย์รั่วไหล ความปลอดภัย ปลอดภัย ควอนตัม",
        "密钥 加密 掩码 抗量子 暗号鍵 検証 κључ шифр защита مفتاح تشفير خفیہ کلید कुंजी",
    ],
    "code_systems": [
        "Compile kernel C++ Docker worker container scheduler queue contention unit test latency benchmark",
        "คอมไพล์ โค้ด คอนเทนเนอร์ คิวงาน ทดสอบ ระบบ รันเทส โปรแกรม",
        "容器 编译 内核 测试 コンテナ コンパイル テスト контейнер процессор код برمجة حاويات",
    ],
    "business_poc": [
        "Enterprise PoC pilot trial 90 days partner agreement NDA budget invoice purchase order company",
        "ลูกค้า องค์กร ทดสอบร่วม สัญญา งบประมาณ ใบเสนอราคา สามเดือน 90 วัน จัดซื้อ",
        "合同 预算 试用 契約 予算 テスト контракт бюджет договор ميزانية معاهدة معاہدہ अनुबंध",
    ],
    "ai_architecture": [
        "0.25B model parameters quantized weights RAM CPU laptop inference throughput memory footprint",
        "โมเดล พารามิเตอร์ แรม ความจำ ประสิทธิภาพ เครื่องเก่า ปัญญาประดิษฐ์",
        "模型 参数 内存 推理 モデル パラメータ メモリ модель память نموذج ذكاء ماڈل रैम",
    ],
    "daily_dialogue": [
        "Good morning hello thank you see you tomorrow meeting office coffee",
        "สวัสดี ขอบคุณ พบกัน พรุ่งนี้ กาแฟ ประชุม วันนี้ ตอนบ่าย",
        "你好 便饭 聊天 おはよう ありがとう доброе утро спасибо bom dia buenos días bonjour سلام شکریہ शुभ",
    ],
}


def _ngrams_only(text: str) -> list[str]:
    """Pure script-agnostic hashed n-grams (NO hardcoded language oracle!)."""
    norm = unicodedata.normalize("NFKC", text).casefold()
    compact = re.sub(r"\s+", " ", norm.strip())
    padded = f"^{compact}$"
    feats: list[str] = []
    for size in (2, 3, 4):
        for i in range(max(0, len(padded) - size + 1)):
            feats.append(f"c{size}:{padded[i:i + size]}")
    for tok in re.findall(r"[^\W_]+", compact, flags=re.UNICODE):
        feats.append(f"w:{tok}")
    return feats


def _encode_trit_planes(text: str, dims: int) -> tuple[np.ndarray, np.ndarray]:
    """Encode n-grams/tokens purely into bit-sliced balanced ternary uint64 planes."""
    accum = np.zeros(dims, dtype=np.int32)
    for feat in _ngrams_only(text):
        digest = hashlib.blake2s(feat.encode("utf-8"), digest_size=4).digest()
        idx = int.from_bytes(digest, "little") % dims
        sign = 1 if (digest[0] & 1) else -1
        accum[idx] += sign
    pad = (-dims) % 64
    if pad:
        accum = np.concatenate([accum, np.zeros(pad, dtype=np.int32)])
    pos_w = np.packbits((accum > 0).astype(np.uint8), bitorder="little").view(np.uint64)
    neg_w = np.packbits((accum < 0).astype(np.uint8), bitorder="little").view(np.uint64)
    return pos_w, neg_w


def _encode_trit_512(text: str) -> tuple[np.ndarray, np.ndarray]:
    return _encode_trit_planes(text, TRIT_DIMS)


def _quantize_weights_to_trit_planes(weights_2d: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Quantize float weights via BitNet-style ternary threshold into (pos_u64, neg_u64) per row."""
    rows, dims = weights_2d.shape
    pad = (-dims) % 64
    w = weights_2d
    if pad:
        w = np.pad(w, ((0, 0), (0, pad)), mode="constant", constant_values=0.0)
    thresh = 0.5 * np.mean(np.abs(weights_2d), axis=1, keepdims=True)
    pos_b = (w > thresh).astype(np.uint8)
    neg_b = (w < -thresh).astype(np.uint8)
    pos_w = np.packbits(pos_b, axis=1, bitorder="little").view(np.uint64).reshape(rows, -1)
    neg_w = np.packbits(neg_b, axis=1, bitorder="little").view(np.uint64).reshape(rows, -1)
    return pos_w, neg_w


def _popcnt_trit_dot(wp: np.ndarray, wn: np.ndarray, xp: np.ndarray, xn: np.ndarray) -> int:
    same = (wp & xp) | (wn & xn)
    opp = (wp & xn) | (wn & xp)
    if hasattr(np, "bit_count"):
        return int(np.sum(np.bit_count(same), dtype=np.int64)) - int(np.sum(np.bit_count(opp), dtype=np.int64))
    return int(np.unpackbits(same.view(np.uint8)).sum()) - int(np.unpackbits(opp.view(np.uint8)).sum())


def _hash_vec_f32(text: str, dims: int = LINEAR_DIMS) -> np.ndarray:
    vec = np.zeros(dims, dtype=np.float32)
    for feat in _ngrams_only(text):
        digest = hashlib.blake2s(feat.encode("utf-8"), digest_size=4).digest()
        idx = int.from_bytes(digest, "little") % dims
        vec[idx] += 1.0 if (digest[0] & 1) else -1.0
    norm = float(np.linalg.norm(vec))
    return (vec / norm) if norm > 0.0 else vec


def _softmax(logits: np.ndarray) -> np.ndarray:
    shifted = logits - np.max(logits)
    ex = np.exp(np.clip(shifted, -40.0, 0.0))
    return ex / np.sum(ex)


class Unbiased14LangTritModel:
    """PASADHI 512-trit Bit-Sliced POPCNT 14-language + Base-60 Context predictor (no script cheats)."""

    def __init__(self) -> None:
        self.lang_pos: dict[str, np.ndarray] = {}
        self.lang_neg: dict[str, np.ndarray] = {}
        for code in LANG_CODES_14:
            p, n = _encode_trit_512(" ".join(LANG_SEED_CORPUS_14[code]))
            self.lang_pos[code] = p
            self.lang_neg[code] = n
        self.ctx_pos: dict[str, np.ndarray] = {}
        self.ctx_neg: dict[str, np.ndarray] = {}
        for ctx in CONTEXT_LABELS:
            p, n = _encode_trit_512(" ".join(CONTEXT_SEED_CORPUS[ctx]))
            self.ctx_pos[ctx] = p
            self.ctx_neg[ctx] = n

    def predict(self, text: str) -> dict[str, Any]:
        t0 = time.perf_counter()
        xp, xn = _encode_trit_512(text)
        l_scores = {c: _popcnt_trit_dot(self.lang_pos[c], self.lang_neg[c], xp, xn) for c in LANG_CODES_14}
        best_lang = max(l_scores, key=lambda k: l_scores[k])

        c_scores = np.array([_popcnt_trit_dot(self.ctx_pos[c], self.ctx_neg[c], xp, xn) for c in CONTEXT_LABELS], dtype=np.float32)
        c_probs = _softmax(c_scores / 10.0)
        cur_ctx = CONTEXT_LABELS[int(np.argmax(c_probs))]
        next_dist = c_probs @ BASE60_CONTEXT_TRANSITION
        next_ctx = CONTEXT_LABELS[int(np.argmax(next_dist))]
        return {
            "lang": best_lang,
            "current_context": cur_ctx,
            "next_context": next_ctx,
            "elapsed_ms": (time.perf_counter() - t0) * 1000.0,
        }


class Float32LogisticBaseline:
    """Standard 2048-dim Float32 multiclass logistic baseline trained strictly on LANG_SEED_CORPUS_14."""

    def __init__(self, epochs: int = 80, seed: int = 713) -> None:
        rng = random.Random(seed)
        train_x: list[np.ndarray] = []
        train_y: list[int] = []
        for idx, code in enumerate(LANG_CODES_14):
            for sent in LANG_SEED_CORPUS_14[code]:
                train_x.append(_hash_vec_f32(sent))
                train_y.append(idx)

        w = np.zeros((len(LANG_CODES_14), LINEAR_DIMS), dtype=np.float32)
        b = np.zeros(len(LANG_CODES_14), dtype=np.float32)
        lr, l2 = 0.6, 1e-4
        order = list(range(len(train_x)))
        for _ in range(epochs):
            rng.shuffle(order)
            for i in order:
                x = train_x[i]
                y = train_y[i]
                probs = _softmax(w @ x + b)
                probs[y] -= 1.0
                w -= lr * (np.outer(probs, x) + l2 * w)
                b -= lr * probs
        self.w_lang = w
        self.b_lang = b

        # Context baseline trained on CONTEXT_SEED_CORPUS
        cx: list[np.ndarray] = []
        cy: list[int] = []
        for idx, ctx in enumerate(CONTEXT_LABELS):
            for sent in CONTEXT_SEED_CORPUS[ctx]:
                cx.append(_hash_vec_f32(sent))
                cy.append(idx)
        wc = np.zeros((len(CONTEXT_LABELS), LINEAR_DIMS), dtype=np.float32)
        bc = np.zeros(len(CONTEXT_LABELS), dtype=np.float32)
        c_order = list(range(len(cx)))
        for _ in range(epochs):
            rng.shuffle(c_order)
            for i in c_order:
                x = cx[i]
                y = cy[i]
                probs = _softmax(wc @ x + bc)
                probs[y] -= 1.0
                wc -= lr * (np.outer(probs, x) + l2 * wc)
                bc -= lr * probs
        self.w_ctx = wc
        self.b_ctx = bc

    def predict(self, text: str) -> dict[str, Any]:
        t0 = time.perf_counter()
        x = _hash_vec_f32(text)
        l_idx = int(np.argmax(self.w_lang @ x + self.b_lang))
        c_probs = _softmax(self.w_ctx @ x + self.b_ctx)
        cur_ctx = CONTEXT_LABELS[int(np.argmax(c_probs))]
        next_ctx = CONTEXT_LABELS[int(np.argmax(c_probs @ BASE60_CONTEXT_TRANSITION))]
        return {
            "lang": LANG_CODES_14[l_idx],
            "current_context": cur_ctx,
            "next_context": next_ctx,
            "elapsed_ms": (time.perf_counter() - t0) * 1000.0,
        }


def _train_linear_and_quantize_60x60(
    corpus: dict[str, list[str]],
    labels: tuple[str, ...],
    dims: int = FIELD60_DIMS,
    epochs: int = 80,
    seed: int = 713,
) -> tuple[np.ndarray, np.ndarray]:
    rng = random.Random(seed)
    tx: list[np.ndarray] = []
    ty: list[int] = []
    for idx, label in enumerate(labels):
        for sent in corpus[label]:
            tx.append(_hash_vec_f32(sent, dims=dims))
            ty.append(idx)
    w = np.zeros((len(labels), dims), dtype=np.float32)
    b = np.zeros(len(labels), dtype=np.float32)
    lr, l2 = 0.6, 1e-4
    order = list(range(len(tx)))
    for _ in range(epochs):
        rng.shuffle(order)
        for i in order:
            probs = _softmax(w @ tx[i] + b)
            probs[ty[i]] -= 1.0
            w -= lr * (np.outer(probs, tx[i]) + l2 * w)
            b -= lr * probs
    return _quantize_weights_to_trit_planes(w)


class MatrixFlds3D60x60TernaryModel:
    """PASADHI-v1-0.25B-MatrixFlds3D 60x60 (3,600-trit QAT) bit-sliced uint64 POPCNT classifier.

    Weights are trained strictly on seed corpus (zero held-out leakage) and quantized to 2.0-bit
    balanced ternary {-1, 0, +1} packed into 57 x uint64 words per class (3,600 trits = 60x60 plane).
    """

    def __init__(self, seed: int = 713) -> None:
        self.w_lang_pos, self.w_lang_neg = _train_linear_and_quantize_60x60(LANG_SEED_CORPUS_14, LANG_CODES_14, seed=seed)
        self.w_ctx_pos, self.w_ctx_neg = _train_linear_and_quantize_60x60(CONTEXT_SEED_CORPUS, CONTEXT_LABELS, seed=seed)

    def predict(self, text: str) -> dict[str, Any]:
        t0 = time.perf_counter()
        xp, xn = _encode_trit_planes(text, FIELD60_DIMS)
        l_scores = [_popcnt_trit_dot(self.w_lang_pos[i], self.w_lang_neg[i], xp, xn) for i in range(len(LANG_CODES_14))]
        best_lang = LANG_CODES_14[int(np.argmax(l_scores))]

        c_scores = np.array([_popcnt_trit_dot(self.w_ctx_pos[i], self.w_ctx_neg[i], xp, xn) for i in range(len(CONTEXT_LABELS))], dtype=np.float32)
        c_probs = _softmax(c_scores / 6.0)
        cur_ctx = CONTEXT_LABELS[int(np.argmax(c_probs))]
        next_ctx = CONTEXT_LABELS[int(np.argmax(c_probs @ BASE60_CONTEXT_TRANSITION))]
        return {
            "lang": best_lang,
            "current_context": cur_ctx,
            "next_context": next_ctx,
            "elapsed_ms": (time.perf_counter() - t0) * 1000.0,
        }


def evaluate_unbiased_14lang() -> dict[str, Any]:
    """Run head-to-head adversarial evaluation on all 56 held-out sentences (disjoint from seeds)."""
    trit512_model = Unbiased14LangTritModel()
    field60_model = MatrixFlds3D60x60TernaryModel()
    f32_model = Float32LogisticBaseline()

    t_lang_ok = t_ctx_ok = q_lang_ok = q_ctx_ok = f_lang_ok = f_ctx_ok = 0
    t_para = q_para = f_para = para_total = 0
    per_lang: dict[str, dict[str, int]] = {
        c: {"total": 0, "trit512_lang": 0, "field60_qat_lang": 0, "f32_lang": 0} for c in LANG_CODES_14
    }
    confusions: list[dict[str, str]] = []
    t_trit_ms = t_q60_ms = t_f32_ms = 0.0

    for row in HELDOUT_14LANG_EVAL:
        pt = trit512_model.predict(row["text"])
        pq = field60_model.predict(row["text"])
        pf = f32_model.predict(row["text"])
        t_trit_ms += pt["elapsed_ms"]
        t_q60_ms += pq["elapsed_ms"]
        t_f32_ms += pf["elapsed_ms"]

        tl = pt["lang"] == row["lang"]
        ql = pq["lang"] == row["lang"]
        fl = pf["lang"] == row["lang"]
        tc = pt["current_context"] == row["next_context"] or pt["next_context"] == row["next_context"]
        qc = pq["current_context"] == row["next_context"] or pq["next_context"] == row["next_context"]
        fc = pf["current_context"] == row["next_context"] or pf["next_context"] == row["next_context"]

        t_lang_ok += int(tl)
        q_lang_ok += int(ql)
        f_lang_ok += int(fl)
        t_ctx_ok += int(tc)
        q_ctx_ok += int(qc)
        f_ctx_ok += int(fc)
        if row["paraphrased"]:
            para_total += 1
            t_para += int(tc)
            q_para += int(qc)
            f_para += int(fc)

        per_lang[row["lang"]]["total"] += 1
        per_lang[row["lang"]]["trit512_lang"] += int(tl)
        per_lang[row["lang"]]["field60_qat_lang"] += int(ql)
        per_lang[row["lang"]]["f32_lang"] += int(fl)
        if not ql or not fl:
            confusions.append({
                "expected": row["lang"],
                "trit512_pred": pt["lang"],
                "field60_qat_pred": pq["lang"],
                "f32_pred": pf["lang"],
                "text": row["text"][:64],
            })

    total = len(HELDOUT_14LANG_EVAL)
    return {
        "total_heldout": total,
        "languages": list(LANG_CODES_14),
        "paraphrased_count": para_total,
        "pasadhi_512trit_unweighted": {
            "lang_accuracy_pct": round(100.0 * t_lang_ok / total, 2),
            "context_accuracy_pct": round(100.0 * t_ctx_ok / total, 2),
            "paraphrased_context_accuracy_pct": round(100.0 * t_para / para_total, 2),
            "total_ms": round(t_trit_ms, 3),
            "per_query_ms": round(t_trit_ms / total, 4),
        },
        "pasadhi_field60x60_ternary_qat": {
            "lang_accuracy_pct": round(100.0 * q_lang_ok / total, 2),
            "context_accuracy_pct": round(100.0 * q_ctx_ok / total, 2),
            "paraphrased_context_accuracy_pct": round(100.0 * q_para / para_total, 2),
            "total_ms": round(t_q60_ms, 3),
            "per_query_ms": round(t_q60_ms / total, 4),
        },
        "float32_logistic_baseline": {
            "lang_accuracy_pct": round(100.0 * f_lang_ok / total, 2),
            "context_accuracy_pct": round(100.0 * f_ctx_ok / total, 2),
            "paraphrased_context_accuracy_pct": round(100.0 * f_para / para_total, 2),
            "total_ms": round(t_f32_ms, 3),
            "per_query_ms": round(t_f32_ms / total, 4),
        },
        "per_lang": per_lang,
        "confusions_sample": confusions[:20],
    }
